// Demo 4.2's translator in a real browser: parity with Python, timing, screenshots.
//
//   node translation-test.mjs [REFERENCE.json]
//
// Opens demo4-attention/2-translation.html in headless Chrome (WASM backend, no GPU needed), waits for the
// model, and for every sentence of the reference (prep/winograd/verify_onnx.py's reference_int8.json):
// checks the English token ids (the JS SentencePiece against Python's), the French token ids, and the drawn
// matrix; times each translation; and saves everything to ../translation-test/browser-results.json for
// prep/winograd/score_browser.py. Screenshots of Demo 4.2's five examples go to ../translation-test/.
//
// Environment:
//   LOCAL_DIR   serve the model files from this folder (as /local/) instead of Hugging Face
//   DECK=1      open index.html instead and go to the translation slide (the model is loaded by the deck)
//   CHROME_FLAGS extra flags (for Demo 5's model on Linux: "--enable-unsafe-webgpu --enable-features=Vulkan --use-angle=vulkan")
//   HEADLESS=0  a visible window (headless Chrome on Linux has no WebGPU, so Demo 5's model needs this)
//   LIMIT       only the first LIMIT sentences;  VERBOSE=1  print each translation
//   CHROME      path to Chrome (default /usr/bin/google-chrome, or the usual place on macOS)
import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import puppeteer from "puppeteer-core";

const HERE = path.dirname(new URL(import.meta.url).pathname);
const ROOT = path.resolve(HERE, "../..");
const OUT = path.resolve(HERE, "../translation-test");
const PORT = 8790;
const refPath = process.argv[2] || path.join(OUT, "reference_int8.json");
const ref = fs.existsSync(refPath) ? JSON.parse(fs.readFileSync(refPath, "utf8")) : {};
const chrome = process.env.CHROME || (process.platform === "darwin"
  ? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" : "/usr/bin/google-chrome");
fs.mkdirSync(OUT, { recursive: true });

const types = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".wasm": "application/wasm", ".json": "application/json", ".css": "text/css" };
const server = http.createServer((req, res) => {
  const u = decodeURIComponent(req.url.split("?")[0]);
  let file, base;
  if (u.startsWith("/local/") && process.env.LOCAL_DIR) { base = path.resolve(process.env.LOCAL_DIR); file = path.join(base, u.slice(7)); }
  else { base = ROOT; file = path.join(ROOT, u); }
  if (!file.startsWith(base + path.sep) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) { res.writeHead(404); res.end(); return; }
  res.writeHead(200, { "Content-Type": types[path.extname(file)] || "application/octet-stream", "Content-Length": fs.statSync(file).size });
  fs.createReadStream(file).pipe(res);
}).listen(PORT, "127.0.0.1");
await new Promise((r) => server.once("listening", r));

const browser = await puppeteer.launch({
  executablePath: chrome, headless: process.env.HEADLESS === "0" ? false : "new", protocolTimeout: 0,
  args: [...(process.env.CHROME_FLAGS || "").split(" ").filter(Boolean), "--user-data-dir=" + path.join(HERE, "chrome-profile-translation"), "--window-size=1600,900"],
});
const FIVE = ["She buys a young horse.", "She buys a fast horse.", "He is in the kitchen.", "I do not eat cheese.",
  "The horse did not cross the road because it was too tired.", "The horse did not cross the road because it was closed."];
