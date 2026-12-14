import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { usePanelDismiss, useData, Insights, alertTip, Fig, Tiles, Tile, Logo, Donut, LETTER_COLORS, NAVY, BLUE, ORG, GREY, LIGHT, PURPLE, GREEN } from "./ui";
import type { CollegeData, ModuleDetail } from "./types";
import { collegeTips } from "./advice";
import type { Tip } from "./ui";

export function CShell({ page, children }: { page: string; children: React.ReactNode }) {
  usePanelDismiss();
  const nav = useNavigate();
  return (<>
    <header><Link to="/college"><Logo /></Link>
      <button className="chip" onClick={() => document.getElementById("panel")?.classList.toggle("hide")}>
        <span className="av">ED</span><b>EDIN · College</b></button></header>
    <nav>{[["home", "/college", "Home"], ["modules", "/college/modules", "Modules"],
           ["instructors", "/college/instructors", "Instructors"],
           ["equity", "/college/equity", "Equity"], ["trends", "/college/trends", "Trends"]]
      .map(([k, to, t]) => <Link key={k} to={to} className={page === k ? "on" : ""}>{t}</Link>)}</nav>
    <div id="panel" className="card hide"><h2>College view</h2><dl>
      <dt>Access</dt><dd>Institution-wide (no sign-in)</dd>
      <dt>Covers</dt><dd>All 40 modules · 5 terms · 2,000 students</dd>
      <dt>Data</dt><dd>The cleaned layer, frozen at week 8</dd></dl>
      <button className="btn" onClick={() => nav("/")}>Exit to landing</button></div>
    <main>{children}</main>
  </>);
}

