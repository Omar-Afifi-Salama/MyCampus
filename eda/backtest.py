"""eda.backtest — VALUES section C5: week-by-week OLS/logistic backtest."""

import math

from .constants import TRAIN_TERMS, VAL_TERM, C5_FEATURES
from .stats import (r, solve, ols_fit, irls_logit, predict_logit,
                    auc_ours, brier_ours)


def build_week_features(en_rows, items_by_en, clicks_week_by_en, att_week_by_en,
                        held_by_offer_week, cur_week):
    """As-of-week features per enrollment, one pass, O(1) updates per week.

    Features (fixed order = C5_FEATURES):
      attendance_pct   : 100 * (present|late sessions through week w) / held
      mean_daily_clicks: clicks through w / (7*w) calendar days
      regularity       : 1/(1+CV of WEEKLY clicks; weeks with zero clicks count
                         as 0; 0.0 when the week-mean is 0 -> maximal irregularity)
      score_so_far     : SUM(score*weight/100) over items due <= w (non-null)
      graded_ratio     : (# of the blueprint's 9 items due <= w with a score)/9

    A week row is emitted only once the offering has held >= 1 session by w.
    Completed-term enrollments emit weeks 1..12 (target = final engineered
    mark); current-term enrollments emit only cur_week (target unknown).
    """
    by_week = {w: [] for w in range(1, 13)}
    live = []
    for en, meta in en_rows.items():
        its = items_by_en.get(en, [])
        its_by_week = {}
        for w, s, wt in its:                      # pull is ordered by week_due
            its_by_week.setdefault(w, []).append((s, wt))
        cwk = clicks_week_by_en.get(en, {})
        awk = att_week_by_en.get(en, {})
        hwk = held_by_offer_week.get(meta["offering"], {})
        ymark = sum(s * wt / 100.0 for _, s, wt in its if s is not None) if its else None
        att_cum = held_cum = 0
        csum = csq = 0.0
        scum = gcnt = 0
        for w in range(1, 13):
            held_cum += hwk.get(w, 0)
            att_cum += awk.get(w, 0)
            if held_cum == 0:
                continue
            for s, wt in its_by_week.get(w, ()):
                if s is not None:
                    scum += s * wt / 100.0
                    gcnt += 1
            cw = float(cwk.get(w, 0))
            csum += cw
            csq += cw * cw
            mean_w = csum / w
            if mean_w > 0:
                cv = math.sqrt(max(0.0, csq / w - mean_w * mean_w)) / mean_w
                reg = 1.0 / (1.0 + cv)
            else:
                reg = 0.0
            feats = (100.0 * att_cum / held_cum, csum / (7.0 * w), reg,
                     scum, gcnt / 9.0)
            if meta["completed"]:
                by_week[w].append((en, meta["term"], feats, ymark))
            elif w == cur_week:
                live.append((en, meta["term"], feats, None))
    return by_week, live


def cols_from_rows(rows):
    X = [[1.0] * len(rows)]
    for f in range(len(C5_FEATURES)):
        X.append([t[2][f] for t in rows])
    return X


def ols_predict(coef, cols):
    return [sum(c * cc[j] for j, c in enumerate(coef) if c != 0.0)
            for i, cc in enumerate(zip(*cols))]


def section_C5(ctx, cur_week):
    by_week, live_rows = build_week_features(
        ctx["en_rows"], ctx["items_by_en"], ctx["clicks_week_by_en"],
        ctx["att_week_by_en"], ctx["held_by_offer_week"], cur_week)

    out = {
        "definition": ("per week w: OLS on [attendance%, mean daily clicks, "
                       "regularity, score-so-far, graded_ratio] fitted on the "
                       "train-term completed enrollments, validated on 2025B; "
                       "target = final engineered mark; band = +/-1.96*train "
                       "residual sd; logistic p(pass) fitted by IRLS "
                       "(8 iters, ridge 1e-6); all pure deterministic python"),
        "train_terms": list(TRAIN_TERMS), "val_term": VAL_TERM,
        "cleaned_layer_note": ("on data/cleaned the MNAR submission scores are "
                               "null (kept null by policy); as-of-week features "
                               "treat nulls as not-yet-graded, which skews "
                               "running-score features low — see "
                               "cleaning_report.recovery.mnar"),
        "per_week": [], "live": {},
    }
    models = {}
    for w in range(1, 13):
        tr = [t for t in by_week[w] if t[1] in TRAIN_TERMS and t[3] is not None]
        va = [t for t in by_week[w] if t[1] == VAL_TERM and t[3] is not None]
        if not tr or not va:
            continue
        Xtr, Xva = cols_from_rows(tr), cols_from_rows(va)
        ytr = [t[3] for t in tr]
        yva = [t[3] for t in va]
        coef, resid_sd = ols_fit(Xtr, ytr)
        errs = [yva[i] - p for i, p in enumerate(ols_predict(coef, Xva))]
        n_v = len(errs)
        mae = sum(abs(e) for e in errs) / n_v
        rmse = math.sqrt(sum(e * e for e in errs) / n_v)
        band = 1.96 * resid_sd
        cov = sum(1 for e in errs if abs(e) <= band) / n_v

        ytr_bin = [1.0 if v >= 40.0 else 0.0 for v in ytr]
        beta = irls_logit(Xtr, ytr_bin)
        pva = predict_logit(beta, Xva)
        yva_bin = [1.0 if v >= 40.0 else 0.0 for v in yva]
        models[w] = (coef, beta)
        out["per_week"].append({
            "week": w, "n_train": len(tr), "n_val": n_v,
            "mae": r(mae, 2), "rmse": r(rmse, 2),
            "resid_sd": r(resid_sd, 2), "band_halfwidth": r(band, 2),
            "coverage": r(cov, 3),
            "logreg_pass_prob": {"auc": r(auc_ours(yva_bin, pva), 3),
                                 "brier": r(brier_ours(yva_bin, pva), 4),
                                 "acc_at_0p5": r(sum(1 for pi, yi in
                                                     zip(pva, yva_bin)
                                                     if (pi >= 0.5) == (yi == 1.0))
                                                 / len(yva_bin), 3)},
        })

    # live faces: current-term enrollments scored with the freeze-week models
    if live_rows and cur_week in models:
        coef, beta = models[cur_week]
        Xlv = cols_from_rows(live_rows)
        pmarks = ols_predict(coef, Xlv)
        ppass = predict_logit(beta, Xlv)
        out["live"] = {
            "week": cur_week, "n_enrollments": len(live_rows),
            "mean_predicted_mark": r(sum(pmarks) / len(pmarks), 2),
            "mean_p_pass": r(sum(ppass) / len(ppass), 3),
            "n_risk_p_below_0p5": sum(1 for p in ppass if p < 0.5),
            "note": ("uses the week-%d fitted models on current-term (2026A) "
                     "features; outcome unknown, these are live faces only" % cur_week),
        }
    return out
