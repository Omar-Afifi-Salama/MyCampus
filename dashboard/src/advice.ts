import type { StudentData, Offering, CollegeData } from "./types";
import { avg, med } from "./ui";
import type { Tip } from "./ui";



const mean = (a: number[]) => (a.length ? a.reduce((s, x) => s + x, 0) / a.length : null);

export function studentTips(me: StudentData): Tip[] {
  const tips: Tip[] = [];
  const cur = me.courses.filter((c) => c.current);
  const graded = cur.filter((c) => c.standing != null);
  if (graded.length >= 2) {
    const s = [...graded].sort((a, b) => a.standing! - b.standing!);
    const lo = s[0], hi = s[s.length - 1];
    if (hi.standing! - lo.standing! >= 10)
      tips.push({ level: "info", title: "Where to focus", text: `${lo.code} is your weakest current course (${lo.standing}%) and ${hi.code} your strongest (${hi.standing}%). Shifting some study time toward ${lo.code} will lift your overall result most.` });
  }
  const w = me.wellbeing;
  if (w && w.dates.length >= 5) {
    const n = 14;
    const S = w.sleep.slice(-n), ST = w.stress.slice(-n);
    const sa = avg(S);
    const [lo, hi] = w.band;
    if (sa != null && sa < lo)
      tips.push({ level: "warn", title: "Sleep", text: `You average ${sa.toFixed(1)} h over your last ${S.length} entries, below the ${lo}–${hi} h range.` });
    const ms = med(ST);
    if (ms != null && ms >= 4)
      tips.push({ level: "warn", title: "Stress", text: `Your median stress is ${ms}/5 lately. Consider a break, or talk to a friend or the campus counselling service.` });
    const low: number[] = [], ok: number[] = [];
    w.sleep.forEach((v, i) => { const m = w.mood[i]; if (v == null || m == null) return; (v < lo ? low : ok).push(m); });
    const a = mean(low), b = mean(ok);
    if (low.length >= 5 && ok.length >= 5 && a != null && b != null && b - a >= 0.5)
      tips.push({ level: "info", title: "Sleep and mood", text: `On nights under ${lo} h your next-day mood averaged ${a.toFixed(1)}/5, versus ${b.toFixed(1)}/5 after a full night.` });
  }
  return tips;
}

export function offeringTips(off: Offering): Tip[] {
  const tips: Tip[] = [];
  const cs = off.class_stats;
  const risk = cs.risk || 60;
  const both = off.roster.filter((s) => s.standing != null && s.standing < risk && s.absence != null && s.absence >= (cs.red || 25));
  if (both.length)
    tips.push({ level: "bad", title: "Contact these students first", text: `${both.length} student${both.length > 1 ? "s are" : " is"} both below ${risk}% and absent ${cs.red || 25}% or more: ${both.slice(0, 4).map((s) => s.name).join(", ")}${both.length > 4 ? ` and ${both.length - 4} more` : ""}.` });
  const hiAbs = off.roster.filter((s) => s.absence != null && s.absence >= (cs.red || 25)).length;
  if (hiAbs && !both.length)
    tips.push({ level: "warn", title: "High absence", topic: "absence", text: `${hiAbs} student${hiAbs > 1 ? "s have" : " has"} missed 25% or more of sessions and may lose final-exam eligibility.` });
  const scored = off.items.filter((i) => i.done && i.stats && i.stats.median != null);
  if (scored.length >= 2) {
    const sorted = [...scored].sort((a, b) => a.stats!.median! - b.stats!.median!);
    const lo = sorted[0];
    const others = mean(sorted.slice(1).map((i) => i.stats!.median!))!;
    if (lo.stats!.median! < 60 && others - lo.stats!.median! >= 10)
      tips.push({ level: "warn", title: `${lo.type} ${lo.no ?? ""} was much harder`, text: `Its median was ${lo.stats!.median}% against about ${others.toFixed(0)}% on the other items. Check the question set or re-teach that topic.` });
  }
  const unmarked = off.items.filter((i) => i.done && !i.stats).length;
  if (unmarked)
    tips.push({ level: "warn", title: "Marking behind", text: `${unmarked} past-due item${unmarked > 1 ? "s have" : " has"} no marks recorded yet.` });
  const pv = off.previous.filter((p) => p.avg != null).map((p) => p.avg as number);
  if (pv.length && cs.mean != null) {
    const d = cs.mean - mean(pv)!;
    if (Math.abs(d) >= 5)
      tips.push({ level: "info", title: "Compared with earlier terms", text: `This class averages ${cs.mean}%, ${Math.abs(d).toFixed(1)} pts ${d > 0 ? "above" : "below"} earlier runs of the course.` });
  }
  const cw = off.week || 99;
  const wk: Record<number, number> = {};
  off.items.filter((i) => !i.done && i.week >= cw).forEach((i) => { wk[i.week] = (wk[i.week] || 0) + i.weight; });
  const crunch = Object.entries(wk).filter(([, v]) => v >= 30).map(([k]) => k);
  if (crunch.length)
    tips.push({ level: "info", title: "Upcoming crunch", text: `Week ${crunch.join(", ")} already ha${crunch.length > 1 ? "ve" : "s"} 30% or more of the grade due. Avoid adding work there.` });
  if (!tips.length)
    tips.push({ level: "good", title: "Nothing flagged", text: "No students or assessments in this course are showing warning signs." });
  return tips;
}