export function CHome() {
  const c = useData<CollegeData>("college.json");
  const [ov, setOv] = useState<string | null>(null);
  if (!c) return <p className="muted">Loading the campus picture…</p>;
  const h = c.home;
  const tg = (k: string) => setOv(ov === k ? null : k);
  const done = c.trends.by_term.filter((t) => t.pass_pct != null);
  const att = c.trends.by_term.filter((t) => t.attendance_rate != null);
  const peaks = [...c.trends.drop_weeks].sort((a, b) => b.withdrawn - a.withdrawn).slice(0, 3);
  const items: Tip[] = [...h.alerts.map((a) => alertTip(a, a.kind === "Module watch" ? `#/college/modules/${a.text.split(" ")[0]}` : undefined)),
    ...collegeTips(c).filter((t) => t.topic !== "watch" && t.topic !== "equity")];
  const more = (to: string, label: string) => <p style={{ marginTop: 10 }}><Link to={to}>{label} →</Link></p>;
  return (<>
    <h1>Campus overview</h1>
    <p className="muted">Completed terms 2024A–2025B plus the live 2026A snapshot, frozen at week {h.week}.</p>
    <Tiles>
      <Tile span="Students this term" b={h.students_now} small={`in ${h.courses_now} courses — click to expand`} on={ov === "stu"} onClick={() => tg("stu")}
        detail={<>
          <p>Modules with the most students under 50%:</p>
          <table><thead><tr><th>Module</th><th>Students</th><th>Below 50%</th></tr></thead><tbody>
            {[...c.attention].sort((a, b) => b.below50 - a.below50).slice(0, 5).map((m) => <tr key={m.code} onClick={() => (window.location.hash = `#/college/modules/${m.code}`)}>
              <td>{m.code} {m.title}</td><td>{m.students}</td><td>{m.below50}</td></tr>)}
          </tbody></table>{more("/college/modules", "See all modules")}</>} />
      <Tile span="Pass-any rate" b={`${h.pass_pct}%`} small="pass + distinction — click to expand" on={ov === "pass"} onClick={() => tg("pass")}
        detail={<>
          <table><thead><tr><th>Term</th><th>Pass</th><th>Distinction</th><th>Fail</th></tr></thead><tbody>
            {done.map((t) => <tr key={t.term_id} style={{ cursor: "default" }}><td>{t.term}</td>
              <td>{((t.pass_pct ?? 0) - (t.distinction_pct ?? 0)).toFixed(1)}%</td><td>{t.distinction_pct ?? "—"}%</td><td>{t.fail_pct ?? "—"}%</td></tr>)}
          </tbody></table>{more("/college/trends", "See the outcome mix per term")}</>} />
      <Tile span="Withdrawn" b={`${h.withdrawn_pct}%`} small="of completed — click to expand" on={ov === "wd"} onClick={() => tg("wd")}
        detail={<>
          <p>Weeks with the most withdrawals: {peaks.map((w) => `week ${w.week} (${w.withdrawn})`).join(", ")}.</p>
          <table><thead><tr><th>Term</th><th>Withdrawn</th></tr></thead><tbody>
            {done.map((t) => <tr key={t.term_id} style={{ cursor: "default" }}><td>{t.term}</td><td>{t.withdrawn_pct ?? "—"}%</td></tr>)}
          </tbody></table>{more("/college/trends", "See when students quit")}</>} />
      <Tile span="Campus attendance" b={`${h.attendance_rate}%`} small="present or late — click to expand" on={ov === "att"} onClick={() => tg("att")}
        detail={<>
          <table><thead><tr><th>Term</th><th>Attendance</th><th>Change</th></tr></thead><tbody>
            {att.map((t, i) => <tr key={t.term_id} style={{ cursor: "default" }}><td>{t.term}</td><td>{t.attendance_rate}%</td>
              <td>{i ? `${(t.attendance_rate! - att[i - 1].attendance_rate!) >= 0 ? "+" : ""}${(t.attendance_rate! - att[i - 1].attendance_rate!).toFixed(1)} pts` : "—"}</td></tr>)}
          </tbody></table>{more("/college/trends", "See the attendance trend")}</>} />
      <Tile span="Below 50%" b={`${c.below50_share}%`} small="of standings — click to expand" on={ov === "b50"} onClick={() => tg("b50")}
        detail={<>
          <p>Instructors with the highest share of standings under 50%:</p>
          <table><thead><tr><th>Instructor</th><th>Below 50%</th><th>Students</th></tr></thead><tbody>
            {[...c.instructors].filter((i) => i.below50 != null).sort((a, b) => b.below50! - a.below50!).slice(0, 5).map((i) => <tr key={i.instructor_id} onClick={() => (window.location.hash = `#/college/instructors/${i.instructor_id}`)}>
              <td>{i.name}</td><td>{i.below50}%</td><td>{i.students.toLocaleString("en-US")}</td></tr>)}
          </tbody></table>{more("/college/instructors", "See all instructors")}</>} />
    </Tiles>
    <div className="two">
      <div className="card"><h2>Students by letter (campus)</h2>
        <div className="ringwrap"><Donut labels={c.letters.labels} values={c.letters.hist}
          colors={c.letters.labels.map((l) => LETTER_COLORS[l] || LIGHT)} /></div>
        <p className="cm">Letter scale: A ≥ 85, B ≥ 70, C ≥ 55, D ≥ 40.</p></div>
      <div className="card"><h2>Students by quartile (campus)</h2>
        <div className="ringwrap"><Donut labels={c.quartiles.labels} values={c.quartiles.counts}
          colors={[GREEN, BLUE, LIGHT, ORG]} /></div>
        <p className="cm">Four near-equal groups — the synthetic world spreads standings almost uniformly.</p></div>
    </div>
    <Tiles>
      <Tile span="Final results so far" b={Object.values(h.results).reduce((a, v) => a + v, 0).toLocaleString("en-US")} small={Object.entries(h.results).map(([k, v]) => `${v} ${k}`).join(" · ")} />
      <Tile span="Recorded scores" b={h.n_submissions.toLocaleString("en-US")} small={`${h.missing_pct}% of submission scores are missing (MNAR)`} />
    </Tiles>
    <Insights items={items} />
    <p className="muted">Class averages only include recorded scores. Low scores are more likely to be missing, so real averages may be a little lower.</p>
  </>);
}

