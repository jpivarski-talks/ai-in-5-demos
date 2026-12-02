// The base language model for Demo 5 (demo5-few-shot/1-complete.html), running in the browser:
// Llama-3.2-3B base, converted by training/convert_to_webllm.py and hosted on Hugging Face, run by
// WebLLM (vendored in lib/web-llm/) in a worker (common/llm-worker.js).
//
// index.html loads this as the talk starts, so the model downloads (1.7 GB the first time; the
// browser keeps it after that) and gets ready on the GPU in the background, long before the
// few-shot slide. The demo, in its iframe, borrows it from there: window.parent.LLMHost. On its own,
// the demo page loads this itself.
//
//   LLMHost.status   "loading 37%", "ready", or "error: ..."
//   LLMHost.ready    a promise of the WebLLM engine (rejected if it can't load)
//   LLMHost.BOS      the text of the start-of-text token, to put in front of every prompt
//                    (WebLLM's raw text completions leave it out, and Llama is worse without it)
//   LLMHost.onStatus(f)  calls f(status) on every change; returns a function that stops it
import * as webllm from "../lib/web-llm/web-llm.js";

const lib = (name) => new URL("../lib/web-llm/" + name, import.meta.url).href;
// 16-bit floating point on the GPU (WebGPU's "shader-f16", which Macs and most Windows laptops have)
// makes the model smaller and faster; without it, the 32-bit version
const MODELS = {
  f16: {
    model_id: "Llama-3.2-3B-base-q4f16_1-MLC",
    model: "https://huggingface.co/jpivarski/Llama-3.2-3B-base-q4f16_1-MLC",
    model_lib: lib("Llama-3.2-3B-Instruct-q4f16_1_cs1k-webgpu.wasm"),   // same architecture as the base model
    vram_required_MB: 2264, low_resource_required: true, required_features: ["shader-f16"],
    overrides: { context_window_size: 4096 },
  },
  f32: {
    model_id: "Llama-3.2-3B-base-q4f32_1-MLC",
    model: "https://huggingface.co/jpivarski/Llama-3.2-3B-base-q4f32_1-MLC",
    model_lib: lib("Llama-3.2-3B-Instruct-q4f32_1_cs1k-webgpu.wasm"),
    vram_required_MB: 2952, low_resource_required: true,
    overrides: { context_window_size: 4096 },
  },
};

const listeners = new Set();
let started = false, resolveReady, rejectReady;
const ready = new Promise((res, rej) => { resolveReady = res; rejectReady = rej; });
ready.catch(() => {});   // reported through status; a demo that awaits it sees the error

const host = {
  status: "not started",
  ready,
  BOS: "<|begin_of_text|>",
  onStatus(f) { listeners.add(f); return () => listeners.delete(f); },
  preload,
};
function setStatus(s) {
  host.status = s;
  for (const f of listeners) { try { f(s); } catch (e) { /* a listener in an unloaded iframe */ } }
}

// start loading (once); returns the promise of the engine
function preload() {
  if (!started) { started = true; load(); }
  return ready;
}
async function load() {
  try {
    if (!navigator.gpu) throw new Error("this browser has no WebGPU (it needs Chrome or Edge)");
    const adapter = await navigator.gpu.requestAdapter();
    // on Linux, Chrome has WebGPU off unless it's turned on in chrome://flags (and Vulkan with it)
    if (!adapter) throw new Error(/Linux/.test(navigator.userAgent) && !/Android/.test(navigator.userAgent)
      ? "WebGPU is off; turn on chrome://flags/#enable-unsafe-webgpu and #enable-vulkan"
      : "WebGPU found no usable GPU");
    const record = adapter.features.has("shader-f16") ? MODELS.f16 : MODELS.f32;
    setStatus("loading 0%");
    const worker = new Worker(new URL("./llm-worker.js", import.meta.url), { type: "module" });
    const engine = await webllm.CreateWebWorkerMLCEngine(worker, record.model_id, {
      appConfig: { model_list: [record] },
      logLevel: "WARN",
      initProgressCallback: (r) => setStatus(`loading ${Math.floor(100 * (r.progress || 0))}%`),
    });
    host.model = record.model_id;
    setStatus("ready");
    resolveReady(engine);
  } catch (e) {
    setStatus("error: " + (e && e.message ? e.message : String(e)));
    rejectReady(e);
  }
}

window.LLMHost = host;
// start once the page has settled, so the first slide (or the demo) appears without delay
setTimeout(preload, 1000);
