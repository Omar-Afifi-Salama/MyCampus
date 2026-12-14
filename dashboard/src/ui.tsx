import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, PointElement,
         LineElement, BarController, LineController, ScatterController, Filler,
         DoughnutController, ArcElement, Tooltip, Legend } from "chart.js";
import { Chart } from "react-chartjs-2";
import type { ChartData, ChartOptions } from "chart.js";

ChartJS.register(CategoryScale, LinearScale, BarElement, PointElement, LineElement,
                 BarController, LineController, ScatterController, Filler,
                 DoughnutController, ArcElement, Tooltip, Legend);
export { Chart } from "react-chartjs-2";

export const NAVY = "#0a1172", BLUE = "#0072B2", ORG = "#D55E00", GREY = "#7F7F7F",
       LIGHT = "#9db8dd", GREEN = "#009E73", PURPLE = "#CC79A7", AMBER = "#E69F00";
ChartJS.defaults.maintainAspectRatio = false;
ChartJS.defaults.font.family = "Lato,'Segoe UI',system-ui,sans-serif";

// the Phase 4 manual's letter scale (A >= 85, B >= 70, C >= 55, D >= 40)
export const LETTERS: [number, string][] = [[85, "A"], [70, "B"], [55, "C"], [40, "D"], [0, "F"]];
export const LETTER_COLORS: Record<string, string> = {
  A: GREEN, B: BLUE, C: LIGHT, D: AMBER, F: ORG };
export const letterOf = (pct: number | null | undefined): string | null => {
  if (pct == null) return null;
  for (const [cut, l] of LETTERS) if (pct >= cut) return l;
  return "F";
};
export const nextLetter = (pct: number | null | undefined): [string, number] | null => {
  if (pct == null) return null;
  // walk the bands top-down (A>=85 ... F>=0) and return the NEXT band above;
  // iterating bottom-up matched "F" for every percentage and told every
  // student — even A students — that their next grade was D.
  for (const [cut, l] of LETTERS) if (pct >= cut) {
    const idx = LETTERS.findIndex(([, lx]) => lx === l);
    return idx > 0 ? [LETTERS[idx - 1][1], LETTERS[idx - 1][0]] : null;
  }
  return null;
};

export const dataUrl = (p: string) => `${import.meta.env.BASE_URL}data/${p}`;
// promise cache: a failed fetch is evicted so a later mount retries, instead of
// sticking the page on "Loading…" forever with a cached rejection.
const cache = new Map<string, Promise<unknown>>();
const get = (p: string): Promise<unknown> => {
  if (!cache.has(p)) cache.set(p, fetch(dataUrl(p)).then((r) => {
    if (!r.ok) throw new Error(`${r.status} ${p}`);
    return r.json();
  }).catch((e) => { cache.delete(p); throw e; }));
  return cache.get(p)!;
};

// deterministic course-card photo: hash the id -> one of the nature images
let NATURE: string[] = [];
const natureSubs = new Set<() => void>();
fetch(dataUrl("assets.json")).then((r) => r.json()).then((a) => {
  NATURE = a.nature || [];
  natureSubs.forEach((l) => l());
}).catch(() => {});
const useNature = () => {
  const [, bump] = useState(0);
  useEffect(() => {
    const l = () => bump((x) => x + 1);
    natureSubs.add(l);
    return () => { natureSubs.delete(l); };
  }, []);
  return NATURE;
};
export const Pic = ({ id }: { id: string }) => {
  const nature = useNature();
  const hue = [...String(id)].reduce((a, c) => a * 31 + c.charCodeAt(0), 7) % 360;
  // plain modulo: multiplying the hue before the modulo collapsed to a single
  // image whenever the folder held a multiple of 7 photos (all cards same pic)
  const f = nature.length ? nature[hue % nature.length] : null;
  const bg = `linear-gradient(135deg,hsl(${hue},35%,38%),hsl(${(hue + 50) % 360},40%,60%))`;
  return (
    <div className="ph" style={{ background: bg }}>
      {f && <img src={`${import.meta.env.BASE_URL}assets/nature/${f}`} alt=""
        onError={(e) => { e.currentTarget.remove(); }} />}
    </div>
  );
};

