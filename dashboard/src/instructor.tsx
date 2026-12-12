import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useData, useDataMany, Fig, Tiles, Tile, Logo, HistChart, Pic, NAVY, BLUE, ORG, GREY, LIGHT } from "./ui";
import type { Offering, InstructorData } from "./types";

export function Shell({ page, children }: { page: string; children: React.ReactNode }) {
  const { iid } = useParams();
  const inst = useData<InstructorData>(`instructors/index/${iid}.json`);
  const nav = useNavigate();
  if (!inst) return <main className="muted">Loading…</main>;
  const ini = inst.name.split(" ").map((w) => w[0]).slice(0, 2).join("").toUpperCase();
  const L: [string, string, string][] = [
    ["home", `/i/${iid}`, "Home"], ["courses", `/i/${iid}/courses`, "Courses"],
    ["needs", `/i/${iid}/needs`, "Needs attention"], ["history", `/i/${iid}/history`, "Teaching history"]];
  return (<>
    <header><Link to={`/i/${iid}`}><Logo /></Link>
      <button className="chip" onClick={() => document.getElementById("panel")?.classList.toggle("hide")}>
        <span className="av">{ini}</span><b>{inst.name}</b></button></header>
    <nav>{L.map(([k, to, t]) => <Link key={k} to={to} className={page === k ? "on" : ""}>{t}</Link>)}</nav>
    <div id="panel" className="card hide"><h2>Your profile</h2><dl>
      <dt>Full name</dt><dd>{inst.name}</dd><dt>Instructor ID</dt><dd>{inst.instructor_id}</dd>
      <dt>Department</dt><dd>{inst.department}</dd></dl>
      <button className="btn" onClick={() => nav("/")}>Sign out</button></div>
    <main>{children}</main>
  </>);
}

export function IHome() {
  const { iid } = useParams();
  const me = useData<InstructorData>(`instructors/index/${iid}.json`);
  const cur = (me || { courses: [] }).courses.filter((c) => c.is_current);
  const offerings = useDataMany<Offering>(cur.map((c) => `offerings/${c.offering_id}.json`));
  if (!me || !offerings) return <p className="muted">Loading…</p>;
  const alerts: { level: string; kind: string; text: string }[] = [];
  cur.forEach((c, i) => {
    const off = offerings[i];
    if (!off) return;
    const lo = off.roster.filter((s) => s.standing != null && s.standing < 60);
    if (lo.length) alerts.push({ level: "danger", kind: `At risk · ${c.module_code} ${c.title}`,
      text: `${lo.length} student${lo.length > 1 ? "s" : ""} below 60%: ` + lo.slice(0, 5).map((s) => `${s.name} (${s.standing}%)`).join(", ") + (lo.length > 5 ? ` and ${lo.length - 5} more` : "") + "." });
    const ha = off.roster.filter((s) => s.absence != null && s.absence >= 25);
    if (ha.length) alerts.push({ level: "danger", kind: `Absence · ${c.module_code} ${c.title}`,
      text: `${ha.length} student${ha.length > 1 ? "s" : ""} absent 25% or more: ` + ha.slice(0, 5).map((s) => s.name).join(", ") + (ha.length > 5 ? ` and ${ha.length - 5} more` : "") + "." });
  });
  const nowStudents = offerings.reduce((s, o) => s + (o ? o.active : 0), 0);
  return (<>
    <h1>{me.name}</h1>
    <Tiles>
      <Tile span="Students you are teaching" b={nowStudents} small={`in ${cur.length} course${cur.length === 1 ? "" : "s"} this semester, week 8`} />
      <Tile span="Courses you teach" b={me.courses.length} small="across all semesters" />
    </Tiles>
    <h2 style={{ marginTop: 24 }}>Needs your attention</h2>
    {alerts.length ? alerts.map((a, i) => <div key={i} className={`alert ${a.level}`}><b>{a.kind}</b>{a.text}</div>)
      : <div className="card">Nothing needs your attention right now.</div>}
  </>);
}

