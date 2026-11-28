// shoot.mjs — captures every chart of the dashboard as its own image.
// Each view is a full page load; each chart canvas is saved individually
// (white-backed PNG). Run from repo root:  node phase4/shoot.mjs
import puppeteer from "puppeteer-core";
import fs from "fs";

const BASE = "http://localhost:5000";
const OUT = path.join(HERE, "screenshots");
fs.mkdirSync(OUT, { recursive: true });

const browser = await puppeteer.launch({
  executablePath: "/usr/bin/google-chrome",
  headless: "new",
  args: ["--no-sandbox", "--disable-dev-shm-usage", "--hide-scrollbars", "--force-color-profile=srgb"],
});
const page = await browser.newPage();
await page.setViewport({ width: 1280, height: 900, deviceScaleFactor: 2 });

const waitFor = async (sel, ms = 10000) => {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    if (await page.evaluate((s) => !!document.querySelector(s), sel)) return;
    await new Promise((r) => setTimeout(r, 150));
  }
  throw new Error("timeout waiting for " + sel);
};
const nav = async (hash) => {
  await page.goto("about:blank");
  await page.goto(`${BASE}/#${hash}`, { waitUntil: "networkidle0" });
  await new Promise((r) => setTimeout(r, 1500)); // chart animations settle
};
// one white-backed PNG per chart canvas, named <prefix>_<canvasId>
const shootCanvases = async (prefix, ids) => {
  for (const id of ids) {
    await page.waitForSelector(`canvas#${id}`, { visible: true, timeout: 10000 });
    const data = await page.evaluate((cid) => {
      const src = document.querySelector(`canvas#${cid}`);
      const dst = document.createElement("canvas");
      dst.width = src.width; dst.height = src.height;
      const ctx = dst.getContext("2d");
      ctx.fillStyle = "#ffffff"; ctx.fillRect(0, 0, dst.width, dst.height);
      ctx.drawImage(src, 0, 0);
      return dst.toDataURL("image/png");
    }, id);
    fs.writeFileSync(`${OUT}/${prefix}_${id}.png`,
      Buffer.from(data.split(",")[1], "base64"));
    console.log("chart", `${prefix}_${id}`);
  }
};
const click = async (sel) => { await page.evaluate((s) => document.querySelector(s).click(), sel); };

// ---------------- landing ----------------
await page.goto(`${BASE}/#/`, { waitUntil: "networkidle0" });
await new Promise((r) => setTimeout(r, 800));
await page.screenshot({ path: `${OUT}/00_landing.png` });
console.log("chart 00_landing");

// ---------------- student (S0002: wellbeing opt-in with live courses) ----------------
const me = await (await fetch(`${BASE}/api/login/S0002`)).json();
await page.evaluateOnNewDocument((v) => {
  sessionStorage.clear(); sessionStorage.setItem("me", JSON.stringify(v));
}, me);
const courses = await (await fetch(`${BASE}/api/courses/S0002`)).json();
const cur = courses.find((c) => c.current) || courses[0];
console.log("student course:", cur.offering_id, cur.title);

await nav(`/course/${cur.offering_id}`);
await waitFor(".tgt");
await shootCanvases("student_course", ["f1", "f2", "f3", "f4"]);
// targets roadmap: click the 70% target, capture the roadmap element itself
await click(".tgt");
await new Promise((r) => setTimeout(r, 400));
const road = await page.$("#road");
await road.screenshot({ path: `${OUT}/student_course_f5.png` });
console.log("chart student_course_f5");
// item popup: click first tile, then first graded item row -> histogram
await click(".tile");
await waitFor("#detail tbody tr[data-id]");
const graded = await page.evaluate(() => {
  const rows = [...document.querySelectorAll("#detail tbody tr[data-id]")];
  return rows.length ? rows[0].dataset.id : null;
});
if (graded) {
  await page.evaluate((id) => document.querySelector(`#detail tbody tr[data-id="${id}"]`).click(), graded);
  await shootCanvases("student_item", ["fa"]);
}
await nav("/health");
await waitFor("#rng");
await shootCanvases("health", ["f1", "f2", "f3", "f4"]);

// ---------------- instructor (I01) ----------------
const inst = await (await fetch(`${BASE}/api/instructor/login/I01`)).json();
await page.evaluateOnNewDocument((v) => {
  sessionStorage.removeItem("me"); sessionStorage.setItem("inst", JSON.stringify(v));
}, inst);
await nav("/icourses");
await waitFor(".course");
const icourses = await (await fetch(`${BASE}/api/instructor/I01/courses`)).json();
const icur = icourses.find((c) => c.current) || icourses[0];
console.log("instructor course:", icur.offering_id, icur.title, "| students:", icur.students);
await nav(`/icourse/${icur.offering_id}`);
await waitFor(".tile");
await shootCanvases("icourse", ["f1", "f2", "f3", "f4", "f5", "f6"]);
// open one assessment's class distribution
const itemRow = await page.evaluate(() => {
  const b = [...document.querySelectorAll(".tile")].find((x) => x.dataset.k === "a");
  if (b) b.click();
  return new Promise((r) => setTimeout(() => {
    const tr = document.querySelector("#detail tbody tr[data-id]");
    r(tr ? tr.dataset.id : null);
  }, 400));
});
if (itemRow) {
  await page.evaluate((id) => document.querySelector(`#detail tbody tr[data-id="${id}"]`).click(), itemRow);
  await shootCanvases("icourse_item", ["fa"]);
}
await nav("/ihistory");
await waitFor("table");
await shootCanvases("ihistory", ["f1", "f2"]);

// ---------------- college (no sign-in) ----------------
await page.evaluateOnNewDocument(() => sessionStorage.clear());
await nav("/clmodules");
await waitFor("#fC1");
await shootCanvases("clmodules", ["fC1", "fC2"]);
await nav("/clmodule/COM205");
await waitFor("#fC3");
await shootCanvases("clmodule", ["fC3", "fC4"]);
await nav("/cequity");
await waitFor("#fC5");
await shootCanvases("cequity", ["fC5", "fC6"]);
await nav("/ctrends");
await waitFor("#fC7");
await shootCanvases("ctrends", ["fC7", "fC8", "fC9", "fC10"]);

await browser.close();
console.log("done:", fs.readdirSync(OUT).length, "files in", OUT);
