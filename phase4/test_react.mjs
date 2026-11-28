import("puppeteer-core").then(async ({ default: puppeteer }) => {
  const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox", "--disable-dev-shm-usage"] });
  const p = await b.newPage();
  const errors = [];
  p.on("pageerror", (e) => errors.push(String(e).slice(0, 120)));
  await p.setViewport({ width: 1280, height: 900 });
  // student: login -> home -> course (re-renders) -> health with range toggles (the old crasher)
  await p.goto("http://localhost:4173/#/login", { waitUntil: "networkidle0" });
  await new Promise(r => setTimeout(r, 1000));
  await p.type("#sid", "S0002"); await p.click("#go");
  await new Promise(r => setTimeout(r, 2000));
  await p.goto("http://localhost:4173/#/s/S0002/health", { waitUntil: "networkidle0" });
  await new Promise(r => setTimeout(r, 2000));
  for (const n of [90, 0, 30, 90, 30]) {
    await p.evaluate((n) => [...document.querySelectorAll("#rng button")].find((b) => b.textContent.includes(String(n) === "0" ? "All" : String(n)))?.click(), n);
    await new Promise(r => setTimeout(r, 700));
  }
  await p.screenshot({ path: "phase4/screenshots/react_health_fixed.png" });
  console.log("health toggles done");
  await p.goto("http://localhost:4173/#/i/I01", { waitUntil: "networkidle0" });
  await new Promise(r => setTimeout(r, 2500));
  await p.goto("http://localhost:4173/#/college", { waitUntil: "networkidle0" });
  await new Promise(r => setTimeout(r, 2500));
  console.log("page errors caught:", errors.length ? errors : "NONE");
  await b.close();
});