export function ICourses() {
  const { iid } = useParams();
  const me = useData<InstructorData>(`instructors/index/${iid}.json`);
  const [term, setTerm] = useState<string | null>(null);
  if (!me) return <p className="muted">Loading…</p>;
  const ts = [...new Map(me.courses.map((c) => [c.term_id, c.term_name])).entries()];
  const t = term || (me.courses.find((c) => c.is_current) || {}).term_id || "all";
  const L = me.courses.filter((c) => t === "all" || c.term_id === t);
  return (<>
    <h1>Courses</h1>
    <div className="tabs">
      <button className={t === "all" ? "on" : ""} onClick={() => setTerm("all")}>All</button>
      {ts.map(([i, n]) => <button key={i} className={t === i ? "on" : ""} onClick={() => setTerm(i)}>{n}</button>)}
    </div>
    <div className="grid">
      {L.map((c) => (
        <button key={c.offering_id} className="card course"
          onClick={() => (window.location.hash = `#/i/${iid}/course/${c.offering_id}`)}>
          {<Pic id={c.offering_id} />}
          <div className="tx"><b>{c.title}</b><br /><small>{c.module_code} · {c.term_name}</small></div>
        </button>))}
    </div>
  </>);
}

export function ICourse() {
  const { iid, oid } = useParams();
  const off = useData<Offering>(`offerings/${oid}.json`);
  if (!iid || !oid) return <p className="muted">Loading course…</p>;
  return <CourseView iid={iid} off={off} />;
}