export function CModules() {
  const c = useData<CollegeData>("college.json");
  const [q, setQ] = useState("");
  const [sort, setSort] = useState<{ key: string; dir: 1 | -1 }>({ key: "pass_any_pct", dir: -1 });
  if (!c) return <p className="muted">Loading…</p>;
  const clickSort = (key: string) =>
    setSort((s) => (s.key === key ? { key, dir: (s.dir === 1 ? -1 : 1) } : { key, dir: key === "code" ? 1 : -1 }));
  const val = (m: import("./types").ModuleRow, k: string) =>
    k === "code" ? m.code : (m[k as keyof import("./types").ModuleRow] as number ?? -1);
  const L0 = c.modules.filter((m) => (m.code + " " + m.title).toLowerCase().includes(q.toLowerCase()));
  const L = [...L0].sort((a, b) => {
    const va = val(a, sort.key), vb = val(b, sort.key);
    if (typeof va === "string") return String(va).localeCompare(String(vb)) * sort.dir;
    return ((va as number) - (vb as number)) * sort.dir;
  });
  const hardest = [...c.modules].filter((x) => x.mean_score != null).sort((a, b) => a.mean_score! - b.mean_score!).slice(0, 5);
  const easiest = [...c.modules].filter((x) => x.mean_score != null).sort((a, b) => b.mean_score! - a.mean_score!).slice(0, 5);
  const exportCsv = () => {
    const csv = ["code,title,enrolled,pass_any_pct,fail_pct,withdrawn_pct,mean_score",
      ...L.map((m) => [m.code, m.title, m.n, m.pass_any_pct, m.fail_pct, m.withdrawn_pct, m.mean_score].join(","))].join("\n");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(new Blob([csv], { type: "text/csv" }));
    a.download = "college_modules.csv"; a.click();
  };
  return (<>
    <h1>Modules</h1>
    <p className="muted">Completed terms, all {c.modules.length} modules. Rates with fewer than 30 students are hidden.</p>
    <div className="card">
      <div style={{ display: "flex", gap: 12, flexWrap: "wrap", marginBottom: 12 }}>
        <input id="srch" placeholder="Search module or title" aria-label="Search modules"
          value={q} onChange={(e) => setQ(e.target.value)} />
        <button className="btn" onClick={exportCsv}>Export (CSV)</button>
      </div>
      <div style={{ overflowX: "auto" }}><table>
        <thead><tr>
          {([["code", "Module"], ["title", "Title"], ["n", "Enrolled"], ["pass_any_pct", "Pass-any"],
             ["fail_pct", "Failed"], ["withdrawn_pct", "Withdrawn"], ["mean_score", "Mean score"]] as [string, string][])
            .map(([k, label]) => (
              <th key={k} className="sortable" onClick={() => clickSort(k)}>
                {label}{sort.key === k ? (sort.dir === 1 ? " ▲" : " ▼") : ""}
              </th>))}
          <th>Watch</th></tr></thead>
        <tbody>{L.map((m) => (
          <tr key={m.code} onClick={() => (window.location.hash = `#/college/modules/${m.code}`)}>
            <td><Link to={`/college/modules/${m.code}`}>{m.code}</Link></td><td>{m.title}</td><td>{m.n}</td>
            <td>{m.pass_any_pct ?? "—"}%</td><td>{m.fail_pct ?? "—"}%</td><td>{m.withdrawn_pct ?? "—"}%</td>
            <td>{m.mean_score ?? "—"}%</td><td>{m.watch && <span className="badge bad">fail rate</span>}</td></tr>))}
        </tbody></table></div>
    </div>
    <div className="two">
      <Fig title="Module difficulty league: hardest 5 (red) vs easiest 5 (green)" type="bar"
        capn={`Mean recorded score per module. Hardest: ${hardest.map((x) => x.code).join(", ")}.`}
        data={{ labels: [...hardest, ...easiest].map((m) => m.code), datasets: [
          { data: [...hardest, ...easiest].map((m) => m.mean_score),
            backgroundColor: [...hardest.map(() => ORG), ...easiest.map(() => GREEN)] }] }}
        options={{ indexAxis: "y", plugins: { legend: { display: false } },
          scales: { x: { min: 0, max: 100, title: { display: true, text: "Mean recorded score (%)" } } } }} />
      <Fig title={`Fail rate per module (watch line at ${c.home.fail_watch_pct}%)`} type="bar"
        capn={(() => {
          const flagged = c.modules.filter((m) => m.watch);
          return flagged.length
            ? `Orange modules sit above the ${c.home.fail_watch_pct}% fail-rate watch line (${flagged.map((m) => m.code).join(", ")}) — the support-targeting list.`
            : `No module currently exceeds the ${c.home.fail_watch_pct}% fail-rate watch line, so none are highlighted.`;
        })()}
        data={{ labels: c.modules.map((m) => m.code), datasets: [
          { type: "bar", label: "Fail rate (%)", data: c.modules.map((m) => m.fail_pct),
            backgroundColor: c.modules.map((m) => (m.watch ? ORG : LIGHT)) },
          // draw the watch line the title promises (it was never rendered before)
          { type: "line", label: `Watch line (${c.home.fail_watch_pct}%)`,
            data: c.modules.map(() => c.home.fail_watch_pct),
            borderColor: ORG, borderDash: [5, 5], pointRadius: 0 }] }}
        options={{ plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: "Module" } }, y: { min: 0, title: { display: true, text: "Failed (%)" } } } }} />
    </div>
  </>);
}

