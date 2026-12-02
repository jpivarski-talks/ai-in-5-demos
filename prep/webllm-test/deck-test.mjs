// Test the talk itself: open the deck at the first slide, time how long the language model takes to
// load in the background (LLMHost.status), step through some slides meanwhile, then go to the
// few-shot slide and run every preset at temperature 0 through the page's own buttons.
// (The verbatim preset was removed; the "marks" count below is kept for any preset that checks text.)
//
//   node deck-test.mjs [MAX_TOKENS]      (default 40 tokens per completion)
//
// Same environment variables as bench.mjs (CHROME, HEADLESS, CHROME_FLAGS, RESULTS). It serves the
// repository on http://127.0.0.1:8790 and uses its own browser profile (./chrome-profile-deck), so
// the first run downloads the model like a first visit to the talk; run it twice to time a cached load.
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import puppeteer from "puppeteer-core";

const HERE = path.dirname(new URL(import.meta.url).pathname);
const ROOT = path.resolve(HERE, "../..");
const PORT = 8790;
const maxTokens = +(process.argv[2] || 40);
const chrome = process.env.CHROME || (process.platform === "darwin"
  ? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" : "/usr/bin/google-chrome");
const types = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".wasm": "application/wasm",
                ".json": "application/json", ".css": "text/css", ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml" };
const server = http.createServer((req, res) => {
  const file = path.join(ROOT, decodeURIComponent(req.url.split("?")[0]));
  if (!file.startsWith(ROOT) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { "Content-Type": types[path.extname(file)] || "application/octet-stream" });
  fs.createReadStream(file).pipe(res);
}).listen(PORT, "127.0.0.1");
await new Promise((r) => server.once("listening", r));
const browser = await puppeteer.launch({
  executablePath: chrome, headless: process.env.HEADLESS === "0" ? false : "new", protocolTimeout: 0,
  args: [...(process.env.CHROME_FLAGS || "").split(" ").filter(Boolean), "--user-data-dir=" + path.join(HERE, "chrome-profile-deck")],
});
const report = { errors: [], statuses: [] };
try {
  const page = await browser.newPage();
  await page.setViewport({ width: 1600, height: 900 });
  page.on("pageerror", (e) => report.errors.push(String(e).slice(0, 300)));
  page.on("console", (m) => { if (m.type() === "error" && !/Failed to load resource/.test(m.text())) report.errors.push("[console] " + m.text().slice(0, 300)); });
  const t0 = Date.now();
  await page.goto(`http://127.0.0.1:${PORT}/index.html#/0`);
  await page.waitForFunction(() => window.Reveal && Reveal.isReady() && window.LLMHost);
  // walk through the first slides while it loads, as in a talk (the TF.js demos run then too)
  let last = "";
  for (let i = 0; ; i++) {
    const st = await page.evaluate(() => window.LLMHost.status);
    if (st !== last) { report.statuses.push([((Date.now() - t0) / 1000).toFixed(1), st]); console.error(`  ${((Date.now() - t0) / 1000).toFixed(0)} s: ${st}`); last = st; }
    if (st === "ready" || st.startsWith("error")) break;
    if (i % 10 === 0) await page.evaluate(() => Reveal.next());
    await new Promise((r) => setTimeout(r, 1000));
  }
  report.loadSeconds = (Date.now() - t0) / 1000;
  report.model = await page.evaluate(() => window.LLMHost.model);
  // the few-shot slide: its iframe borrows the deck's model
  await page.evaluate(() => { location.hash = "#/few-shot"; });
  const frameHandle = await page.waitForFunction(() => {
    const f = Reveal.getSlideBackground(Reveal.getCurrentSlide()).querySelector("iframe");
    return f && f.contentWindow && f.contentWindow.demo && f.contentWindow.PRESETS ? f : null;
  }, { timeout: 30000 });
  const frame = await (await frameHandle.asElement()).contentFrame();
  report.borrowed = await frame.evaluate(() => !window.LLMHost && !!window.parent.LLMHost);   // the page has no model of its own
  await frame.evaluate((mt) => {
    document.getElementById("temp").value = "0"; document.getElementById("temp").dispatchEvent(new Event("change"));
    document.getElementById("maxtok").value = String(mt); document.getElementById("maxtok").dispatchEvent(new Event("change"));
  }, maxTokens);
  report.presets = [];
  for (const label of await frame.evaluate(() => PRESETS.map((p) => p.label))) {
    const r = await frame.evaluate(async (label) => {
      [...document.querySelectorAll("#side .btn")].find((b) => b.textContent === label).click();
      const t = performance.now();
      await window.demo.complete();
      const box = document.getElementById("text");
      const comp = [...box.querySelectorAll(".completion")].map((s) => s.textContent).join("");
      return { label, seconds: (performance.now() - t) / 1000, completion: comp, error: document.getElementById("err").textContent,
               marks: box.querySelectorAll("mark.diff, .gap").length };
    }, label);
    console.error(`  ${label}: ${JSON.stringify(r.completion.slice(0, 80))}${r.error ? " ERROR " + r.error : ""}`);
    report.presets.push(r);
  }
  const ok = !(await page.evaluate(() => window.LLMHost.status)).startsWith("error");
  // stop in the middle, then leave the slide in the middle of a completion
  if (ok) report.stop = await frame.evaluate(async () => {
    document.getElementById("maxtok").value = ""; document.getElementById("maxtok").dispatchEvent(new Event("change"));
    [...document.querySelectorAll("#side .btn")].find((b) => b.textContent === "few-shot").click();
    const p = window.demo.complete();
    await new Promise((r) => setTimeout(r, 4000));
    window.demo.complete();   // a second press is "stop"
    await p;
    const len = () => [...document.querySelectorAll(".completion")].map((s) => s.textContent).join("").length;
    const n = len();
    await new Promise((r) => setTimeout(r, 1500));
    return { charsAtStop: n, charsLater: len(), error: document.getElementById("err").textContent, button: [...document.querySelectorAll(".btn.primary")].pop().textContent };
  });
  if (ok) {
  await frame.evaluate(() => { window.demo.complete(); });   // starts a long completion...
  await new Promise((r) => setTimeout(r, 2000));
  await page.evaluate(() => Reveal.prev());                    // ...and leaves the slide
  await new Promise((r) => setTimeout(r, 1500));
  await page.evaluate(() => Reveal.next());                    // back again: the model must be free
  const frame2Handle = await page.waitForFunction(() => {
    const f = Reveal.getSlideBackground(Reveal.getCurrentSlide()).querySelector("iframe");
    return f && f.contentWindow && f.contentWindow.demo ? f : null;
  }, { timeout: 30000 });
  const frame2 = await (await frame2Handle.asElement()).contentFrame();
  report.afterLeaving = await frame2.evaluate(async () => {
    document.getElementById("maxtok").value = "10"; document.getElementById("maxtok").dispatchEvent(new Event("change"));
    [...document.querySelectorAll("#side .btn")].find((b) => b.textContent === "capitals" || b.textContent === "ingredients").click();
    const t = performance.now(); await window.demo.complete();
    return { seconds: (performance.now() - t) / 1000, completion: [...document.querySelectorAll(".completion")].map((s) => s.textContent).join(""), error: document.getElementById("err").textContent };
  });
  }
  const dir = path.resolve(process.env.RESULTS || path.join(HERE, "results"));
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, "deck-test.json"), JSON.stringify(report, null, 1));
  console.log(`model ${report.model} ready after ${report.loadSeconds.toFixed(0)} s; stop: ${JSON.stringify(report.stop)}; after leaving: ${JSON.stringify(report.afterLeaving)}; errors: ${report.errors.length}`);
} finally {
  await browser.close();
  server.close();
}