function CourseView({ iid, off }: { iid: string; off: Offering | null }) {
  const [openItem, setOpenItem] = useState<string | null>(null);
  const [tab, setTab] = useState<string>("overview");
  const [stuList, setStuList] = useState<string | null>(null);
  if (!off) return <p className="muted">Loading course…</p>;
  const cs = off.class_stats;
  const done = off.items.filter((i) => i.done && i.stats);
  const cw = off.week || 99;
  const up = off.items.filter((i) => !i.done && i.week <= cw + 2);
  const below = off.roster.filter((s) => s.standing != null && cs && s.standing < (cs.mean ?? 0));
  const a25 = off.roster.filter((s) => s.absence != null && s.absence >= (cs.red || 25));
  const atrisk = off.roster.filter((s) => s.standing != null && s.standing < (cs.risk || 60));
  const wk: Record<number, number> = {};
  off.items.forEach((i) => { wk[i.week] = (wk[i.week] || 0) + i.weight; });
  const ws = Object.keys(wk).map(Number).sort((a, b) => a - b);
  let cum = 0;
  const cumVals = ws.map((w) => (cum += wk[w], cum));
  const pv = off.previous.filter((p) => p.avg != null);
  const listKeys: Record<string, string> = {
    stu: "All students",
    avg: "Below the class average" + (cs && cs.mean != null ? ` (${cs.mean}%)` : ""),
    abs: "Absent 25% or more",
    risk: "Below the risk line",
  };
  const listRows = (k: string) => (k === "stu" ? off.roster : k === "avg" ? below : k === "abs" ? a25 : atrisk);
  const openItemData = openItem ? off.items.find((i) => i.id === openItem) : null;
  return (<>
    <div className="card"><h1 style={{ margin: 0 }}>{off.title}</h1>
      <p className="muted" style={{ margin: "4px 0 0" }}>{off.module_code} · {off.term}{off.is_current ? ` · week ${off.week}` : " · past term"}{off.withdrawn ? ` · ${off.withdrawn} withdrew` : ""}</p></div>
    <div className="tabs">
      {[["overview", "Overview"], ["performance", "Performance details"], ["students", "Students"]]
        .map(([k, t]) => <button key={k} className={tab === k ? "on" : ""} onClick={() => setTab(k)}>{t}</button>)}
    </div>
    {tab === "overview" && (<div>
    <Tiles>
      <Tile span="Students in class" b={off.active} small={`${off.withdrawn || 0} withdrew`} onClick={() => setTab("students")} />
      {/* done = past due (the data has no separate "marked" flag per item) */}
      <Tile span="Course weight due" b={`${off.items.filter((i) => i.done).reduce((s, i) => s + i.weight, 0)} / 100%`} small={cs && cs.graded_pct != null ? `${cs.graded_pct}% of the weight has marks` : "so far"} />
      <Tile span="Assessments past due" b={`Quizzes ${off.items.filter((i) => i.type === "quiz" && i.done).length} of ${off.items.filter((i) => i.type === "quiz").length}`} small={`Assignments ${off.items.filter((i) => i.type === "assignment" && i.done).length} of ${off.items.filter((i) => i.type === "assignment").length}`} />
      <Tile span="Upcoming (next 2 weeks)" b={up.length} small="not yet graded" />
      <Tile span="Class average" b={cs && cs.mean != null ? cs.mean + "%" : "—"} small={cs ? `median ${cs.median}% · ${below.length} below average` : ""} onClick={() => setTab("performance")} />
      <Tile span="Absent 25% or more" b={a25.length} small="students — see the Students tab" onClick={() => setTab("students")} />
    </Tiles>
    <div className="card"><h2>Grading structure</h2>
        <div style={{ overflowX: "auto" }}><table>
          <thead><tr><th>Item</th><th>Weight</th><th>Due</th><th>Graded</th><th>Not submitted</th><th>Mean</th><th>Median</th></tr></thead>
          <tbody>{off.items.map((i) => (
            <tr key={i.id} onClick={() => setOpenItem(openItem === i.id ? null : i.id)}>
              <td>{i.type} {i.no ?? ""}</td><td>{i.weight}%</td><td>week {i.week}</td>
              <td>{i.graded}</td><td>{i.missing ?? "—"}</td>
              <td>{i.stats ? `${i.stats.mean}%` : "—"}</td><td>{i.stats ? `${i.stats.median}%` : "—"}</td></tr>))}
          </tbody></table></div>
        <p className="muted">Click an assessment to see how the class did on it.</p>
        {openItemData && openItemData.stats && (
          <div style={{ marginTop: 12 }}><h2>{openItemData.type} {openItemData.no ?? ""}</h2>
            <div className="cv"><HistChart counts={openItemData.hist} mark={openItemData.stats.mean} label="Mean" /></div>
            <p className="cm">n = {openItemData.stats.n}, mean {openItemData.stats.mean}%, median {openItemData.stats.median}%, SD {openItemData.stats.sd}, range {openItemData.stats.min}–{openItemData.stats.max}, middle half {openItemData.stats.q1}–{openItemData.stats.q3}. {openItemData.below50} students scored under 50%{openItemData.missing ? ` and ${openItemData.missing} did not submit` : ""}. {openItemData.stats.median! < 60 ? "The median is low: check whether the assessment was too hard or the topic needs re-teaching." : "The class did well on this item."}</p>
          </div>)}
    </div>
    <p className="muted">Class averages only include recorded scores. Low scores are more likely to be missing, so real averages may be a little lower.</p>
    </div>)}
    {tab === "performance" && (<div className="two">
      <Fig title="Grade distribution of the class" type="bar"
        capn={cs && cs.mean != null ? `Class average ${cs.mean}% (median ${cs.median}%): ${Math.abs((cs.mean ?? 0) - (cs.median ?? 0)) < 2 ? "a fairly symmetric spread" : (cs.mean ?? 0) > (cs.median ?? 0) ? "a longer tail of low scores" : "a longer tail of high scores"}. ${below.length} of ${cs.n} graded students are below the average and ${atrisk.length} are under ${cs.risk}%.` : "No grades yet."}
        data={{ labels: off.class_hist.map((_, i) => `${i * 10}–${i * 10 + 10}`), datasets: [
          { type: "bar", label: "students", data: off.class_hist, backgroundColor: BLUE },
          { type: "line", label: "average", data: off.class_hist.map(() => cs ? cs.mean : null), borderColor: ORG, borderDash: [5, 5], pointRadius: 0 }] }}
        options={{ plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: "Class standing (%)" } }, y: { beginAtZero: true, title: { display: true, text: "Number of students" } } } }} />
      <Fig title="Average score per assessment" type="bar"
        capn={done.length ? (() => { const lo = done.reduce((a, b) => (b.stats && a.stats && b.stats.mean! < a.stats.mean!) ? b : a); return `The lowest average is ${lo.type} ${lo.no ?? ""} at ${lo.stats!.mean}%. ${lo.stats!.mean! < 60 ? "Consider reviewing that topic with the class." : "All assessments are at a healthy level."}`; })() : "No graded assessments yet."}
        data={{ labels: done.map((i) => `${i.type} ${i.no ?? ""}`), datasets: [
          { type: "bar", label: "Mean", data: done.map((i) => i.stats!.mean), backgroundColor: BLUE },
          { type: "line", label: "Median", data: done.map((i) => i.stats!.median), borderColor: ORG, borderDash: [6, 4] }] }}
        options={{ scales: { x: { title: { display: true, text: "Assessment" } }, y: { min: 0, max: 100, title: { display: true, text: "Score (%)" } } } }} />
      <Fig title="Course average: this semester vs past semesters" type="bar"
        capn={pv.length ? `Earlier semesters of this course averaged ${(pv.reduce((s, p) => s + (p.avg ?? 0), 0) / pv.length).toFixed(1)}%. This semester is at ${cs && cs.mean != null ? cs.mean : "—"}%.` : "No earlier semesters of this course are in the data."}
        data={{ labels: pv.map((p) => p.term).concat(["This semester"]), datasets: [
          { data: pv.map((p) => p.avg).concat([cs ? cs.mean : null]), backgroundColor: pv.map(() => BLUE).concat([NAVY]) }] }}
        options={{ plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: "Semester" } }, y: { min: 0, max: 100, title: { display: true, text: "Average standing (%)" } } } }} />
      <Fig title="Workload: weight due per week" type="bar"
        capn="Orange bars are crunch weeks (30% or more due). Avoid adding more work there."
        data={{ labels: ws.map((w) => "Week " + w), datasets: [
          { type: "bar", label: "Weight due (%)", data: ws.map((w) => wk[w]), backgroundColor: ws.map((w) => (wk[w] >= 30 ? ORG : LIGHT)) },
          { type: "line", label: "Cumulative weight (%)", data: cumVals, borderColor: NAVY, yAxisID: "y2" }] }}
        options={{ scales: { x: { title: { display: true, text: "Term week" } }, y: { title: { display: true, text: "Weight due (%)" } }, y2: { position: "right", min: 0, max: 100, grid: { display: false }, title: { display: true, text: "Cumulative (%)" } } } }} />
      <Fig title="Attendance of the class (per session)" type="bar"
        capn={(() => { if (!off.sessions.length) return "No attendance recorded yet."; const T = off.sessions.reduce((a, s) => a + s.total, 0) || 1; const pr = Math.round((off.sessions.reduce((a, s) => a + s.present + s.late, 0) / T) * 100); const ab = Math.round((off.sessions.reduce((a, s) => a + s.absent, 0) / T) * 100); return `Across all ${off.sessions.length} sessions, ${pr}% attended (present or late) and ${ab}% were absent. ${ab >= 20 ? "Absence is high: consider reaching out to the class." : "Attendance looks healthy."}`; })()}
        data={{ labels: off.sessions.map((s) => `W${s.week} ${s.type}`), datasets: [
          { label: "Present", data: off.sessions.map((s) => (s.total ? (s.present / s.total) * 100 : 0)), backgroundColor: NAVY },
          { label: "Late", data: off.sessions.map((s) => (s.total ? (s.late / s.total) * 100 : 0)), backgroundColor: LIGHT },
          { label: "Absent", data: off.sessions.map((s) => (s.total ? (s.absent / s.total) * 100 : 0)), backgroundColor: ORG }] }}
        options={{ scales: { x: { stacked: true, title: { display: true, text: "Session" } }, y: { stacked: true, max: 100, title: { display: true, text: "Students (%)" } } } }} />
    </div>)}
    {tab === "students" && (<div>
      <Tiles>{Object.entries(listKeys).map(([k, label]) => (
        <Tile key={k} span={label} b={k === "stu" ? off.active : listRows(k).length}
          small={`click to ${stuList === k ? "hide" : "show"} the list`} onClick={() => setStuList(stuList === k ? null : k)} />))}
      </Tiles>
      {stuList && (
      <div className="card"><h2>{listKeys[stuList]} ({listRows(stuList).length})</h2>
        <div style={{ overflowX: "auto" }}><table>
          <thead><tr><th>Name</th><th>ID</th><th>Standing</th><th>Letter</th><th>Rank</th><th>Absent</th></tr></thead>
          <tbody>{listRows(stuList).slice(0, 50).map((s: import("./types").RosterRow) => (
            <tr key={s.id}><td><Link to={`/i/${iid}/course/${off.offering_id}/student/${s.id}`}>{s.name}</Link></td>
              <td>{s.id}</td><td>{s.standing == null ? "—" : s.standing + "%"}</td>
              <td>{s.letter ?? "—"}</td><td>{s.rank ?? "—"}</td>
              <td>{s.absence == null ? "—" : s.absence.toFixed(0) + "%"}</td></tr>))}
          </tbody></table>
          {listRows(stuList).length > 50 && <p className="muted">First 50 shown — the CSV export in the full app carries the rest.</p>}
        </div>
        <p className="muted">Standing is the Phase 2 formula: graded weight only, no missing score is ever filled. Letters: A ≥ 85, B ≥ 70, C ≥ 55, D ≥ 40, F &lt; 40.</p></div>)}
    </div>)}
  </>);
}

