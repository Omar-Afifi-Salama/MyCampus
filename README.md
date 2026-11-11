# MyCampus — a synthetic campus dataset with provable cleaning

Course project for **AMS 1910: Introduction to Data Science**.
Team: Omar Afifi · Mohamed Sherif · Doaa Mostafa — Instructor: Yahia Tohamy.

We build a complete synthetic campus (2,000 students, 40 courses, 5 terms —
about 3.1 million daily activity logs), deliberately break the data in twelve
documented ways, clean it with stated rules, and **prove every repair** against
the withheld true values. Then we analyse behaviour → outcome links, predict
final grades week by week with honest error bands, and check outcomes across
socio-economic bands.

The whole dataset reproduces from one seed string:

```
python3 generate_data.py     # builds the clean world        (~7 s)
python3 make_messy.py        # plants 12 defect types        (~18 s)
python3 clean_data.py        # cleans + writes the proof     (~50 s)
```

Same commands, same machine or not — the output is byte-identical, because
every random draw flows from one seeded stream.

## The quality story in one table

Run `python3 quality_checks.py` and it checks both versions against the five
rules from the course manual:

| Check | Raw data | Cleaned data |
|---|---|---|
| 1. Unique IDs | Fail — 18,137 duplicates | Pass |
| 2. Weights sum to 100 | Fail — 4 offerings at 92% | Pass — 200/200 |
| 3. Scores within limits | Fail — 615 violations | Pass |
| 4. Valid date sequences | Fail — 40 backdated | Pass |
| 5. Ungraded = blank, not 0 | Pass | Pass |

Every repair is checked against an answer key the generator wrote before the
data was dirtied — see `data/cleaning_report.json` after a run.

## Repo layout

| Path | What it is |
|---|---|
| `gen/` | The generator package: behaviour laws, one RNG stream, 12 tables |
| `messy/` | The imperfection layer: 12 defect blocks, each logged with its true values |
| `cleaning/` | The cleaning pipeline: stages S0–S10, one rule per problem |
| `generate_data.py`, `make_messy.py`, `clean_data.py` | Thin CLIs into the packages |
| `eda.py` | Computes the analysis values (behaviour terciles, prediction backtest, equity gap) |
| `quality_checks.py` | The five quality checks, raw vs cleaned |
| `export_phase2.py` | Builds the Phase-2 submission data files |
| `SCHEMA.md` | The full data dictionary and design contract |
| `VALUES.md` | Every analysis value the project must produce |
| `phase2/` | Phase-2 report source + diagram |
| `proposal.md`, `proposal-final.md` | The project proposal (source text) |
| `images/` | Dashboard screenshots used in the proposal |

## Documents

- `proposal-final.md` — the project proposal
- `phase2/PHASE2_REPORT.md` — the Phase-2 dataset report
- Both render to PDF with the small scripts next to them (`frontend-preview/impdf.mjs`, `phase2/make_pdf.mjs` — kept locally, not committed).

## Notes

- No real data anywhere: every row is synthetic, generated under stated
  behaviour laws (diligence → ability/engagement/attendance, a calibrated
  socio-economic drag, deadline effects, dropout behaviour).
- The wellbeing module covers only an opt-in cohort; instructors never see it.
- MNAR scores are deliberately **never imputed** — the bias they would cause
  is measured and disclosed instead.