export function useData<T>(path: string): T | null {
  const [state, setState] = useState<T | null>(null);
  useEffect(() => {
    let live = true;
    setState(null); // don't render the previous path's payload under the new URL
    get(path).then((d) => { if (live) setState(d as T); }).catch(() => {});
    return () => { live = false; };
  }, [path]);
  return state;
}

// one hook, N paths (keeps the rules-of-hooks order stable regardless of N)
export function useDataMany<T>(paths: string[]): (T | null)[] | null {
  const key = paths.join("|");
  const [state, setState] = useState<(T | null)[] | null>(null);
  useEffect(() => {
    let live = true;
    setState(null);
    const list = key ? key.split("|") : [];
    Promise.allSettled(list.map((p) => get(p) as Promise<T>)).then((rs) => {
      if (live) setState(rs.map((r) => (r.status === "fulfilled" ? r.value : null)));
    });
    return () => { live = false; };
  }, [key]);
  return state;
}

export const avg = (a: (number | null)[]): number | null => {
  const x = a.filter((v): v is number => v != null);
  return x.length ? x.reduce((p, c) => p + c, 0) / x.length : null;
};
export const med = (a: (number | null)[]): number | null => {
  const x = a.filter((v): v is number => v != null).sort((p, q) => p - q);
  return x.length ? (x[x.length >> 1] + x[(x.length - 1) >> 1]) / 2 : null;
};

export function Fig({ title, capn, type, data, options }: {
  title: string; capn: string; type: string;
  data: ChartData<"bar" | "line", unknown, unknown>; options?: ChartOptions<"bar" | "line">;
}) {
  return (
    <figure className="card" style={{ margin: 0 }}>
      <h2>{title}</h2>
      <div className="cv">
        <Chart type={type as "bar" | "line"} data={data} options={options} />
      </div>
      <p className="cm">{capn}</p>
    </figure>
  );
}

// a bar histogram with an optional "you/mean" marker line drawn over the bars
const markerPlugin = (mark: number | null, nbins: number, label: string) =>
  mark == null ? [] : [{
    id: "marker",
    afterDatasetsDraw(c: ChartJS) {
      const a = c.chartArea;
      if (!a) return;
      // category axis with one bar per bin: snap the marker to the CENTER of
      // the bin the score falls in, not mark/100 of the width (that landed up
      // to half a bin off, e.g. a mean of 82.4 drew at 82.4% of the area while
      // the "80–90" bar is centered at 85%).
      const bi = Math.min(nbins - 1, Math.max(0, Math.floor(mark / (100 / nbins))));
      const x = a.left + ((bi + 0.5) / nbins) * (a.right - a.left);
      const g = c.ctx;
      g.save(); g.strokeStyle = ORG; g.lineWidth = 3;
      g.beginPath(); g.moveTo(x, a.top); g.lineTo(x, a.bottom); g.stroke();
      g.fillStyle = ORG; g.font = "bold 12px sans-serif"; g.fillText(label, x + 5, a.top + 12);
      g.restore();
    },
  }];

export function HistChart({ counts, mark, label = "You" }: {
  counts: number[]; mark: number | null; label?: string;
}) {
  return (
    <Chart type="bar" plugins={markerPlugin(mark, counts.length, label)}
      data={{ labels: counts.map((_, i) => `${i * 10}–${i * 10 + 10}`),
              datasets: [{ data: counts, backgroundColor: LIGHT }] }}
      options={{ responsive: true, maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: { x: { title: { display: true, text: "Score (%)" } },
                  y: { beginAtZero: true, title: { display: true, text: "Number of students" } } } }} />
  );
}

// doughnut wrapper (rings and letter donuts)
export function Donut({ labels, values, colors, center, thickness = 55 }: {
  labels: string[]; values: number[]; colors: string[];
  center?: string; thickness?: number;
}) {
  const centerPlugin = center ? [{
    id: "centerText",
    afterDraw(c: ChartJS) {
      const { ctx, chartArea } = c;
      if (!chartArea) return;
      const x = (chartArea.left + chartArea.right) / 2;
      const y = (chartArea.top + chartArea.bottom) / 2;
      ctx.save();
      ctx.fillStyle = NAVY; ctx.font = "bold 20px Lato";
      ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(center, x, y);
      ctx.restore();
    },
  }] : [];
  return (
    <Chart type="doughnut" plugins={centerPlugin as never}
      data={{ labels, datasets: [{ data: values, backgroundColor: colors, borderWidth: 2, borderColor: "#fff" }] }}
      options={{ cutout: `${thickness}%`, plugins: { legend: { position: "bottom", labels: { font: { size: 10 } } } } }} />
  );
}