export function IStudent() {
  const { iid, oid, sid } = useParams();
  const off = useData<Offering>(`offerings/${oid}.json`);
  const stu = useData<import("./types").StudentData>(`students/index/${sid}.json`);
  if (!off || !stu) return <p className="muted">Loading student…</p>;
  const course = stu.courses.find((c) => c.offering_id === oid) || null;
  const att = (stu.course_detail.find((d) => d.offering_id === oid) || { attendance: {} as import("./types").Attendance }).attendance;
  const items = off.items.map((i) => ({ ...i, my: stu.scores[i.id] || null }));
  const gi = items.filter((i) => i.my && i.my.pct != null);
  return (<>
    <p><Link to={`/i/${iid}/course/${oid}`}>← Back to {off.module_code}</Link></p>
    <div className="card"><h1 style={{ margin: "0 0 14px" }}>{stu.profile.first_name} {stu.profile.last_name}</h1>
      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(170px,1fr))" }}>
        {[["Student ID", String(stu.profile.student_id)], ["Program", stu.profile.program], ["Prior GPA", String(stu.profile.prior_gpa ?? "—")]].map(([k, v]) =>
          <div key={k}><div className="muted">{k}</div><b>{v}</b></div>)}
      </div></div>
    <h2 style={{ marginTop: 24 }}>Performance in {off.title}</h2>
    <Tiles>
      <Tile span="Current standing" b={course && course.standing != null ? course.standing + "%" : "—"} small={`class average ${off.class_stats.mean}%`} />
      <Tile span="Absence" b={att.absent_pct == null ? "—" : att.absent_pct + "%"} small={`${att.late || 0} late sessions`} />
    </Tiles>
    <div className="two">
      <Fig title="Scores per assessment vs the class average" type="line"
        capn={gi.length < 2 ? "Once two items are graded, the trend will show here." : gi[gi.length - 1].my!.pct! > gi[0].my!.pct! + 2 ? "Scores are improving." : gi[gi.length - 1].my!.pct! < gi[0].my!.pct! - 2 ? "The latest score is lower than the first. This student may need support." : "Scores are steady."}
        data={{ labels: gi.map((i) => `${i.type} ${i.no ?? ""}`), datasets: [
          { label: "Student", data: gi.map((i) => i.my!.pct!), borderColor: NAVY, backgroundColor: NAVY, tension: 0.2 },
          { label: "Class average", data: gi.map((i) => (i.stats ? i.stats.mean : null)), borderColor: GREY, borderDash: [6, 4] }] }}
        options={{ scales: { x: { title: { display: true, text: "Assessment" } }, y: { min: 0, max: 100, title: { display: true, text: "Score (%)" } } } }} />
    </div>
    <div className="card"><h2>Graded items</h2>
      <table><thead><tr><th>Item</th><th>Weight</th><th>Due</th><th>Score</th><th>Class mean</th></tr></thead><tbody>
        {items.map((i) => <tr key={i.id}><td>{i.type} {i.no ?? ""}</td><td>{i.weight}%</td><td>week {i.week}</td>
          <td>{i.my ? `${i.my.pct}%` : "—"}</td><td>{i.stats ? `${i.stats.mean}%` : "—"}</td></tr>)}
      </tbody></table></div>
  </>);
}