// fixed category order + colors: the old code assigned colors by JSON key
// order, which differs per module (20 orderings across 40 modules), so Fail
// got the calm blue somewhere and Distinction the alarm orange elsewhere
const RESULT_ORDER: [string, string][] = [["Pass", BLUE], ["Distinction", GREEN], ["Fail", ORG], ["Withdrawn", GREY]];

export function CModule() {
  const { code } = useParams();
  const m = useData<ModuleDetail>(`modules/${code}.json`);
  const [ov, setOv] = useState<string | null>(null);
  if (!m) return <p className="muted">Loading module…</p>;
  return (<>
    <p><Link to="/college/modules">← Modules</Link></p>
    <div className="card"><h1 style={{ margin: 0 }}>{m.title}</h1>
      <p className="muted" style={{ margin: "4px 0 0" }}>{m.code} · {m.n_enrollments} enrollments (completed terms)</p></div>
    <Tiles>
      <Tile span="Pass-any rate" b={`${m.pass_any_pct}%`} small="pass + distinction" />
      <Tile span="Mean recorded score" b={`${m.mean_score}%`} small={`of ${m.n_scores.toLocaleString("en-US")} graded submissions`} on={ov === "mean"} onClick={() => setOv(ov === "mean" ? null : "mean")}
        detail={<>
          {m.score_trend?.length ? <table><thead><tr><th>Term</th><th>Average</th><th>Scores</th></tr></thead><tbody>
            {m.score_trend.map((t) => <tr key={t.term} style={{ cursor: "default" }}><td>{t.term}</td><td>{t.avg ?? "—"}%</td><td>{t.n.toLocaleString("en-US")}</td></tr>)}
          </tbody></table> : <p className="muted">No term breakdown available.</p>}
          <p className="muted">The low tail is partly missing (MNAR), so this mean runs a little high.</p></>} />
    </Tiles>
    <div className="two">
      <Fig title="Score distribution of the module" type="bar"
        capn={`${m.n_scores.toLocaleString("en-US")} graded scores; the low tail is partly MNAR — missing scores are mostly low ones.`}
        data={{ labels: m.hist.map((_, i) => `${i * 10}–${i * 10 + 10}`), datasets: [{ data: m.hist, backgroundColor: LIGHT }] }}
        options={{ plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: "Score (%)" } }, y: { beginAtZero: true, title: { display: true, text: "Submissions" } } } }} />
      <Fig title="Final results of the module" type="bar"
        capn="Counts of Pass, Distinction, Fail and Withdrawn across all completed terms."
        data={{ labels: RESULT_ORDER.filter(([k]) => k in m.results).map(([k]) => k),
          datasets: [{ data: RESULT_ORDER.filter(([k]) => k in m.results).map(([k]) => m.results[k]),
            backgroundColor: RESULT_ORDER.filter(([k]) => k in m.results).map(([, c]) => c) }] }}
        options={{ plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: "Result" } }, y: { beginAtZero: true, title: { display: true, text: "Enrollments" } } } }} />
    </div>
  </>);
}