export function collegeTips(c: CollegeData): Tip[] {
  const tips: Tip[] = [];
  const watch = c.modules.filter((m) => m.watch);
  if (watch.length)
    tips.push({ level: "bad", title: "Modules above the fail-rate line", topic: "watch", text: `${watch.map((m) => `${m.code} (${m.fail_pct}%)`).slice(0, 5).join(", ")}${watch.length > 5 ? ` and ${watch.length - 5} more` : ""} exceed ${c.home.fail_watch_pct}% fails. Target support here first.` });
  const rated = c.modules.filter((m) => m.pass_any_pct != null && m.n >= 30).sort((a, b) => a.pass_any_pct! - b.pass_any_pct!);
  if (rated.length && c.home.pass_pct != null && rated[0].pass_any_pct! <= c.home.pass_pct - 5)
    tips.push({ level: "warn", title: "Lowest pass rate", text: `${rated[0].code} ${rated[0].title} passes ${rated[0].pass_any_pct}% with ${rated[0].withdrawn_pct ?? "—"}% withdrawing. Review its teaching and assessment load.` });
  const dw = [...c.trends.drop_weeks].sort((a, b) => b.withdrawn - a.withdrawn)[0];
  if (dw)
    tips.push({ level: "info", title: "Retention window", text: `Withdrawals peak in week ${dw.week} (${dw.withdrawn}). Check in with at-risk students a week or two before.` });
  const g = c.equity.gap;
  if (g.gap_pp != null)
    tips.push({ level: Math.abs(g.gap_pp) >= g.watch_pp ? "bad" : "info", title: "Equity gap", topic: "equity", text: `Pass rates differ by ${g.gap_pp} pp between IMD bands 8–10 and bands 1–3${Math.abs(g.gap_pp) >= g.watch_pp ? `, over the ${g.watch_pp} pp watch line` : ""}. This shows association, not cause.` });
  const slow = [...c.instructors].filter((i) => i.graded_pct != null).sort((a, b) => a.graded_pct! - b.graded_pct!)[0];
  if (slow && slow.pending)
    tips.push({ level: "warn", title: "Grading progress", text: `${slow.name} has graded ${slow.graded_pct}% of their course weight with ${slow.pending} item${slow.pending === 1 ? "" : "s"} pending, the furthest behind.` });
  const bt = c.trends.by_term.filter((t) => t.attendance_rate != null);
  if (bt.length >= 2) {
    const d = bt[bt.length - 1].attendance_rate! - bt[bt.length - 2].attendance_rate!;
    if (d <= -2)
      tips.push({ level: "warn", title: "Attendance falling", text: `Attendance fell ${Math.abs(d).toFixed(1)} pts from ${bt[bt.length - 2].term} to ${bt[bt.length - 1].term}.` });
  }
  const peak = [...c.workload].sort((a, b) => b.weight - a.weight)[0];
  if (peak && peak.weight >= 150)
    tips.push({ level: "info", title: "Assessment crunch", text: `Week ${peak.week} carries ${peak.weight}% of weight across live courses. Consider moving a deadline.` });
  if (!tips.length) tips.push({ level: "good", title: "Nothing flagged", text: "No campus-level warning signs right now." });
  return tips;
}
