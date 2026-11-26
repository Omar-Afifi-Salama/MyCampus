// shoot.mjs — screenshot every dashboard view. Each view is a FULL page load
// (about:blank in between) so the SPA always boots fresh — no hashchange flakiness.
// Run from repo root:  node phase4/shoot.mjs
import puppeteer from "puppeteer-core";
import fs from "fs";

const BASE = "http://localhost:5000";
const OUT = "phase4/screenshots";
fs.mkdirSync(OUT, { recursive: true });

const browser = await puppeteer.launch({
  executablePath: "/usr/bin/google-chrome",
  headless: "new",
  args: ["--no-sandbox", "--disable-dev-shm-usage", "--hide-scrollbars"],
});
const page = await browser.newPage();
await page.setViewport({ width: 1280, height: 900, deviceScaleFactor: 2 });

const shot = async (name, fullPage = false) => {
  await new Promise((r) => setTimeout(r, 1500)); // chart animations settle
  await page.screenshot({ path: `${OUT}/${name}.png`, fullPage });
  console.log("shot", name);
};
const waitFor = async (sel, ms = 10000) => {
  const t0 = Date.now();
  while (Date.now() - t0 < ms) {
    if (await page.evaluate((s) => !!document.querySelector(s), sel)) return;
    await new Promise((r) => setTimeout(r, 150));
  }
  throw new Error("timeout waiting for " + sel);
};
// every view = a fresh document; evaluateOnNewDocument re-applies the session
const nav = async (hash) => {
  await page.goto("about:blank");
  await page.goto(`${BASE}/#${hash}`, { waitUntil: "networkidle0" });
};

// ---- landing (no auth) ----
await page.goto(`${BASE}/#/`, { waitUntil: "networkidle0" });
await shot("01_landing");

// ---- student ----
// S0002: in the 300-student wellbeing cohort AND has live-term courses
const me = await (await fetch(`${BASE}/api/login/S0002`)).json();
await page.evaluateOnNewDocument((v) => {
  sessionStorage.clear();
  sessionStorage.setItem("me", JSON.stringify(v));
}, me);
const courses = await (await fetch(`${BASE}/api/courses/S0002`)).json();
const cur = courses.find((c) => c.current) || courses[0];
console.log("student course:", cur.offering_id, cur.title);

await nav("/home");
await waitFor(".alert, .card");
await shot("02_student_home");
await nav("/courses");
await waitFor(".course");
await shot("03_student_courses");

await nav(`/course/${cur.offering_id}`);
await waitFor(".tgt");
await shot("04_student_course", true);   // fullPage: all four figures visible

// targets roadmap (click the 70% target, scroll to the roadmap)
await page.evaluate(() => document.querySelectorAll(".tgt")[1].click());
await new Promise((r) => setTimeout(r, 300));
await page.evaluate(() => document.querySelector("#road").scrollIntoView({ block: "start" }));
await shot("05_student_targets");
// item detail popup (click the "all" tile, then a graded item row -> histogram)
await page.evaluate(() => document.querySelectorAll(".tile")[0].click());
await waitFor("#detail tbody tr[data-id]");
const graded = await page.evaluate(() => {
  const rows = [...document.querySelectorAll("#detail tbody tr[data-id]")];
  return rows.length ? rows[0].dataset.id : null;
});
if (graded) {
  await page.evaluate((id) => document.querySelector(`#detail tbody tr[data-id="${id}"]`).click(), graded);
  await shot("06_student_item");
}
await nav("/health");
await waitFor("#rng");
await shot("07_student_health");
await page.evaluate(() => document.querySelectorAll("#rng button")[1].click());
await shot("08_student_health_90d");
await nav("/status");
await waitFor(".bar");
await shot("09_student_status");

// ---- instructor ----
const inst = await (await fetch(`${BASE}/api/instructor/login/I01`)).json();
await page.evaluateOnNewDocument((v) => {
  sessionStorage.removeItem("me");
  sessionStorage.setItem("inst", JSON.stringify(v));
}, inst);
await nav("/ihome");
await waitFor(".stat");
await shot("10_instructor_home");
await nav("/icourses");
await waitFor(".course");
await shot("11_instructor_courses");

const icourses = await (await fetch(`${BASE}/api/instructor/I01/courses`)).json();
const icur = icourses.find((c) => c.current) || icourses[0];
console.log("instructor course:", icur.offering_id, icur.title, "| students:", icur.students);
await nav(`/icourse/${icur.offering_id}`);
await waitFor(".tile");
await shot("12_instructor_course", true);   // fullPage: all six figures visible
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
  await shot("13_instructor_item");
}
await nav("/ineeds");
await waitFor("#ros tbody tr");
await shot("14_instructor_needs");
await nav("/ihistory");
await waitFor("table");
await shot("15_instructor_history");

// ---- college (institution-wide, no sign-in) ----
await page.evaluateOnNewDocument(() => sessionStorage.removeItem("inst"));
await nav("/clhome");
await waitFor(".stat");
await shot("16_college_home");
await nav("/clmodules");
await waitFor("#ros tbody tr");
await shot("17_college_modules");
await nav("/clmodule/COM205");
await waitFor(".stat");
await shot("18_college_module");
await nav("/cequity");
await waitFor(".cv");
await shot("19_college_equity");
await nav("/ctrends");
await waitFor(".cv");
await shot("20_college_trends");

await browser.close();
console.log("done:", fs.readdirSync(OUT).length, "screenshots in", OUT);
