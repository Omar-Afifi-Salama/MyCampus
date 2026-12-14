import { useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { usePanelDismiss, useData, Insights, alertTip, Fig, Tiles, Tile, Logo, HistChart, Donut, RankDots, Pic, letterOf, nextLetter, LETTERS, LETTER_COLORS, NAVY, BLUE, ORG, GREY, LIGHT, GREEN, avg, med } from "./ui";
import type { StudentData } from "./types";
import { studentTips } from "./advice";

export function Shell({ page, children }: { page: string; children: React.ReactNode }) {
  usePanelDismiss();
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
  const thisTerm = me.courses.filter((c) => c.current);
  const items = [...me.home.alerts.map((a) => alertTip(a)), ...studentTips(me).filter((t) => t.level !== "good")];
  if (!items.length) items.push({ level: "good", title: "You are on track", text: "No course is under pressure and nothing needs attention. Keep your routine." });
  return (<>
    <h1>Welcome, {me.profile.first_name}</h1>
    <Tiles>
      <Tile span="Credits completed" b={me.home.credits_done} small={`of ${me.status.total} to graduate`} />
      <Tile span="Prior GPA" b={me.profile.prior_gpa ?? "—"} small="before this term" />
      <Tile span="Courses this term" b={thisTerm.length} small={`week ${me.week}`} />
    </Tiles>
    <div className="card"><h2>This term</h2>
      {thisTerm.length ? thisTerm.map((c) => (
        <Link key={c.offering_id} to={`/s/${sid}/course/${c.offering_id}`} className="termrow">
          <span><b>{c.code}</b> {c.title}</span>
          <span className={`badge ${c.standing != null && c.standing < 60 ? "bad" : ""}`}>{c.standing != null ? `${c.standing}% so far` : "No grades yet"}</span>
        </Link>)) : <p className="muted">No active courses.</p>}
    </div>
    <Insights items={items} />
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
          {<Pic id={c.offering_id} />}
          <div className="tx"><b>{c.title}</b><br />
            <small>{c.code} · {c.term_name}</small><br />
            {c.standing != null
              ? <span className={`badge ${c.standing < 60 && c.current ? "bad" : ""}`}>
                  {c.current ? `${c.standing}% so far`
                    : c.final_result ? `${c.standing}% · ${c.final_result}` : `${c.standing}% final`}
                </span>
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
  const [openItem, setOpenItem] = useState<string | null>(null);
  const [tab, setTab] = useState<string>("overview");
  const [ov, setOv] = useState<string | null>(null);
  if (!me || !off) return <p className="muted">Loading course…</p>;
  const course = me.courses.find((c) => c.offering_id === oid);
  const att = (me.course_detail.find((d) => d.offering_id === oid) || { attendance: {} as import("./types").Attendance }).attendance;
  const st = course ? course.standing : null;
  const myLetter = letterOf(st);
  const items = off.items.map((i) => ({ ...i, my: me.scores[i.id] || null }));
  const gi = items.filter((i) => i.my && i.my.pct != null);
  const gradedWeight = gi.reduce((s, i) => s + i.weight, 0);
  const myRank = off.roster.find((r) => r.id === sid)?.rank ?? null;
  // the rank universe = the graded cohort the rank was computed over; the old
  // roster.length included ungraded students and excluded withdrawn ones,
  // producing "Rank #280 out of 276 students"
  const classSize = off.class_stats.n;
  const pctsAll = off.roster.map((r) => r.standing).filter((x): x is number => x != null);
  const best = gi.length ? gi.reduce((a, b) => (b.my!.pct! > a.my!.pct! ? b : a)) : null;
  const weakest = gi.length ? gi.reduce((a, b) => (b.my!.pct! < a.my!.pct! ? b : a)) : null;
  const nxt = nextLetter(st);
  const ab = att.absent_pct;
  const trend = gi.length < 2 ? "Once you have two graded items you will see your trend here."
    : gi[gi.length - 1].my!.pct! > gi[0].my!.pct! + 2 ? "You are improving: your latest score is higher than your first."
    : gi[gi.length - 1].my!.pct! < gi[0].my!.pct! - 2 ? "Your latest score is lower than your first. Look at what changed."
    : "Your scores are steady.";
  const trendUp = gi.length >= 2 && gi[gi.length - 1].my!.pct! > gi[0].my!.pct! + 2;
  const trendDown = gi.length >= 2 && gi[gi.length - 1].my!.pct! < gi[0].my!.pct! - 2;
  const trendLabel = gi.length < 2 ? "—" : trendUp ? "Improving" : trendDown ? "Declining" : "Steady";
  const trendNote = gi.length < 2 ? "needs two graded items" : trendUp ? "latest score beats your first" : trendDown ? "latest score is below your first" : "scores are holding level";
  const rest = 100 - gradedWeight;
  const need = (tgt: number) => rest > 0
    ? Math.ceil(((tgt - (st || 0) * gradedWeight / 100) / rest) * 100) : null;
  const weekly = att.weekly || {};
  const sortedStandings = [...pctsAll].sort((a, b) => a - b);
  const quartileCounts = [0, 0, 0, 0];
  // bucket from the TOP: the donut labels run Top 25% → Bottom 25%, but the
  // buckets were built from an ascending sort, so the green "Top 25%" slice
  // actually held the lowest scorers
  sortedStandings.forEach((_x, i) => {
    quartileCounts[Math.min(3, Math.floor(((sortedStandings.length - 1 - i) * 4) / Math.max(sortedStandings.length, 1)))] += 1;
  });
  const myQ = st != null && sortedStandings.length
    ? Math.min(3, Math.floor((sortedStandings.findIndex((x) => x >= st) === -1 ? sortedStandings.length : sortedStandings.findIndex((x) => x >= st)) * 4 / sortedStandings.length))
    : null;
  const letterCounts = off.class_stats.letters || [];
  const letterLabels = off.class_stats.letter_labels || ["A", "B", "C", "D", "F"];
  const tog = (k: string) => { setOpenItem(null); setOv(ov === k ? null : k); };
  const above = st != null ? pctsAll.filter((x) => x > st).length : 0;
  const below = st != null ? pctsAll.filter((x) => x < st).length : 0;
  const tied = st != null ? Math.max(0, pctsAll.filter((x) => x === st).length - 1) : 0;
  const verdict = (i: (typeof items)[number]) => {
    const m = i.stats ? i.stats.median : null;
    if (!i.my || i.my.pct == null) return "You have no grade for this item yet.";
    if (m == null) return `Your ${i.my.pct}% against class data.`;
    if (m < 60) return `This was hard for everyone: the class median was ${m}%. Your ${i.my.pct}% ${i.my.pct >= m ? "beat" : "was close to"} it.`;
    return i.my.pct < m
      ? `The class did well here (median ${m}%) and you scored ${i.my.pct}%, so this one is on your own prep. Review it.`
      : `You scored ${i.my.pct}%, at or above the class median of ${m}%.`;
  };
  const itemDetail = (it: (typeof items)[number] | null) => it ? (<>
    <p>{itemLabel(it)}: you scored <b>{it.my!.pct}%</b>.</p>
    <div className="cv"><HistChart counts={it.hist} mark={it.my!.pct} /></div>
    <p className="cm">{verdict(it)}</p></>) : <p>No graded items yet.</p>;
  const openItemData = openItem ? items.find((i) => i.id === openItem) : null;
  const itemLabel = (i: { type: string; no: number | null }) => `${i.type === "final_exam" ? "Final exam" : i.type[0].toUpperCase() + i.type.slice(1)} ${i.no ?? ""}`;
  const activeItem = items.find((i) => i.id === tab);
  const isPast = !off.is_current;
  const assessmentTab = activeItem ? (() => {
    const cls = activeItem.stats;
    const my = activeItem.my;
    const impact = my && cls ? (my.score ?? 0) - (cls.avg_pts ?? 0) : null;
    // exclude the student themself — the caption says "every dot is a classmate"
    const classmates = Object.entries(activeItem.scores || {})
      .filter(([id, v]) => id !== sid && v != null).map(([, v]) => v as number);
    return (<>
      <div className="card"><h1 style={{ margin: 0 }}>{itemLabel(activeItem)}</h1>
        <p className="muted" style={{ margin: "4px 0 0" }}>Due week {activeItem.week} · worth {activeItem.weight}% of the course · max {activeItem.max_pts} points</p></div>
      <Tiles>
        <Tile span="Your score" b={my && my.pct != null ? `${my.score} / ${my.max}` : "Not graded"} small={my && my.pct != null ? `${my.pct}%` : "blank scores stay blank — never a zero"} />
        <Tile span="Class average" b={cls && cls.avg_pts != null ? `${cls.avg_pts} pts` : "—"} small={my && cls && cls.avg_pts != null ? `difference: ${((my.score ?? 0) - cls.avg_pts).toFixed(1)} pts` : ""} />
        <Tile span="Highest · lowest" b={cls ? `${cls.max}% · ${cls.min}%` : "—"} small={cls ? `${cls.n} graded` : ""} />
        <Tile span="Impact on your total" b={impact != null ? `${impact > 0 ? "+" : ""}${impact.toFixed(1)} pts` : "—"} small={my ? "your points minus the class average" : ""} />
      </Tiles>
      <div className="two">
        <div className="card"><h2>Score bar</h2>
          <div style={{ display: "flex", alignItems: "center", gap: 8, marginTop: 12 }}>
            <div style={{ flex: 1, height: 18, background: "#e3e6ee", borderRadius: 9, overflow: "hidden" }}>
              {my && my.pct != null && <div style={{ width: `${my.pct}%`, height: "100%", background: BLUE }} />}
            </div>
            <b style={{ minWidth: 48, textAlign: "right" }}>{my?.pct ?? "—"}%</b>
          </div>
          <p className="cm">Your score on this item out of 100%.</p></div>
        <div className="card"><h2>Anonymous rank dots</h2>
          <div style={{ marginTop: 12 }}><RankDots pcts={classmates} mine={my?.pct ?? null} /></div>
          <p className="cm">Every dot is a classmate; orange dots match your score. No names, ever.</p></div>
        <figure className="card" style={{ margin: 0 }}>
          <h2>Class distribution for this item</h2>
          <div className="cv"><HistChart counts={activeItem.hist} mark={my?.pct ?? null} /></div>
          <p className="cm">{cls ? `${cls.n} graded: mean ${cls.mean}%, median ${cls.median}%, middle half ${cls.q1}–${cls.q3}%.` : "No grades recorded."}</p>
        </figure>
      </div>
    </>);
  })() : null;
  return (<>
    <p><Link to={`/s/${sid}/courses`}>← My courses</Link></p>
    <div className="card"><h1 style={{ margin: 0 }}>{off.title}</h1>
      <p className="muted" style={{ margin: "4px 0 0" }}>{off.module_code} · {off.term} · {off.instructor}{off.is_current ? ` · week ${off.week}` : " · past term"}</p></div>
    <div className="tabs" style={{ marginTop: 16 }}>
      <button className={tab === "overview" ? "on" : ""} onClick={() => setTab("overview")}>Overview</button>
      {off.items.map((i) => (
        <button key={i.id} className={tab === i.id ? "on" : ""} onClick={() => setTab(i.id)}>
          {itemLabel(i)}{me.scores[i.id]?.pct != null ? " ✓" : ""}
        </button>))}
      <button className={tab === "materials" ? "on" : ""} onClick={() => setTab("materials")}>Materials</button>
    </div>
    {tab !== "overview" && tab !== "materials" && assessmentTab}
    {tab === "materials" && (
      <div className="card">
        <h2>Course materials</h2>
        <p className="muted">Lecture notes, reading list and the formula sheet — the same pack the instructor distributes.</p>
        <iframe src={`${import.meta.env.BASE_URL}data/materials/${off.module_code}.pdf`}
          title={`${off.module_code} course materials`} style={{ width: "100%", height: 700, border: "1px solid var(--line)", borderRadius: 8 }} />
      </div>)}
    {tab === "overview" && (<div>
    <Tiles>
      <Tile span="Score so far" b={<>{((st || 0) * gradedWeight / 100).toFixed(1)} / {gradedWeight}{myLetter ? <span className="badge" style={{ marginLeft: 8 }}>{myLetter}</span> : ""}</>} small="points out of graded points — click to expand"
        on={ov === "all"} onClick={() => tog("all")}
        detail={<>
          <div style={{ overflowX: "auto" }}><table>
            <thead><tr><th>Item</th><th>Weight</th><th>Due</th><th>Your score</th><th>Class median</th><th>Status</th></tr></thead>
            <tbody>{items.map((i) => (
              <tr key={i.id} onClick={() => setOpenItem(openItem === i.id ? null : i.id)}>
                <td>{itemLabel(i)}</td><td>{i.weight}%</td><td>week {i.week}</td>
                <td>{i.my ? `${i.my.pct}%` : "—"}</td>
                <td>{i.stats ? `${i.stats.median}%` : "—"}</td>
                <td>{i.my ? "graded" : isPast ? "complete — no recorded score (MNAR)" : i.week < (off.week || 99) ? "missing" : "pending"}</td></tr>))}
            </tbody></table></div>
          <p className="muted">Click an item to see how the class did on it.</p>
          {openItemData && (
            <div style={{ marginTop: 12 }}><h2>{itemLabel(openItemData)}</h2>
              <div className="cv"><HistChart counts={openItemData.hist} mark={openItemData.my?.pct ?? null} /></div>
              <p className="cm">{verdict(openItemData)}</p></div>)}
        </>} />
      <Tile span="Rank" b={myRank ? `#${myRank}` : "—"} small={`out of ${classSize} students — no names`} on={ov === "rank"} onClick={() => tog("rank")}
        detail={myRank && st != null ? (<>
          <p><b>#{myRank}</b> of {classSize} · students above you: <b>{above}</b> · below you: <b>{below}</b>{myQ != null ? ` · quartile ${myQ + 1} of 4` : ""}</p>
          <div className="cv"><HistChart counts={off.class_hist} mark={st} /></div>
        </>) : <p>No rank yet. It appears once you have graded work.</p>} />
      <Tile span="Class average" b={`${off.class_stats.mean ?? "—"}%`} small={st != null && off.class_stats.mean != null ? `you are ${(st - off.class_stats.mean).toFixed(1)} pts ${st > off.class_stats.mean ? "above" : "below"} it` : ""} />
      <Tile span="Best item" b={best ? `${best.my!.pct}%` : "—"} small={best ? itemLabel(best) : ""} on={ov === "best"} onClick={() => tog("best")}
        detail={itemDetail(best)} />
      <Tile span="Weakest item" b={weakest ? `${weakest.my!.pct}%` : "—"} small={weakest ? itemLabel(weakest) : ""} on={ov === "weak"} onClick={() => tog("weak")}
        detail={itemDetail(weakest)} />
      <Tile span="Trend" b={trendLabel} small={trendNote} on={ov === "trend"} onClick={() => tog("trend")}
        detail={<><p>{trend}</p>
          {gi.length > 0 && <div style={{ overflowX: "auto" }}><table>
            <thead><tr><th>Item</th><th>You</th><th>Class avg</th><th>Gap</th></tr></thead>
            <tbody>{gi.map((i) => { const m = i.stats?.mean ?? null; return (
              <tr key={i.id}><td>{itemLabel(i)}</td><td>{i.my!.pct}%</td><td>{m != null ? `${m}%` : "—"}</td>
                <td>{m != null ? `${i.my!.pct! - m >= 0 ? "+" : ""}${(i.my!.pct! - m).toFixed(1)}` : "—"}</td></tr>); })}</tbody></table></div>}</>} />
      <Tile span="Next grade" b={nxt ? nxt[0] : "—"} small={nxt && st != null ? `${Math.max(0, nxt[1] - st).toFixed(1)} pts to reach` : "top letter reached"} on={ov === "next"} onClick={() => tog("next")}
        detail={<>
          <p>{LETTERS.map(([cut, l], i) => <span key={l} style={{ marginRight: 14, fontWeight: l === myLetter ? 700 : 400 }}>
            {l} {i === LETTERS.length - 1 ? "below " + LETTERS[i - 1][0] : "≥ " + cut}{l === myLetter ? " ← you" : ""}</span>)}</p>
          <p>{nxt && st != null
            ? `You need ${Math.max(0, nxt[1] - st).toFixed(1)} more pts to reach ${nxt[0]}.${need(nxt[1]) != null && need(nxt[1])! > 0 && need(nxt[1])! <= 100 ? ` That is about ${need(nxt[1])}% on the remaining work.` : need(nxt[1]) != null && need(nxt[1])! > 100 ? " That is out of reach with the work left." : ""}`
            : "You have reached the top letter, or have no standing yet."}</p>
        </>} />
      <Tile span="Credit hours" b={off.credits ?? "—"} small="set by the instructor" />
      <Tile span="You beat" b={st != null ? `${Math.round((pctsAll.filter((x) => x < st).length / Math.max(pctsAll.length, 1)) * 100)}%` : "—"} small="of the class with a lower percent" on={ov === "beat"} onClick={() => tog("beat")}
        detail={st != null ? (<>
          <p>Above you: <b>{above}</b> · tied: <b>{tied}</b> · below you: <b>{below}</b></p>
          <RankDots pcts={pctsAll} mine={st} />
          <p className="cm">Every dot is a classmate; no names, ever.</p></>) : <p>No standing yet.</p>} />
    </Tiles>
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
    <div className="three">
      <div className="card"><h2>Course progress</h2>
        <div className="ringwrap"><Donut labels={["Graded", "Remaining"]} values={[gradedWeight, Math.max(0, 100 - gradedWeight)]}
          colors={[NAVY, "#e3e6ee"]} center={`${Math.round(gradedWeight)}%`} /></div>
        <p className="cm">{Math.round(gradedWeight)}% of the course weight is graded ({((st || 0) * gradedWeight / 100).toFixed(1)} of 100 points banked).</p></div>
      <div className="card"><h2>Students by quartile</h2>
        <div className="ringwrap"><Donut labels={["Top 25%", "Upper-middle", "Lower-middle", "Bottom 25%"]}
          values={quartileCounts} colors={[GREEN, BLUE, LIGHT, ORG]} /></div>
        <p className="cm">{myQ != null ? `You sit in quartile ${myQ + 1} of 4.` : "No standing yet."}</p></div>
      <div className="card"><h2>Students by letter</h2>
        <div className="ringwrap"><Donut labels={letterLabels} values={letterCounts}
          colors={letterLabels.map((l) => LETTER_COLORS[l] || LIGHT)} /></div>
        <p className="cm">{myLetter ? `Your letter is ${myLetter}.` : "No letter yet."}</p></div>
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
              return <tr key={i.id}><td>{itemLabel(i)}{i.week < (off.week || 99) ? <span className="badge bad"> overdue</span> : ""}</td>
                <td>week {i.week}</td><td>{i.weight}%</td><td><b>{n}%</b></td><td>{g.toFixed(1)}</td><td>{cum.toFixed(1)}%</td></tr>; })}
          </tbody></table>
          <p className="muted">This is an equal-effort plan. If you expect to do better on some items, you can score less on others, as long as the weighted average stays at {n}%. Heavier items matter most.</p>
        </div>);
      })()}
    </div>
    <p className="muted">Class averages only include scores that were recorded. Low scores are more likely to be missing, so real averages may be a little lower.</p>
    </div>
    )}
    </>
  );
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
  // "Last 30/90 days" means calendar days: the diary skips term breaks, so the
  // old slice(-days) (last N *entries*) spanned up to ~8 months of wall time
  const lastDate = w.dates.length ? new Date(w.dates[w.dates.length - 1] + "T12:00:00") : null;
  const keep = (d: string) => {
    if (!days || !lastDate) return true;
    return (lastDate.getTime() - new Date(d + "T12:00:00").getTime()) / 86400000 < days;
  };
  const idxs = w.dates.map((_d, i) => i).filter((i) => keep(w.dates[i]));
  const D = idxs.map((i) => w.dates[i]);
  const S = idxs.map((i) => w.sleep[i]);
  const A = idxs.map((i) => w.active[i]);
  const ST = idxs.map((i) => w.stress[i]);
  const M = idxs.map((i) => w.mood[i]);
  const [lo, hi] = w.band;
  // Monday of the date's week (Mon–Sun), as a YYYY-MM-DD group key
  const mondayOf = (d: string) => {
    const dt = new Date(d + "T12:00:00"); // noon keeps DST out of the math
    dt.setDate(dt.getDate() - ((dt.getDay() + 6) % 7));
    return `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, "0")}-${String(dt.getDate()).padStart(2, "0")}`;
  };
  const weekAvg = new Map<string, number | null>();
  {
    const g: Record<string, number[]> = {};
    D.forEach((d, i) => {
      if (S[i] == null) return; // a blank diary night must not count as 0 h
      (g[mondayOf(d)] = g[mondayOf(d)] || []).push(S[i] as number);
    });
    for (const [k, v] of Object.entries(g)) weekAvg.set(k, avg(v));
  }
  const weeklyAvgSleep = D.map((d) => weekAvg.get(mondayOf(d)) ?? null);
  const weekAvgA = new Map<string, number | null>();
  {
    const g: Record<string, number[]> = {};
    D.forEach((d, i) => {
      if (A[i] == null) return;
      (g[mondayOf(d)] = g[mondayOf(d)] || []).push(A[i] as number);
    });
    for (const [k, v] of Object.entries(g)) weekAvgA.set(k, avg(v));
  }
  const weeklyAvgActive = D.map((d) => weekAvgA.get(mondayOf(d)) ?? null);
  const cnt = (x: (number | null)[]) => [1, 2, 3, 4, 5].map((l) => x.filter((v) => Number(v) === l).length);
  const s = avg(S), a = avg(A), ms = med(ST), mm = med(M);
  return (<>
    <h1>Health & wellbeing</h1>
    <div className="card"><h2>Summary and advice</h2>
      <p>{s == null ? "No sleep entries in this period yet."
        : s < lo ? `You average ${s.toFixed(1)} h of sleep, below the ${lo}–${hi} h range. Try to sleep more: keep a fixed bedtime and put screens away 30 minutes earlier.`
        : s > hi ? `You average ${s.toFixed(1)} h, above ${hi} h. Oversleeping can leave you tired too.`
        : `You average ${s.toFixed(1)} h, inside the healthy ${lo}–${hi} h range. Keep your routine.`}</p>
      <p>{a == null ? "No movement entries in this period yet."
        : a < w.active_target ? `You average ${Math.round(a)} active minutes a day, below the ${w.active_target}-minute goal. A short walk between classes would close the gap.`
        : `You average ${Math.round(a)} active minutes a day, meeting the ${w.active_target}-minute goal. Keep it up.`}</p>
      <p>{mm == null || ms == null ? "No mood or stress entries in this period yet."
        : mm <= 2 || ms >= 4 ? `Your recent mood is ${mm}/5 and stress is ${ms}/5 (medians of your last ${D.length} entries). Consider talking to a friend or the campus counselling service.`
        : `Your recent mood is ${mm}/5 and stress is ${ms}/5. Keep what is working: regular sleep, movement and breaks.`}</p>
      <p className="muted">Advice uses your last {D.length} diary entries. This is general guidance, not medical advice.</p></div>
    <div className="tabs" style={{ marginTop: 20 }}>
      {[30, 90, 0].map((n) => <button key={n} className={days === n ? "on" : ""} onClick={() => setDays(n)}>{n === 0 ? "All entries" : `Last ${n} days`}</button>)}
    </div>
    <div className="two">
      <Fig title="Sleep hours per night" type="line"
        capn={`You averaged ${avg(S)?.toFixed(1)} h. ${S.filter((v) => v != null && v < lo).length} of ${D.length} nights were under ${lo} h. Dark line = weekly average (Monday to Sunday).`}
        data={{ labels: D, datasets: [
          { label: "Sleep", data: S, borderColor: LIGHT, pointRadius: 0, borderWidth: 1.5 },
          { label: "Weekly average", data: weeklyAvgSleep, borderColor: NAVY, pointRadius: 0, borderWidth: 3 },
          { label: "Healthy minimum", data: D.map(() => lo), borderColor: ORG, borderDash: [5, 5], pointRadius: 0 },
          { label: "Healthy maximum", data: D.map(() => hi), borderColor: ORG, borderDash: [5, 5], pointRadius: 0 }] }}
        options={{ scales: { x: { ticks: { maxTicksLimit: 8 }, title: { display: true, text: "Date" } }, y: { min: 0, max: 12, title: { display: true, text: "Sleep (hours)" } } } }} />
      <Fig title="Active (movement) minutes per day" type="line"
        capn={`You averaged ${Math.round(avg(A) ?? 0)} min. ${A.filter((v) => v != null && v < w.active_target).length} of ${D.length} days were under the ${w.active_target}-minute goal. Dark line = weekly average.`}
        data={{ labels: D, datasets: [
          { label: "Active minutes", data: A, borderColor: LIGHT, pointRadius: 0, borderWidth: 1.5 },
          { label: "Weekly average", data: weeklyAvgActive, borderColor: NAVY, pointRadius: 0, borderWidth: 3 },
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
  const [open, setOpen] = useState<string | null>(null);
  const [res, setRes] = useState<string>("all");
  if (!me) return <p className="muted">Loading…</p>;
  const s = me.status;
  const tog = (k: string) => setOpen(open === k ? null : k);
  const shown = s.history.filter((h) => res === "all" || h.result === res);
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
      <Tile span="Results so far" b={Object.values(s.results).reduce((a, v) => a + v, 0)} small={Object.entries(s.results).map(([k, v]) => `${v} ${k}`).join(" · ") || "no results yet"}
        on={open === "results"} onClick={() => tog("results")}
        detail={<>
          <div className="tabs">
            <button className={res === "all" ? "on" : ""} onClick={() => setRes("all")}>All</button>
            {Object.keys(s.results).map((k) => <button key={k} className={res === k ? "on" : ""} onClick={() => setRes(k)}>{k}</button>)}
          </div>
          <table><thead><tr><th>Term</th><th>Course</th><th>Result</th></tr></thead><tbody>
            {shown.map((h, i) => <tr key={i} style={{ cursor: "default" }}><td>{h.term}</td><td>{h.code} {h.title}</td><td>{h.result || "In progress"}</td></tr>)}
          </tbody></table></>} />
    </Tiles>
    <div className="card"><h2>Course history</h2>
      <table><thead><tr><th>Term</th><th>Course</th><th>Result</th></tr></thead><tbody>
        {s.history.map((h, i) => <tr key={i}><td>{h.term}</td><td>{h.code} {h.title}</td><td>{h.result || "In progress"}</td></tr>)}
      </tbody></table></div>
  </>);
}