export function INeeds() {
  const { iid } = useParams();
  const me = useData<InstructorData>(`instructors/index/${iid}.json`);
  const cur = (me || { courses: [] }).courses.filter((c) => c.is_current);
  const loaded = useDataMany<Offering>(cur.map((c) => `offerings/${c.offering_id}.json`));
  if (!me || !loaded) return <p className="muted">Loading…</p>;
  const rows: { id: string; name: string; standing: number | null; absence: number | null; course: string; oid: string }[] = [];
  cur.forEach((c, i) => {
    const off = loaded[i];
    if (!off) return;
    off.roster
      .filter((s) => (s.standing != null && s.standing < 60) || (s.absence != null && s.absence >= 25))
      .forEach((s) => rows.push({ ...s, course: `${c.module_code} ${c.title}`, oid: c.offering_id }));
  });
  rows.sort((a, b) => (a.standing ?? 999) - (b.standing ?? 999));
  return (<>
    <h1>Needs attention</h1>
    <p className="muted">Students in your current courses who are below the risk line or absent often. Highest priority first.</p>
    <div className="card"><table>
      <thead><tr><th>Student</th><th>Course</th><th>Standing</th><th>Absent</th></tr></thead>
      <tbody>{rows.map((s) => (
        <tr key={s.id + s.oid}><td><Link to={`/i/${iid}/course/${s.oid}/student/${s.id}`}>{s.name}</Link></td>
          <td>{s.course}</td><td>{s.standing == null ? "—" : s.standing + "%"}</td>
          <td>{s.absence == null ? "—" : s.absence.toFixed(0) + "%"}</td></tr>))}
      </tbody></table></div>
  </>);
}