export function CEquity() {
  const c = useData<CollegeData>("college.json");
  if (!c) return <p className="muted">Loading…</p>;
  const e = c.equity;
  const bs = e.per_band.map((x) => x.band);
  return (<>
    <h1>Equity: outcomes by IMD band</h1>
    <div className="card"><h2>Pooled gap</h2>
      <p><b>{e.gap.gap_pp} pp</b> between bands 8–10 ({e.gap.bands_hi_n.toLocaleString("en-US")} enrollments) and bands 1–3 ({e.gap.bands_lo_n.toLocaleString("en-US")}).</p>
      <p className="muted">This shows association, not cause.</p></div>
    <div className="two">
      <Fig title="Pass-any rate by IMD band" type="bar"
        capn="10 = most deprived (higher bands, more deprivation). The gap runs from the most deprived bands upward."
        data={{ labels: bs.map(String), datasets: [{ data: e.per_band.map((x) => x.pass_any_pct), backgroundColor: BLUE }] }}
        options={{ plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: "IMD band" } }, y: { min: 0, max: 100, title: { display: true, text: "Pass-any (%)" } } } }} />
      <Fig title="Withdrawal rate by IMD band" type="bar"
        capn="Deprivation shows up first as leaving, not failing."
        data={{ labels: bs.map(String), datasets: [{ data: e.per_band.map((x) => x.withdrawn_pct), backgroundColor: PURPLE }] }}
        options={{ plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: "IMD band" } }, y: { min: 0, title: { display: true, text: "Withdrawn (%)" } } } }} />
    </div>
    <p className="muted">{e.definition}. {e.mnar_pct}% of submission scores are missing (mostly low ones), so score averages run high; outcome rates do not.</p>
  </>);
}

export function CInstructors() {
  const nav = useNavigate();
  const c = useData<CollegeData>("college.json");
  const [sort, setSort] = useState<{ key: string; dir: 1 | -1 }>({ key: "students", dir: -1 });
  if (!c) return <p className="muted">Loading…</p>;
  const rows = c.instructors || [];
  const clickSort = (key: string) =>
    setSort((s) => (s.key === key ? { key, dir: (s.dir === 1 ? -1 : 1) } : { key, dir: key === "name" ? 1 : -1 }));
  const val = (r: (typeof rows)[number], k: string) =>
    k === "name" ? r.name : ((r[k as keyof typeof r] as number | null) ?? -1);
  const L = [...rows].sort((a, b) => {
    const va = val(a, sort.key), vb = val(b, sort.key);
    if (typeof va === "string") return String(va).localeCompare(String(vb)) * sort.dir;
    return ((va as number) - (vb as number)) * sort.dir;
  });
  const collegeAvg = c.college_avg;
  return (<>
    <h1>Instructors</h1>
    <p className="muted">One row per instructor: courses taught, students, the average of their courses' standings, pass rate at the 50% line, and grading progress. Aggregate, view-only — no individual student records. Click a row for the instructor's detail view.</p>
    <div className="card"><div style={{ overflowX: "auto" }}><table>
      <thead><tr>
        {([["name", "Instructor"], ["department", "Dept"], ["courses", "Courses"], ["students", "Students"],
           ["avg", "Avg standing"], ["pass50", "Pass rate"], ["below50", "Below 50%"], ["sd", "Spread"],
           ["graded_pct", "Graded %"], ["pending", "Pending"]] as [string, string][])
          .map(([k, label]) => (
            <th key={k} className="sortable" onClick={() => clickSort(k)}>
              {label}{sort.key === k ? (sort.dir === 1 ? " ▲" : " ▼") : ""}
            </th>))}
      </tr></thead>
      <tbody>{L.map((r) => (
        <tr key={r.instructor_id} className="click" onClick={() => nav(`/college/instructors/${r.instructor_id}`)}><td><Link to={`/college/instructors/${r.instructor_id}`}>{r.name}</Link></td><td>{r.department}</td><td>{r.courses}</td>
          <td>{r.students.toLocaleString("en-US")}</td><td>{r.avg ?? "—"}%</td><td>{r.pass50 ?? "—"}%</td>
          <td>{r.below50 ?? "—"}%</td><td>{r.sd ?? "—"}</td><td>{r.graded_pct ?? "—"}%</td><td>{r.pending}</td></tr>))}
      </tbody></table></div></div>
    <div className="two">
      <Fig title="Course averages by instructor" type="bar"
        capn={`One bar per instructor (average standing of their courses). The college average is ${collegeAvg}%.`}
        data={{ labels: L.map((r) => r.name), datasets: [
          { data: L.map((r) => r.avg), backgroundColor: LIGHT },
          { type: "line", label: "College average", data: L.map(() => collegeAvg), borderColor: ORG, borderDash: [5, 5], pointRadius: 0 }] }}
        options={{ plugins: { legend: { display: false } }, scales: {
          x: { ticks: { maxTicksLimit: 20 }, title: { display: true, text: "Instructor" } },
          y: { min: 0, max: 100, title: { display: true, text: "Average standing (%)" } } } }} />
      <Fig title="Grading progress per instructor" type="bar"
        capn="Share of each instructor's course weight that is graded so far."
        data={{ labels: L.map((r) => r.name), datasets: [{ data: L.map((r) => r.graded_pct), backgroundColor: GREEN }] }}
        options={{ plugins: { legend: { display: false } }, scales: {
          x: { ticks: { maxTicksLimit: 20 }, title: { display: true, text: "Instructor" } },
          y: { min: 0, max: 100, title: { display: true, text: "Graded (%)" } } } }} />
    </div>
  </>);
}