// anonymous rank strip: every student as a dot on a 0–100 axis, matching dots highlighted
export function RankDots({ pcts, mine }: { pcts: number[]; mine: number | null }) {
  // exact match only: the old |p - mine| < 0.05 test painted every tied
  // classmate orange too (24 orange dots under a "yours is the orange one" caption)
  const dots = pcts.map((p) => ({ p, me: mine != null && p === mine }));
  return (
    <svg viewBox="0 0 100 14" style={{ width: "100%", height: 34 }} role="img"
      aria-label="Anonymous rank dots">
      <line x1="0" y1="7" x2="100" y2="7" stroke="#dfe3e8" strokeWidth="0.6" />
      {dots.map((d, i) => (
        <circle key={i} cx={Math.min(99.4, Math.max(0.6, d.p))} cy={7}
          r={d.me ? 1.6 : 1} fill={d.me ? ORG : LIGHT}
          stroke={d.me ? ORG : "none"} strokeWidth={d.me ? 0.4 : 0} />))}
      {mine != null && (
        <text x={Math.min(92, Math.max(0.6, mine))} y={2.6} fontSize="2.6"
          fill={ORG} fontWeight="bold">You</text>)}
    </svg>
  );
}

export function Tiles({ children }: { children: React.ReactNode }) {
  return <div className="tiles">{children}</div>;
}
export const Tile = ({ span, b, small, onClick, on, detail }: {
  span: string; b: React.ReactNode; small?: React.ReactNode; onClick?: () => void; on?: boolean;
  detail?: React.ReactNode;
}) => {
  const inner = (<><span>{span}</span><b>{b}</b>{small != null && <small>{small}</small>}</>);
  if (onClick && detail !== undefined) return (
    <div className={`card stat tgt xp${on ? " on" : ""}`}>
      <button className="xphead" onClick={onClick} aria-expanded={!!on}>{inner}</button>
      {on && <div className="xpbody">{detail}</div>}
    </div>);
  if (onClick) return <button className={`card stat tgt${on ? " on" : ""}`} onClick={onClick} aria-expanded={!!on}>{inner}</button>;
  return <div className="card stat">{inner}</div>;
};

export function Logo() {
  const [bad, setBad] = useState(false);
  return bad
    ? <span className="logo-fallback">EDIN</span>
    : <img src={`${import.meta.env.BASE_URL}edin_logo.png`} alt="EDIN Education & Innovation Campus"
        onError={() => setBad(true)} />;
}

export function Landing() {
  return (
    <div className="landing">
      <div><Logo /><h1 style={{ marginTop: 16 }}>Academic Performance Dashboard</h1>
        <p className="muted">Choose how you want to sign in.</p></div>
      <div className="roles">
        <button className="card role" onClick={() => (window.location.hash = "#/login")}>Student</button>
        <button className="card role" onClick={() => (window.location.hash = "#/i/login")}>Instructor</button>
        <button className="card role" onClick={() => (window.location.hash = "#/college")}>College</button>
      </div>
    </div>
  );
}

