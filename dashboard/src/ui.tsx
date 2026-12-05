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
  const sorted = [...LETTERS].reverse(); // F, D, C, B, A
  for (const [cut, l] of sorted) if (pct >= cut) {
    const idx = LETTERS.findIndex(([, lx]) => lx === l);
    return idx > 0 ? [LETTERS[idx - 1][1], LETTERS[idx - 1][0]] : null;
  }
  return [LETTERS[LETTERS.length - 2][1], LETTERS[1][0]];
};

export const dataUrl = (p: string) => `${import.meta.env.BASE_URL}data/${p}`;
const cache = new Map<string, Promise<unknown>>();

// deterministic course-card photo: hash the id -> one of the nature images
let NATURE: string[] = [];
fetch(dataUrl("assets.json")).then((r) => r.json()).then((a) => { NATURE = a.nature || []; }).catch(() => {});
export const pic = (id: string) => {
  const hue = [...String(id)].reduce((a, c) => a * 31 + c.charCodeAt(0), 7) % 360;
  const f = NATURE.length ? NATURE[(hue * 7) % NATURE.length] : null;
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
    if (!cache.has(path)) cache.set(path, fetch(dataUrl(path)).then((r) => r.json()));
    cache.get(path)!.then((d) => { if (live) setState(d as T); });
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
    const list = key ? key.split("|") : [];
    Promise.all(list.map((p) => {
      if (!cache.has(p)) cache.set(p, fetch(dataUrl(p)).then((r) => r.json()));
      return cache.get(p) as Promise<T>;
    })).then((all) => { if (live) setState(all); });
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
const markerPlugin = (mark: number | null, label: string) =>
  mark == null ? [] : [{
    id: "marker",
    afterDatasetsDraw(c: ChartJS) {
      const a = c.chartArea;
      const x = a.left + (mark / 100) * (a.right - a.left);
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
    <Chart type="bar" plugins={markerPlugin(mark, label)}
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

// anonymous rank strip: every student as a dot on a 0–100 axis, one highlighted
export function RankDots({ pcts, mine }: { pcts: number[]; mine: number | null }) {
  const dots = pcts.map((p) => ({ p, me: mine != null && Math.abs(p - mine) < 0.05 }));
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
export const Tile = ({ span, b, small, onClick }: {
  span: string; b: React.ReactNode; small?: React.ReactNode; onClick?: () => void;
}) => {
  const inner = (<><span>{span}</span><b>{b}</b>{small != null && <small>{small}</small>}</>);
  if (onClick) return <button className="card stat tgt" onClick={onClick}>{inner}</button>;
  return <div className="card stat">{inner}</div>;
};

export function Logo() {
  return <img src={`${import.meta.env.BASE_URL}edin_logo.png`} alt="EDIN Education & Innovation Campus"
    onError={(e) => { e.currentTarget.outerHTML = '<span class="logo-fallback">EDIN</span>'; }} />;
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
    const found = idx && idx.find((s) => s.id === v);
    if (found) nav(`/s/${v}`);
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
      <input id="sid" placeholder="e.g. S0001" autoFocus onKeyDown={(e) => e.key === "Enter" && go()} />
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
      ?? ((document.getElementById("iid") as HTMLInputElement | null)?.value ?? "").trim();
    const found = idx && idx.find((s) => s.id === v);
    if (found) nav(`/i/${v}`);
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
      <input id="iid" placeholder="e.g. I01" autoFocus onKeyDown={(e) => e.key === "Enter" && go()} />
      <p className="muted" role="alert">{err || " "}</p>
      <button className="btn" onClick={() => go()}>Sign in</button>{" "}
      <button className="btn" style={{ background: GREEN }} onClick={surprise}>🎲 Surprise me</button>{" "}
      <button className="btn" style={{ background: "#5f6368" }} onClick={() => nav("/")}>Back</button>
    </div></div>
  );
}

export { Link };