export function CInstructor() {
  const { iid } = useParams();
  const nav = useNavigate();
  const c = useData<CollegeData>("college.json");
  if (!c || !iid) return <p className="muted">Loading…</p>;
  const me = (c.instructors || []).find((r) => r.instructor_id === iid);
  const courses = (c.course_comparison || []).filter((r) => r.instructor_id === iid);
  if (!me) return <p className="muted">Instructor not found.</p>;
  return (<>
    <button className="btn" onClick={() => nav("/college/instructors")}>← All instructors</button>
    <div className="card"><h1 style={{ margin: 0 }}>{me.name}</h1>
      <p className="muted" style={{ margin: "4px 0 0" }}>{me.department} · {me.courses} courses · aggregate, view-only — no individual student records</p></div>
    <Tiles>
      <Tile span="Students" b={me.students.toLocaleString("en-US")} small="across all their course offerings" />
      <Tile span="Average standing" b={me.avg != null ? me.avg + "%" : "—"} small={`college average ${c.college_avg}%`} />
      <Tile span="Pass rate (≥ 50%)" b={me.pass50 != null ? me.pass50 + "%" : "—"} small="standings at or above the pass line" />
      <Tile span="Below 50%" b={me.below50 != null ? me.below50 + "%" : "—"} small="share of standings under the line" />
      <Tile span="Spread (SD)" b={me.sd ?? "—"} small="how varied their classes are" />
      <Tile span="Grading progress" b={me.graded_pct != null ? me.graded_pct + "%" : "—"} small={`${me.pending} item${me.pending === 1 ? "" : "s"} still pending`} />
    </Tiles>
    <h2>Their courses</h2>
    <div className="card"><div style={{ overflowX: "auto" }}><table>
      <thead><tr><th>Course</th><th>Term</th><th>Students</th><th>Avg standing</th><th>Median</th><th>Pass rate</th><th>Below 50%</th><th>Graded %</th></tr></thead>
      <tbody>{courses.map((r) => (
        <tr key={r.offering_id}><td>{r.code} {r.title}</td><td>{r.term}</td>
          <td>{r.students.toLocaleString("en-US")}</td><td>{r.avg ?? "—"}%</td><td>{r.median ?? "—"}%</td>
          <td>{r.pass50 ?? "—"}%</td><td>{r.below50 ?? "—"}%</td><td>{r.graded_pct ?? "—"}%</td></tr>))}
      </tbody></table></div>
      <p className="muted">These are aggregate course views — the college sees level and spread, never a named student.</p></div>
    <div className="two">
      <Fig title="Course averages vs the college average" type="bar"
        capn={`One bar per course they teach. The dashed line is the college average (${c.college_avg}%).`}
        data={{ labels: courses.map((r) => `${r.code} · ${r.term}`), datasets: [
          { data: courses.map((r) => r.avg), backgroundColor: LIGHT },
          { type: "line", label: "College average", data: courses.map(() => c.college_avg), borderColor: ORG, borderDash: [5, 5], pointRadius: 0 }] }}
        options={{ plugins: { legend: { display: false } }, scales: {
          x: { ticks: { maxTicksLimit: 12 } },
          y: { min: 0, max: 100, title: { display: true, text: "Average standing (%)" } } } }} />
      <div className="card"><h2>Assessment balance</h2>
        <div style={{ overflowX: "auto" }}><table>
          <thead><tr><th>Category</th><th>Items</th><th>Total weight</th></tr></thead>
          <tbody>{(["quiz", "assignment", "midterm", "final_exam"] as const).map((cat) => (
            <tr key={cat}><td>{cat === "final_exam" ? "Final exam" : cat[0].toUpperCase() + cat.slice(1)}</td>
              <td>{me.balance[cat]?.items ?? 0}</td><td>{me.balance[cat]?.weight ?? "—"}%</td></tr>))}
          </tbody></table></div>
        <p className="cm">The mix of assessment types across all of this instructor's courses — the balance check from the manual's instructor view.</p></div>
    </div>
  </>);
}