export function StudentLogin() {
  const nav = useNavigate();
  const [err, setErr] = useState("");
  const idx = useData<{ id: string; name: string }[]>("students/index.json");
  const go = (id?: string) => {
    const v = id
      ?? ((document.getElementById("sid") as HTMLInputElement | null)?.value ?? "").trim().toUpperCase();
    if (!idx) return; // index still loading: don't show a false "not found"
    if (idx.some((s) => s.id === v)) nav(`/s/${v}`);
    else setErr("We couldn't find that student ID. Check it and try again.");
  };
  const surprise = () => {
    if (!idx || !idx.length) return;
    const pick = idx[Math.floor(Math.random() * idx.length)];
    (document.getElementById("sid") as HTMLInputElement | null)!.value = pick.id;
    go(pick.id);
  };
  return (
    <div className="landing"><div className="card" style={{ textAlign: "left", minWidth: 300 }}>
      <Logo /><h1 style={{ marginTop: 12 }}>Student sign in</h1>
      <label htmlFor="sid">Student ID</label><br />
      <input id="sid" placeholder="e.g. S0001" autoFocus onChange={() => setErr("")} onKeyDown={(e) => e.key === "Enter" && go()} />
      <p className="muted" role="alert">{err || " "}</p>
      <button className="btn" id="go" onClick={() => go()}>Sign in</button>{" "}
      <button className="btn" style={{ background: GREEN }} onClick={surprise}>🎲 Surprise me</button>{" "}
      <button className="btn" style={{ background: "#5f6368" }} onClick={() => nav("/")}>Back</button>
    </div></div>
  );
}

export function InstructorLogin() {
  const nav = useNavigate();
  const [err, setErr] = useState("");
  const idx = useData<{ id: string; name: string }[]>("instructors/index.json");
  const go = (id?: string) => {
    const v = id
      ?? ((document.getElementById("iid") as HTMLInputElement | null)?.value ?? "").trim().toUpperCase();
    if (!idx) return;
    if (idx.some((s) => s.id === v)) nav(`/i/${v}`);
    else setErr("We couldn't find that instructor ID. Check it and try again.");
  };
  const surprise = () => {
    if (!idx || !idx.length) return;
    const pick = idx[Math.floor(Math.random() * idx.length)];
    (document.getElementById("iid") as HTMLInputElement | null)!.value = pick.id;
    go(pick.id);
  };
  return (
    <div className="landing"><div className="card" style={{ textAlign: "left", minWidth: 300 }}>
      <Logo /><h1 style={{ marginTop: 12 }}>Instructor sign in</h1>
      <label htmlFor="iid">Instructor ID</label><br />
      <input id="iid" placeholder="e.g. I01" autoFocus onChange={() => setErr("")} onKeyDown={(e) => e.key === "Enter" && go()} />
      <p className="muted" role="alert">{err || " "}</p>
      <button className="btn" onClick={() => go()}>Sign in</button>{" "}
      <button className="btn" style={{ background: GREEN }} onClick={surprise}>🎲 Surprise me</button>{" "}
      <button className="btn" style={{ background: "#5f6368" }} onClick={() => nav("/")}>Back</button>
    </div></div>
  );
}

export { Link };

export type Tip = { level: "good" | "warn" | "bad" | "info"; title: string; text: string; topic?: string; href?: string };
export const alertTip = (a: { level: string; kind: string; course?: string; text: string }, href?: string): Tip => ({
  level: a.level === "danger" ? "bad" : a.level === "warn" ? "warn" : "info",
  title: a.kind + (a.course ? " · " + a.course : ""), text: a.text, href });
const SEV = { bad: 0, warn: 1, info: 2, good: 3 };
export function Insights({ items }: { items: Tip[] }) {
  const L = [...items].sort((a, b) => SEV[a.level] - SEV[b.level]);
  return (
    <div className="card advice"><h2>Insights &amp; actions</h2>
      {L.map((t, i) => t.href
        ? <button key={i} className={`tip ${t.level}`} onClick={() => (window.location.hash = t.href!)}><b>{t.title}</b><span>{t.text}</span></button>
        : <div key={i} className={`tip ${t.level}`}><b>{t.title}</b><span>{t.text}</span></div>)}
      <p className="muted" style={{ margin: "8px 0 0", fontSize: 13 }}>Most urgent first. Built from fixed rules applied to the numbers on this dashboard, not from a model.</p>
    </div>
  );
}

export function usePanelDismiss() {
  useEffect(() => {
    const close = () => document.getElementById("panel")?.classList.add("hide");
    const onDown = (e: MouseEvent) => {
      const t = e.target as Element;
      if (!t.closest("#panel") && !t.closest(".chip")) close();
    };
    const onKey = (e: KeyboardEvent) => { if (e.key === "Escape") close(); };
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => { document.removeEventListener("mousedown", onDown); document.removeEventListener("keydown", onKey); };
  }, []);
}