try {
  const page = await browser.newPage();
  await page.setViewport({ width: 1600, height: 900 });
  page.on("console", (m) => { if (m.type() === "error" || m.type() === "warn") console.log("  [page]", m.text()); });
  page.on("pageerror", (e) => console.log("  [page error]", e.message));
  const q = process.env.LOCAL_DIR ? "?model=/local/" : "";
  const t0 = Date.now();
  let frame;
  if (process.env.DECK) {
    await page.goto(`http://127.0.0.1:${PORT}/index.html${q}`, { waitUntil: "load" });
    const n = await page.evaluate(() => [...document.querySelectorAll(".slides > section")].findIndex((s) => (s.getAttribute("data-background-iframe") || "").includes("2-translation")));
    await page.waitForFunction(() => window.TranslatorHost && window.TranslatorHost.status === "ready", { timeout: 0, polling: 500 });
    console.log(`deck: translator ready after ${((Date.now() - t0) / 1000).toFixed(1)} s (LLM status: ${await page.evaluate(() => window.LLMHost && window.LLMHost.status)})`);
    // Demo 5's language model too, so that the two are measured together
    await page.waitForFunction(() => window.LLMHost && /^(ready|error)/.test(window.LLMHost.status), { timeout: 600000, polling: 1000 }).catch(() => {});
    console.log(`deck: LLM status after ${((Date.now() - t0) / 1000).toFixed(1)} s: ${await page.evaluate(() => window.LLMHost && window.LLMHost.status)}`);
    await page.evaluate((n) => Reveal.slide(n), n);
    await page.waitForFunction(() => [...document.querySelectorAll("iframe")].some((f) => f.src.includes("2-translation") && f.contentWindow.demo && f.contentWindow.demo.tr), { timeout: 0, polling: 200 });
    const h = await page.$("iframe[src*='2-translation']");
    frame = await h.contentFrame();
  } else {
    await page.goto(`http://127.0.0.1:${PORT}/demo4-attention/2-translation.html${q}`, { waitUntil: "load" });
    await page.waitForFunction(() => window.demo && window.demo.tr, { timeout: 0, polling: 200 });
    frame = page.mainFrame();
  }
  const tReady = (Date.now() - t0) / 1000;   // (includes the download, or reading the browser's cache)
  console.log(`model ready after ${tReady.toFixed(1)} s`);
  const results = {}, times = [];
  let tokOk = 0, idsOk = 0, maxDiff = 0, n = 0;
  const sentences = [...new Set([...FIVE, ...Object.keys(ref)])].slice(0, +(process.env.LIMIT || 1e9));
  for (const s of sentences) {
    const r = await frame.evaluate(async (s) => {
      const t = performance.now();
      const res = await window.demo.go(s);
      const ms = performance.now() - t;
      return { ms, enc: window.demo.tr.encode(s).ids, ids: res.ids, text: res.text, en: res.srcCased, fr: res.tgtCased, att: res.att };
    }, s);
    times.push(r.ms);
    if (process.env.VERBOSE) console.log(`  ${(r.ms / 1000).toFixed(2)} s  ${s} -> ${r.text}`);
    results[s] = r;
    const R = ref[s];
    if (!R) continue;
    n++;
    tokOk += JSON.stringify(r.enc) === JSON.stringify(R.src_ids);
    const same = JSON.stringify(r.ids) === JSON.stringify(R.tgt_ids);
    idsOk += same;
    if (same && r.att.length === R.att.length) for (let i = 0; i < r.att.length; i++) for (let j = 0; j < r.att[i].length; j++) maxDiff = Math.max(maxDiff, Math.abs(r.att[i][j] - R.att[i][j]));
    if (!same) console.log(`  differs: ${s}\n    browser: ${r.text}\n    python:  ${R.fr}`);
  }
  times.sort((a, b) => a - b);
  const words = (s) => s.split(/\s+/).length;
  const long = sentences.filter((s) => words(s) >= 12).map((s) => results[s].ms);
  console.log(`English tokens identical to Python: ${tokOk}/${n}; French tokens identical: ${idsOk}/${n}; max |matrix difference| where identical: ${maxDiff.toFixed(4)}`);
  console.log(`time per translation: median ${(times[times.length >> 1] / 1000).toFixed(2)} s, max ${(times[times.length - 1] / 1000).toFixed(2)} s; sentences of 12+ words: median ${long.length ? (long.sort((a, b) => a - b)[long.length >> 1] / 1000).toFixed(2) : "-"} s`);
  fs.writeFileSync(path.join(OUT, (process.env.DECK ? "browser-results-deck" : "browser-results") + (process.env.LIMIT ? "-partial" : "") + ".json"), JSON.stringify({ ready_s: tReady, results }, null, 0));
  // screenshots of the five examples, after the row-by-row reveal
  for (const [k, s] of FIVE.entries()) {
    await frame.evaluate((s) => window.demo.go(s), s);
    await new Promise((r) => setTimeout(r, 4000));
    await page.screenshot({ path: path.join(OUT, `${process.env.DECK ? "deck-" : ""}example-${k + 1}.png`) });
  }
  const mem = await page.evaluate(() => performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1e6) : null);
  console.log(`JS heap in use: ${mem} MB`);
} finally {
  await browser.close();
  server.close();
}