export function CTrends() {
  const c = useData<CollegeData>("college.json");
  if (!c) return <p className="muted">Loading…</p>;
  const t = c.trends, rows = t.by_term;
  return (<>
    <h1>Trends across terms</h1>
    <div className="two">
      <Fig title="Outcome mix per term" type="bar"
        capn="Pass (excluding distinctions), Distinction, Fail and Withdrawn per term. 2026A is partial by design."
        data={{ labels: rows.map((x) => x.term), datasets: [
          // pass_pct is pass-ANY (pass + distinction); subtract distinctions so
          // the stack doesn't double-count them (it summed to ~159% and the
          // y-max 100 clip hid the Fail/Withdrawn bands entirely)
          { label: "Pass", data: rows.map((x) => (x.pass_pct ?? 0) - (x.distinction_pct ?? 0)), backgroundColor: NAVY },
          { label: "Distinction", data: rows.map((x) => x.distinction_pct), backgroundColor: LIGHT },
          { label: "Fail", data: rows.map((x) => x.fail_pct), backgroundColor: ORG },
          { label: "Withdrawn", data: rows.map((x) => x.withdrawn_pct), backgroundColor: GREY }] }}
        options={{ scales: { x: { stacked: true, title: { display: true, text: "Term" } }, y: { stacked: true, max: 100, title: { display: true, text: "% of enrollments" } } } }} />
      <Fig title="Campus attendance per term" type="line"
        capn="Share of present+late across all sessions of the term."
        data={{ labels: rows.map((x) => x.term), datasets: [{ label: "Attendance %", data: rows.map((x) => x.attendance_rate), borderColor: NAVY, backgroundColor: NAVY }] }}
        options={{ scales: { x: { title: { display: true, text: "Term" } }, y: { min: 0, max: 100, title: { display: true, text: "Present+late (%)" } } } }} />
      <Fig title="Engagement per term" type="bar"
        capn="Mean clicks per platform record (student × course × day). Differences between terms are small; the axis starts at 9 to make them visible."
        data={{ labels: rows.map((x) => x.term), datasets: [{ data: rows.map((x) => x.mean_clicks_per_record), backgroundColor: BLUE }] }}
        options={{ plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: "Term" } }, y: { suggestedMin: 9, title: { display: true, text: "Mean clicks per record" } } } }} />
      <Fig title="When students quit" type="bar"
        capn="Withdrawals by term week, all completed terms — steady from week 3, peaking at week 9, then easing off: mid-term and week 9 are the windows for retention support."
        data={{ labels: t.drop_weeks.map((x) => "Week " + x.week), datasets: [{ data: t.drop_weeks.map((x) => x.withdrawn), backgroundColor: PURPLE }] }}
        options={{ plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: "Term week" } }, y: { beginAtZero: true, title: { display: true, text: "Withdrawn" } } } }} />
    </div>
    <div className="two">
      <Fig title="Workload: weight due per week (live term)" type="bar"
        capn="Weight falling due per week across all live courses — the crunch weeks the calendar should avoid."
        data={{ labels: c.workload.map((x) => "Week " + x.week), datasets: [
          { data: c.workload.map((x) => x.weight), backgroundColor: c.workload.map((x) => (x.weight >= 150 ? ORG : BLUE)) }] }}
        options={{ plugins: { legend: { display: false } }, scales: {
          x: { title: { display: true, text: "Term week" } },
          y: { beginAtZero: true, title: { display: true, text: "Weight due (% across courses)" } } } }} />
    </div>
    <div className="two">
      <Fig title="Category performance (campus)" type="bar"
        capn="Mean recorded score per assessment category — assignments, quizzes, midterms and finals sit close together."
        data={{ labels: c.category_perf.map((x) => x.category), datasets: [
          { label: "Mean %", data: c.category_perf.map((x) => x.mean), backgroundColor: BLUE },
          { type: "line", label: "Median %", data: c.category_perf.map((x) => x.median), borderColor: ORG, borderDash: [6, 4] }] }}
        options={{ scales: { x: { title: { display: true, text: "Category" } }, y: { min: 0, max: 100, title: { display: true, text: "Score (%)" } } } }} />
    </div>
    <p className="muted">{t.note}</p>
  </>);
}
