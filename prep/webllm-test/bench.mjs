// Run the Demo 5 test prompts on a model in WebLLM, in Chrome with WebGPU, and save the raw completions.
//
//   node bench.mjs MODEL_ID [K]          (MODEL_ID from models.json; K samples at temperature 0.5, default 8)
//   node bench.mjs --gpu                 (just report the WebGPU adapter)
//
// Environment:
//   CHROME        path to Chrome (default: the usual place on macOS, or /usr/bin/google-chrome)
//   HEADLESS=0    open a visible window (use this if the headless browser has no WebGPU adapter)
//   CHROME_FLAGS  extra flags, space-separated (Linux: "--enable-unsafe-webgpu --enable-features=Vulkan --use-angle=vulkan";
//                 without --use-angle=vulkan, the GPU device is lost at the first completion. With it, WebGL
//                 fails, and with it WebGPU, so the whole deck, with its TF.js demos, can't use WebGPU on Linux.)
//   PROMPTS       prompt file (default prompts.json; prompts-leak.json for the chatbot-habit probe)
//   RESULTS       output directory (default results)
//   LOCAL_DIR     serve the model from this local folder instead of its URL (for testing before upload)
//
// It serves the repository itself on http://127.0.0.1:8789 (a fixed port, so that the browser
// cache, which is per origin, holds the weights between runs) and keeps a browser profile in
// ./chrome-profile.
import http from "node:http";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import puppeteer from "puppeteer-core";

const HERE = path.dirname(new URL(import.meta.url).pathname);
const ROOT = path.resolve(HERE, "../..");
const PORT = 8789;
const args = process.argv.slice(2);
const cfg = JSON.parse(fs.readFileSync(path.join(HERE, "models.json"), "utf8"));
const chrome = process.env.CHROME || (process.platform === "darwin"
  ? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" : "/usr/bin/google-chrome");

const types = { ".html": "text/html", ".js": "text/javascript", ".wasm": "application/wasm", ".json": "application/json" };
const server = http.createServer((req, res) => {
  const u = decodeURIComponent(req.url.split("?")[0]);
  let file, base;
  if (u === "/test-page.html") { file = path.join(HERE, "test-page.html"); base = HERE; }
  else if (u.startsWith("/local/") && process.env.LOCAL_DIR) {
    // WebLLM asks for MODEL/resolve/main/FILE, as on Hugging Face
    base = path.resolve(process.env.LOCAL_DIR);
    file = path.join(base, u.slice(7).replace("/resolve/main/", "/"));
  } else { base = ROOT; file = path.join(ROOT, u); }
  if (!file.startsWith(base + path.sep) || !fs.existsSync(file) || fs.statSync(file).isDirectory()) {
    res.writeHead(404); res.end(); return;
  }
  res.writeHead(200, { "Content-Type": types[path.extname(file)] || "application/octet-stream" });
  fs.createReadStream(file).pipe(res);
}).listen(PORT, "127.0.0.1");
await new Promise((r) => server.once("listening", r));

const browser = await puppeteer.launch({
  executablePath: chrome, headless: process.env.HEADLESS === "0" ? false : "new", protocolTimeout: 0,
  args: [...(process.env.CHROME_FLAGS || "").split(" ").filter(Boolean), "--user-data-dir=" + path.join(HERE, "chrome-profile")],
});
let minFree = os.freemem();
const sampler = setInterval(() => { minFree = Math.min(minFree, os.freemem()); }, 2000);
try {
  const page = await browser.newPage();
  let last = 0;
  await page.exposeFunction("reportProgress", (t) => {
    const now = Date.now();
    if (t.startsWith("done") || now - last > 15000) { console.error("  " + t); last = now; }
  });
  page.on("console", (m) => { if (m.type() === "error" && !/Failed to load resource/.test(m.text())) console.error("  [page] " + m.text().slice(0, 300)); });
  await page.goto(`http://127.0.0.1:${PORT}/test-page.html`);
  await page.waitForFunction(() => window.runTests);
  const gpu = await page.evaluate(() => window.gpuInfo());
  if (args[0] === "--gpu") { console.log(JSON.stringify({ chrome: await browser.version(), gpu }, null, 1)); }
  else {
    const id = args[0], K = +(args[1] || 8);
    const rec = cfg.models.find((m) => m.model_id === id);
    if (!rec) throw new Error("no model " + id + " in models.json");
    const record = { ...rec, model_lib: `http://127.0.0.1:${PORT}/${rec.model_lib}` };
    if (process.env.LOCAL_DIR) record.model = `http://127.0.0.1:${PORT}/local/${id}`;
    const promptFile = process.env.PROMPTS || path.join(HERE, "prompts.json");
    const { tests } = JSON.parse(fs.readFileSync(promptFile, "utf8"));
    const t0 = Date.now();
    const r = await page.evaluate((rec, t, k, bos) => window.runTests(rec, t, k, bos), record, tests, K, cfg.bos);
    r.wallSeconds = (Date.now() - t0) / 1000;
    r.chrome = await browser.version(); r.gpu = gpu;
    r.machine = { platform: process.platform, arch: process.arch, cpus: os.cpus()[0]?.model, totalMemGB: os.totalmem() / 2**30, minFreeMemGB: minFree / 2**30 };
    const dir = path.resolve(process.env.RESULTS || path.join(HERE, "results"));
    fs.mkdirSync(dir, { recursive: true });
    const fn = path.join(dir, id + (process.env.PROMPTS ? "-" + path.basename(promptFile, ".json") : "") + ".json");
    fs.writeFileSync(fn, JSON.stringify(r, null, 1));
    console.log(`wrote ${fn}: load ${r.loadSeconds.toFixed(1)} s (${r.cachedBefore ? "from the browser cache" : "downloaded"}), min free memory ${(minFree / 2**30).toFixed(1)} GB`);
  }
} finally {
  clearInterval(sampler);
  await browser.close();
  server.close();
}
