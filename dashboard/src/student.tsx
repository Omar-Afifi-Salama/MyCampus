import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { useData, Fig, Tiles, Tile, Logo, HistChart, pic, NAVY, BLUE, ORG, GREY, LIGHT, avg, med } from "./ui";
import type { StudentData } from "./types";

export function Shell({ page, children }: { page: string; children: React.ReactNode }) {
  const { sid } = useParams();
  const me = useData<StudentData>(`students/index/${sid}.json`);
  const nav = useNavigate();
  if (!me) return <main className="muted">Loading…</main>;
  const ini = (me.profile.first_name[0] + (me.profile.last_name || " ")[0]).toUpperCase();
  const L: [string, string, string][] = [
    ["home", `/s/${sid}`, "Home"], ["courses", `/s/${sid}/courses`, "Courses"],
    ["health", `/s/${sid}/health`, "Health & wellbeing"], ["status", `/s/${sid}/status`, "Status"]];
  return (<>
    <header><Link to={`/s/${sid}`}><Logo /></Link>
      <button className="chip" onClick={() => document.getElementById("panel")?.classList.toggle("hide")}>
        <span className="av">{ini}</span><b>{me.profile.first_name} {me.profile.last_name}</b></button></header>
    <nav>{L.map(([k, to, t]) => <Link key={k} to={to} className={page === k ? "on" : ""}>{t}</Link>)}</nav>
    <div id="panel" className="card hide"><h2>Your profile</h2><dl>
      {[["Full name", `${me.profile.first_name} ${me.profile.last_name}`], ["Student ID", me.profile.student_id],
        ["Program", me.profile.program], ["Cohort year", String(me.profile.cohort_year ?? "—")],
        ["Prior GPA", String(me.profile.prior_gpa ?? "—")]]
        .map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
      <button className="btn" onClick={() => nav("/")}>Sign out</button></div>
    <main>{children}</main>
  </>);
}

export function Home() {
  const { sid } = useParams();
  const me = useData<StudentData>(`students/index/${sid}.json`);
  if (!me) return <p className="muted">Loading…</p>;
  return (<>
    <h1>Welcome, {me.profile.first_name}</h1>
    <div className="grid" style={{ gridTemplateColumns: "2fr 1fr", alignItems: "start" }}>
      <section><h2>Alerts · week {me.week}</h2>
        {me.home.alerts.length
          ? me.home.alerts.map((a, i) => (
              <div key={i} className={`alert ${a.level}`}><b>{a.kind}{a.course ? " · " + a.course : ""}</b>{a.text}</div>))
          : <div className="card">Nothing needs your attention right now.</div>}
      </section>
      <aside className="card"><h2>Quick stats</h2>
        <p><b>{me.home.credits_done}</b> credits completed</p>
        <p><b>{me.profile.prior_gpa ?? "—"}</b> prior GPA</p>
        <h2>This term</h2>
        {me.home.in_progress.length ? me.home.in_progress.map((c, i) => <p key={i}>{c}</p>) : <p className="muted">No active courses.</p>}
      </aside>
    </div>
  </>);
}

export function Courses() {
  const { sid } = useParams();
  const me = useData<StudentData>(`students/index/${sid}.json`);
  const [term, setTerm] = useState<string | null>(null);
  if (!me) return <p className="muted">Loading…</p>;
  const cs = me.courses;
  const terms = [...new Map(cs.map((c) => [c.term_id, c.term_name])).entries()];
  const t = term || (cs.find((c) => c.current) || {}).term_id || "all";
  const L = cs.filter((c) => t === "all" || c.term_id === t);
  return (<>
    <h1>My courses</h1>
    <div className="tabs">
      <button className={t === "all" ? "on" : ""} onClick={() => setTerm("all")}>All</button>
      {terms.map(([i, n]) => <button key={i} className={t === i ? "on" : ""} onClick={() => setTerm(i)}>{n}</button>)}
    </div>
    <div className="grid">
      {L.map((c) => (
        <button key={c.offering_id} className="card course"
          onClick={() => (window.location.hash = `#/s/${sid}/course/${c.offering_id}`)}>
          {pic(c.offering_id)}
          <div className="tx"><b>{c.title}</b><br />
            <small>{c.code} · {c.term_name}</small><br />
            {c.standing != null
              ? <span className={`badge ${c.standing < 60 && c.current ? "bad" : ""}`}>{c.standing}% so far</span>
              : <span className="badge">{c.final_result || "No grades yet"}</span>}
          </div>
        </button>))}
    </div>
  </>);
}

export function CoursePage() {
  const { sid, oid } = useParams();
  const me = useData<StudentData>(`students/index/${sid}.json`);
  const off = useData<import("./types").Offering>(`offerings/${oid}.json`);
  const [target, setTarget] = useState<number | null>(null);
  const [openTile, setOpenTile] = useState<string | null>(null);
  const [openItem, setOpenItem] = useState<string | null>(null);
  if (!me || !off) return <p className="muted">Loading course…</p>;
  const course = me.courses.find((c) => c.offering_id === oid);
  const att = (me.course_detail.find((d) => d.offering_id === oid) || { attendance: {} as import("./types").Attendance }).attendance;
  const st = course ? course.standing : null;
  const items = off.items.map((i) => ({ ...i, my: me.scores[i.id] || null }));
  const gi = items.filter((i) => i.my && i.my.pct != null);
  const gradedWeight = gi.reduce((s, i) => s + i.weight, 0);
  const ab = att.absent_pct;
  const trend = gi.length < 2 ? "Once you have two graded items you will see your trend here."
    : gi[gi.length - 1].my!.pct! > gi[0].my!.pct! + 2 ? "You are improving: your latest score is higher than your first."
    : gi[gi.length - 1].my!.pct! < gi[0].my!.pct! - 2 ? "Your latest score is lower than your first. Look at what changed."
    : "Your scores are steady.";
  const rest = 100 - gradedWeight;
  const need = (tgt: number) => rest > 0
    ? Math.ceil(((tgt - (st || 0) * gradedWeight / 100) / rest) * 100) : null;
  const weekly = att.weekly || {};
  // the tile detail panels (ported from the Flask prototype)
  const tileLists: Record<string, string> = {
    all: "Full grading structure", graded: "Your graded items",
    quiz: "Quizzes", assignment: "Assignments",
  };
  const tileItems = openTile === "graded" ? gi
    : openTile && openTile !== "all" ? items.filter((i) => i.type === openTile) : items;
  const verdict = (i: (typeof items)[number]) => {
    const m = i.stats ? i.stats.median : null;
    if (!i.my || i.my.pct == null) return "You have no grade for this item yet.";
    if (m == null) return `Your ${i.my.pct}% against class data.`;
    if (m < 60) return `This was hard for everyone: the class median was ${m}%. Your ${i.my.pct}% ${i.my.pct >= m ? "beat" : "was close to"} it.`;
    return i.my.pct < m
      ? `The class did well here (median ${m}%) and you scored ${i.my.pct}%, so this one is on your own prep. Review it.`
      : `You scored ${i.my.pct}%, at or above the class median of ${m}%.`;
  };
  const openItemData = openItem ? items.find((i) => i.id === openItem) : null;
  return (<>
    <p><Link to={`/s/${sid}/courses`}>← My courses</Link></p>
    <div className="card"><h1 style={{ margin: 0 }}>{off.title}</h1>
      <p className="muted" style={{ margin: "4px 0 0" }}>{off.module_code} · {off.term} · {off.instructor}{off.is_current ? ` · week ${off.week}` : " · past term"}</p></div>
    <Tiles>
      <Tile span="Grade so far" b={`${((st || 0) * gradedWeight / 100).toFixed(1)} / ${gradedWeight}%`} small="of 100% total weight — click for the full structure" onClick={() => { setOpenTile(openTile === "all" ? null : "all"); setOpenItem(null); }} />
      <Tile span="Performance on graded work" b={`${st ?? "—"}%`} small={`of the ${gradedWeight}% graded — click to list`} onClick={() => { setOpenTile(openTile === "graded" ? null : "graded"); setOpenItem(null); }} />
      <Tile span="Quizzes done" b={`${items.filter((i) => i.type === "quiz" && i.my).length} of ${items.filter((i) => i.type === "quiz").length}`} small="click to list" onClick={() => { setOpenTile(openTile === "quiz" ? null : "quiz"); setOpenItem(null); }} />
      <Tile span="Assignments done" b={`${items.filter((i) => i.type === "assignment" && i.my).length} of ${items.filter((i) => i.type === "assignment").length}`} small="click to list" onClick={() => { setOpenTile(openTile === "assignment" ? null : "assignment"); setOpenItem(null); }} />
    </Tiles>
    {openTile && (
      <div className="card"><h2>{tileLists[openTile]}</h2>
        <div style={{ overflowX: "auto" }}><table>
          <thead><tr><th>Item</th><th>Weight</th><th>Due</th><th>Your score</th><th>Class median</th><th>Status</th></tr></thead>
          <tbody>{tileItems.map((i) => (
            <tr key={i.id} onClick={() => setOpenItem(openItem === i.id ? null : i.id)}>
              <td>{i.type} {i.no ?? ""}</td><td>{i.weight}%</td><td>week {i.week}</td>
              <td>{i.my ? `${i.my.pct}%` : "—"}</td>
              <td>{i.stats ? `${i.stats.median}%` : "—"}</td>
              <td>{i.my ? "graded" : i.week < (off.week || 99) ? "missing" : "pending"}</td></tr>))}
          </tbody></table></div>
        <p className="muted">Click an item to see how the class did on it.</p>
        {openItemData && (
          <div style={{ marginTop: 12 }}><h2>{openItemData.type} {openItemData.no ?? ""}</h2>
            <div className="cv"><HistChart counts={openItemData.hist} mark={openItemData.my?.pct ?? null} /></div>
            <p className="cm">{verdict(openItemData)}</p></div>)}
      </div>)}
    {ab != null && ab >= 20 && (
      <div className={`banner ${ab >= 25 ? "danger" : "warn"}`}>
        {ab >= 25 ? "Attendance warning: " : "Attendance notice: "}{ab}% absent.{" "}
        {ab >= 25 ? "You may not be allowed to sit the final exam." : "At 25% you can lose final-exam eligibility."}
      </div>)}
    <div className="two">
      <Fig title="Your score on each assessment vs the class average" type="line" capn={trend}
        data={{ labels: gi.map((i) => `${i.type} ${i.no ?? ""}`), datasets: [
          { label: "You", data: gi.map((i) => i.my!.pct!), borderColor: NAVY, backgroundColor: NAVY, tension: 0.2 },
          { label: "Class average", data: gi.map((i) => (i.stats ? i.stats.mean : null)), borderColor: GREY, borderDash: [6, 4], backgroundColor: GREY }] }}
        options={{ scales: { x: { title: { display: true, text: "Assessment" } }, y: { min: 0, max: 100, title: { display: true, text: "Score (%)" } } } }} />
      <figure className="card" style={{ margin: 0 }}>
        <h2>Where you stand in the class</h2>
        <div className="cv"><HistChart counts={off.class_hist} mark={st} /></div>
        <p className="cm">{st == null ? "No graded work yet."
          : `Your standing is ${st}% against a class average of ${off.class_stats.mean}%. You are ${st >= (off.class_stats.mean ?? 0) ? "above" : "below"} average.`}</p>
      </figure>
      <Fig title="Weekly absence rate" type="bar"
        capn={ab == null ? "No attendance recorded yet." : `You have missed ${ab}% of sessions (${att.late} late). Keep it under 20%.`}
        data={{ labels: Object.keys(weekly).map((w) => "Week " + w), datasets: [
          { data: Object.values(weekly), backgroundColor: Object.values(weekly).map((v) => (v >= 100 ? ORG : LIGHT)) }] }}
        options={{ plugins: { legend: { display: false } },
          scales: { x: { title: { display: true, text: "Week" } }, y: { min: 0, suggestedMax: 50, title: { display: true, text: "Sessions missed (%)" } } } }} />
      <Fig title="Where your course weight stands" type="bar"
        capn={`You earned ${((st || 0) * gradedWeight / 100).toFixed(1)}, lost ${(gradedWeight - (st || 0) * gradedWeight / 100).toFixed(1)}, and ${rest.toFixed(1)} is still to come.`}
        data={{ labels: ["Course weight"], datasets: [
          { label: "Earned", data: [(st || 0) * gradedWeight / 100], backgroundColor: NAVY },
          { label: "Lost", data: [gradedWeight - (st || 0) * gradedWeight / 100], backgroundColor: ORG },
          { label: "Still to come", data: [rest], backgroundColor: "#d5dae6" }] }}
        options={{ indexAxis: "y", scales: { x: { stacked: true, max: 100, title: { display: true, text: "Weight (%)" } }, y: { stacked: true } } }} />
    </div>
    <div className="card" style={{ marginTop: 20 }}>
      <h2>What do I need on the rest?</h2>
      <p className="muted">Click a target to see a roadmap: the score you need on each remaining assessment.</p>
      <div className="grid" style={{ gridTemplateColumns: "repeat(auto-fit,minmax(150px,1fr))" }}>
        {[60, 70, 80, 90].map((t) => {
          const n = need(t);
          return <button key={t} className="card tgt" style={{ boxShadow: "none", border: "2px solid var(--line)", textAlign: "left" }}
            onClick={() => setTarget(t)}>
            <b>{t}% final</b><br />{n == null ? "No work left" : n <= 0 ? "Already secured" : n > 100 ? "Out of reach" : `${n}% needed on average`}
          </button>;
        })}
      </div>
      {target != null && (() => {
        const n = need(target);
        if (n == null || n <= 0 || n > 100) return null;
        const restItems = items.filter((i) => !i.my);
        let cum = (st || 0) * gradedWeight / 100;
        return (<div id="road"><h2 style={{ marginTop: 16 }}>Roadmap to {target}%</h2>
          <p>You need an average of <b>{n}%</b> on the remaining {rest}% of the course. If you score about that on every item:</p>
          <table><thead><tr><th>Assessment</th><th>Due</th><th>Weight</th><th>Score needed</th><th>Points earned</th><th>Course total after it</th></tr></thead><tbody>
            {restItems.map((i) => { const g = (i.weight * n) / 100; cum += g;
              return <tr key={i.id}><td>{i.type} {i.no ?? ""}{i.week < (off.week || 99) ? <span className="badge bad"> overdue</span> : ""}</td>
                <td>week {i.week}</td><td>{i.weight}%</td><td><b>{n}%</b></td><td>{g.toFixed(1)}</td><td>{cum.toFixed(1)}%</td></tr>; })}
          </tbody></table>
          <p className="muted">This is an equal-effort plan. If you expect to do better on some items, you can score less on others, as long as the weighted average stays at {n}%. Heavier items matter most.</p>
        </div>);
      })()}
    </div>
    <p className="muted">Class averages only include scores that were recorded. Low scores are more likely to be missing, so real averages may be a little lower.</p>
  </>);
}

export function Health() {
  const { sid } = useParams();
  const me = useData<StudentData>(`students/index/${sid}.json`);
  const [days, setDays] = useState<number>(30);
  if (!me) return <p className="muted">Loading…</p>;
  const w = me.wellbeing;
  if (!w) {
    return (<><h1>Health & wellbeing</h1>
      <div className="card"><p>You have no diary entries. The wellbeing diary is opt-in, so only students who joined it see this page.</p></div></>);
  }
  const f = <T,>(x: T[]) => (days ? x.slice(-days) : x);
  const D = f(w.dates), S = f(w.sleep), A = f(w.active), ST = f(w.stress), M = f(w.mood);
  const [lo, hi] = w.band;
  const weeklyAvg = (vals: (number | null)[]) => {
    const g: Record<string, number[]> = {};
    D.forEach((d, i) => { const k = d.slice(0, 10); (g[k] = g[k] || []).push(Number(vals[i])); });
    return Object.keys(g).map((k) => avg(g[k]));
  };
  const cnt = (x: (number | null)[]) => [1, 2, 3, 4, 5].map((l) => x.filter((v) => Number(v) === l).length);
  const s = avg(S), a = avg(A), ms = med(ST), mm = med(M);
  return (<>
    <h1>Health & wellbeing</h1>
    <div className="card"><h2>Summary and advice</h2>
      <p>{s != null && s < lo ? `You average ${s.toFixed(1)} h of sleep, below the ${lo}–${hi} h range. Try to sleep more: keep a fixed bedtime and put screens away 30 minutes earlier.` : s != null && s > hi ? `You average ${s.toFixed(1)} h, above ${hi} h. Oversleeping can leave you tired too.` : `You average ${s?.toFixed(1)} h, inside the healthy ${lo}–${hi} h range. Keep your routine.`}</p>
      <p>{a != null && a < w.active_target ? `You average ${Math.round(a)} active minutes a day, below the ${w.active_target}-minute goal. A short walk between classes would close the gap.` : `You average ${Math.round(a ?? 0)} active minutes a day, meeting the ${w.active_target}-minute goal. Keep it up.`}</p>
      <p>{(mm ?? 0) <= 2 || (ms ?? 0) >= 4 ? `Your recent mood is ${mm}/5 and stress is ${ms}/5 (medians of your last ${D.length} entries). Consider talking to a friend or the campus counselling service.` : `Your recent mood is ${mm}/5 and stress is ${ms}/5. Keep what is working: regular sleep, movement and breaks.`}</p>
      <p className="muted">Advice uses your last {D.length} diary entries. This is general guidance, not medical advice.</p></div>
    <div className="tabs" style={{ marginTop: 20 }}>
      {[30, 90, 0].map((n) => <button key={n} className={days === n ? "on" : ""} onClick={() => setDays(n)}>{n === 0 ? "All entries" : `Last ${n} days`}</button>)}
    </div>
    <div className="two">
      <Fig title="Sleep hours per night" type="line"
        capn={`You averaged ${avg(S)?.toFixed(1)} h. ${S.filter((v) => v != null && v < lo).length} of ${D.length} nights were under ${lo} h. Dark line = weekly average (Monday to Sunday).`}
        data={{ labels: D, datasets: [
          { label: "Sleep", data: S, borderColor: LIGHT, pointRadius: 0, borderWidth: 1.5 },
          { label: "Weekly average", data: weeklyAvg(S), borderColor: NAVY, pointRadius: 0, borderWidth: 3, stepped: "after" },
          { label: "Healthy minimum", data: D.map(() => lo), borderColor: ORG, borderDash: [5, 5], pointRadius: 0 },
          { label: "Healthy maximum", data: D.map(() => hi), borderColor: ORG, borderDash: [5, 5], pointRadius: 0 }] }}
        options={{ scales: { x: { ticks: { maxTicksLimit: 8 }, title: { display: true, text: "Date" } }, y: { min: 0, max: 12, title: { display: true, text: "Sleep (hours)" } } } }} />
      <Fig title="Active (movement) minutes per day" type="line"
        capn={`You averaged ${Math.round(avg(A) ?? 0)} min. ${A.filter((v) => v != null && v < w.active_target).length} of ${D.length} days were under the ${w.active_target}-minute goal. Dark line = weekly average.`}
        data={{ labels: D, datasets: [
          { label: "Active minutes", data: A, borderColor: LIGHT, pointRadius: 0, borderWidth: 1.5 },
          { label: "Weekly average", data: weeklyAvg(A), borderColor: NAVY, pointRadius: 0, borderWidth: 3, stepped: "after" },
          { label: "Goal", data: D.map(() => w.active_target), borderColor: ORG, borderDash: [5, 5], pointRadius: 0 }] }}
        options={{ scales: { x: { ticks: { maxTicksLimit: 8 }, title: { display: true, text: "Date" } }, y: { min: 0, title: { display: true, text: "Active minutes" } } } }} />
      <Fig title="Days at each stress level" type="bar"
        capn={`Median stress was ${med(ST)} of 5. ${ST.filter((v) => Number(v) >= 4).length} of ${D.length} days were a 4 or 5.`}
        data={{ labels: ["1", "2", "3", "4", "5"], datasets: [{ data: cnt(ST), backgroundColor: ORG }] }}
        options={{ plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: "Level (1 = low, 5 = high)" } }, y: { beginAtZero: true, title: { display: true, text: "Number of days" } } } }} />
      <Fig title="Days at each mood level" type="bar"
        capn={`Median mood was ${med(M)} of 5. ${M.filter((v) => Number(v) <= 2).length} of ${D.length} days were a 1 or 2.`}
        data={{ labels: ["1", "2", "3", "4", "5"], datasets: [{ data: cnt(M), backgroundColor: BLUE }] }}
        options={{ plugins: { legend: { display: false } }, scales: { x: { title: { display: true, text: "Level (1 = low, 5 = high)" } }, y: { beginAtZero: true, title: { display: true, text: "Number of days" } } } }} />
    </div>
  </>);
}

