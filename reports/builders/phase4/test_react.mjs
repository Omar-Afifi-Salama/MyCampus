import("puppeteer-core").then(async ({ default: puppeteer }) => {
  const b = await puppeteer.launch({ executablePath: "/usr/bin/google-chrome", headless: "new", args: ["--no-sandbox", "--disable-dev-shm-usage"] });
  const p = await b.newPage();
  await p.setViewport({ width: 1280, height: 900, deviceScaleFactor: 1.5 });
  p.on("pageerror", (e) => console.log("PAGEERR:", String(e).slice(0, 200)));
  await p.goto("http://localhost:4173/#/login", { waitUntil: "networkidle0" });
  await new Promise(r => setTimeout(r, 1200));
  await p.screenshot({ path: "phase4/screenshots/react_landing.png" });
  await p.type("#sid", "S0002");
  await p.click("#go");
  await new Promise(r => setTimeout(r, 2500));
  await p.screenshot({ path: "phase4/screenshots/react_home.png" });
  console.log("URL now:", await p.evaluate(() => location.hash));
  await p.goto("http://localhost:4173/#/college", { waitUntil: "networkidle0" });
  await new Promise(r => setTimeout(r, 2500));
  await p.screenshot({ path: "phase4/screenshots/react_college.png" });
  console.log("college shot taken");
  await b.close();
});