export function IHistory() {
  const { iid } = useParams();
  const me = useData<InstructorData>(`instructors/index/${iid}.json`);
  const cur = (me || { courses: [] }).courses;
  const loaded = useDataMany<Offering>(cur.map((c) => `offerings/${c.offering_id}.json`));
  if (!me || !loaded) return <p className="muted">Loading history…</p>;
  const byTerm: Record<string, { term: string; avgs: number[]; courses: number }> = {};
  cur.forEach((c, i) => {
    const off = loaded[i];
    if (!off) return;
    byTerm[c.term_id] = byTerm[c.term_id] || { term: c.term_name, avgs: [], courses: 0 };
    if (off.class_stats.mean != null) byTerm[c.term_id].avgs.push(off.class_stats.mean);
    byTerm[c.term_id].courses += 1;
  });
  const terms = Object.entries(byTerm).map(([tid, t]) => ({ tid, term: t.term,
    avg: t.avgs.length ? t.avgs.reduce((a, b) => a + b, 0) / t.avgs.length : null, courses: t.courses }));
  return (<>
    <h1>Teaching history</h1>
    <div className="card"><h2>Semester summary</h2>
      <table><thead><tr><th>Semester</th><th>Courses</th><th>Average standing</th></tr></thead><tbody>
        {terms.map((t) => <tr key={t.tid}><td>{t.term}</td><td>{t.courses}</td><td>{t.avg == null ? "—" : t.avg.toFixed(1) + "%"}</td></tr>)}
      </tbody></table>
      <p className="muted">Pass and withdrawn rates appear once a semester's final results are out.</p></div>
    <div className="two">
      <Fig title="Average standing per semester" type="line"
        capn={terms.length > 1 && terms[0].avg != null && terms[terms.length - 1].avg != null
          ? `Your class average moved from ${terms[0].avg!.toFixed(1)}% in ${terms[0].term} to ${terms[terms.length - 1].avg!.toFixed(1)}% in ${terms[terms.length - 1].term}.`
          : "Needs at least two semesters with graded courses."}
        data={{ labels: terms.map((t) => t.term), datasets: [{ label: "Average standing (%)", data: terms.map((t) => t.avg), borderColor: NAVY, backgroundColor: NAVY }] }}
        options={{ scales: { x: { title: { display: true, text: "Semester" } }, y: { min: 0, max: 100, title: { display: true, text: "Percent (%)" } } } }} />
    </div>
  </>);
}