export function Status() {
  const { sid } = useParams();
  const me = useData<StudentData>(`students/index/${sid}.json`);
  if (!me) return <p className="muted">Loading…</p>;
  const s = me.status;
  return (<>
    <h1>Status</h1>
    <div className="card">
      <h2>Progress toward {s.total} credits ({Math.round((s.credits_done / s.total) * 100)}% completed)</h2>
      <div className="bar" role="img" aria-label="Credit progress">
        <i style={{ width: `${Math.min((s.credits_done / s.total) * 100, 100)}%`, background: NAVY }} />
        <i style={{ width: `${Math.min((s.credits_progress / s.total) * 100, 100)}%`, background: LIGHT }} />
      </div>
      <p><b>{s.credits_done}</b> completed · <b>{s.credits_progress}</b> in progress · <b>{s.credits_left}</b> remaining</p>
      <p className="muted">Completed = modules you passed. In progress = modules you are taking this term. Remaining = credits still needed to graduate.</p>
    </div>
    <Tiles>
      <Tile span="Current term" b={s.term || "None"} small={`week ${s.week}`} />
      <Tile span="Program" b={s.program || "—"} small={`joined ${s.cohort}`} />
      <Tile span="Expected graduation" b={s.graduation || "—"} small={s.grad_note} />
      <div className="card stat"><span>Results so far</span>
        {Object.entries(s.results).map(([k, v]) => <p key={k} style={{ margin: "2px 0" }}><b>{v}</b> {k}</p>)}
      </div>
    </Tiles>
    <div className="card"><h2>Course history</h2>
      <table><thead><tr><th>Term</th><th>Course</th><th>Result</th></tr></thead><tbody>
        {s.history.map((h, i) => <tr key={i}><td>{h.term}</td><td>{h.code} {h.title}</td><td>{h.result || "In progress"}</td></tr>)}
      </tbody></table></div>
  </>);
}
