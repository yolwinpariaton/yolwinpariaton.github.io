// Render the Peru page in headless Chromium, save screenshots and log console errors.
import { chromium } from "playwright";
import { mkdirSync, writeFileSync } from "fs";

const page_path = "/projects/peru-violence.html";
mkdirSync("previews", { recursive: true });
const log = [];
const browser = await chromium.launch();
for (const [w, h, tag] of [[1280, 900, "desktop"], [390, 844, "mobile"]]) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h } });
  const page = await ctx.newPage();
  page.on("console", (m) => { if (m.type() === "error" || m.type() === "warning") log.push(`${tag} [${m.type()}] ${m.text()}`); });
  page.on("pageerror", (e) => log.push(`${tag} [pageerror] ${e.message}`));
  page.on("response", (r) => { if (r.status() >= 400) log.push(`${tag} [http ${r.status()}] ${r.url()}`); });
  await page.goto("http://localhost:8000" + page_path, { waitUntil: "networkidle" });
  await page.waitForTimeout(4000);
  const charts = await page.$$eval(".chart[data-chart]", (els) => els.map((e) => `${e.dataset.chart}:${e.querySelector("svg") ? "ok" : "EMPTY"}`));
  log.push(`${tag} charts ${charts.join(" ")}`);
  await page.screenshot({ path: `previews/peru-${tag}.png`, fullPage: true });
  await ctx.close();
}
await browser.close();
writeFileSync("previews/console.log", log.join("\n") + "\n");
console.log(log.join("\n"));
