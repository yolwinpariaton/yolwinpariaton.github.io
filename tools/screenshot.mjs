// Render every page in headless Chromium, save screenshots and log console errors.
import { chromium } from "playwright";
import { mkdirSync, writeFileSync } from "fs";

const BASE = "http://localhost:8000";
const pages = ["/", "/projects/", "/projects/wales-20mph.html", "/projects/london-cyclists.html",
  "/projects/latin-america-urbanisation.html", "/portfolio/", "/cv.html"];
mkdirSync("previews", { recursive: true });
const log = [];
const browser = await chromium.launch();
for (const [w, h, tag] of [[1280, 900, "desktop"], [390, 844, "mobile"]]) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, deviceScaleFactor: 1 });
  for (const p of pages) {
    const page = await ctx.newPage();
    page.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") log.push(`${tag} ${p} [${m.type()}] ${m.text()}`); });
    page.on("pageerror", (e) => log.push(`${tag} ${p} [pageerror] ${e.message}`));
    page.on("requestfailed", (r) => log.push(`${tag} ${p} [requestfailed] ${r.url()} ${r.failure()?.errorText}`));
    page.on("response", (r) => { if (r.status() >= 400) log.push(`${tag} ${p} [http ${r.status()}] ${r.url()}`); });
    await page.goto(BASE + p, { waitUntil: "networkidle" });
    await page.waitForTimeout(2500);
    const charts = await page.$$eval(".chart[data-chart]", (els) => els.map((e) => `${e.dataset.chart}:${e.querySelector("svg") ? "ok" : "EMPTY"}`));
    log.push(`${tag} ${p} charts ${charts.join(" ")}`);
    const name = (p === "/" ? "home" : p.replace(/\//g, "_").replace(/^_|_$/g, "").replace(".html", "")) + `-${tag}.png`;
    await page.screenshot({ path: `previews/${name}`, fullPage: true });
    await page.close();
  }
  await ctx.close();
}
await browser.close();
writeFileSync("previews/console.log", log.join("\n") + "\n");
console.log(log.join("\n"));
