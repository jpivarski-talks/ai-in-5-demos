# Test: Llama-3.2-3B base in WebLLM on this Mac (for Claude Code)

**Context.** Demo 5 of the talk (`demo5-few-shot/1-complete.html`) is moving from a local llama-server to a base LLM running in the browser with WebLLM (vendored in `lib/web-llm/`). The model is Llama-3.2-3B *base*, converted by `training/convert_to_webllm.py` and hosted on Hugging Face in two quantizations:

- `jpivarski/Llama-3.2-3B-base-q4f16_1-MLC`: needs WebGPU's `shader-f16` (expected on Apple silicon); smaller and faster.
- `jpivarski/Llama-3.2-3B-base-q4f32_1-MLC`: the fallback.

`prep/webllm-test/results-linux/` has the q4f32 results from the Linux machine (RTX 3060), which had no `shader-f16`. This Mac stands in for a student's laptop. The question is whether q4f16 works here as well as q4f32 does on Linux, and how fast it loads and runs.

**Rules.**
- Work only in `prep/webllm-test/`, and write results only to `prep/webllm-test/results-mac/`.
- Don't change any other file. Don't commit or push; the user will.
- If something needs installing (Node.js, Chrome), ask the user first.

## Steps

1. **Setup.**
   - `cd prep/webllm-test`, then `node --version` (needs ≥ 18) and `npm install`.
   - Google Chrome must be in `/Applications`; otherwise set `CHROME` to its binary.

2. **Machine.** Record for the summary:
   - `sysctl -n machdep.cpu.brand_string`, `sysctl -n hw.memsize` (bytes) and `sw_vers`;
   - free disk space (`df -h .`): the browser cache will hold about 3.5 GB.

3. **WebGPU.** Run `node bench.mjs --gpu`.
   - Expect vendor `apple` and `"shaderF16": true`.
   - If it reports no adapter or a software adapter (swiftshader), use `HEADLESS=0` (a visible Chrome window) for this step and every later one, and say so in the summary.

4. **q4f16, first run.** This downloads 1.7 GB from Hugging Face into the test's own browser profile; note the network.
   ```
   RESULTS=results-mac node bench.mjs Llama-3.2-3B-base-q4f16_1-MLC 8
   ```
   - It runs 19 test prompts: 1 completion at temperature 0 and 8 at 0.5 each, which takes roughly 10–20 minutes.
   - The printed "load" time includes the download.
   - While it runs, check `memory_pressure | tail -1` a couple of times and note the results.

5. **q4f16, from the cache.** Only the temperature-0 completions, to time a cached load and check that they repeat:
   ```
   RESULTS=results-mac/cached node bench.mjs Llama-3.2-3B-base-q4f16_1-MLC 0
   ```

6. **q4f32.** The same two runs:
   ```
   RESULTS=results-mac node bench.mjs Llama-3.2-3B-base-q4f32_1-MLC 8
   RESULTS=results-mac/cached node bench.mjs Llama-3.2-3B-base-q4f32_1-MLC 0
   ```

7. **Chatbot-habit probe** (instructions with no examples; a base model should not answer like a chatbot):
   ```
   PROMPTS=prompts-leak.json RESULTS=results-mac node bench.mjs Llama-3.2-3B-base-q4f16_1-MLC 3
   ```

8. **Grade.**
   ```
   python3 grade.py results-mac results-linux > results-mac/scores.md
   python3 grade.py results-mac/cached > results-mac/scores-cached.md
   python3 grade.py -v results-mac >> results-mac/scores.md
   ```

9. **Write `results-mac/summary.md`**, short and factual:
   - the machine, Chrome version, and WebGPU adapter (with `shaderF16`);
   - **load times:** first download and from the cache, for each quantization;
   - **output speed:** median tokens/s, for each quantization;
   - **memory:** the lowest free memory that bench.mjs printed, and the `memory_pressure` readings;
   - **scores:** q4f16 against q4f32 against Linux q4f32, listing every test where they differ by more than 1/8, with the temperature-0 completions of those tests;
   - **repeatability:** whether the cached temperature-0 completions equal the first run's (`results-mac/cached/` against `results-mac/`);
   - **chatbot habits:** whether any probe completion answers like a chatbot ("Sure!", "Here is…", "Answer:", "Assistant:") or reads like a document (expected for a base model); quote one or two;
   - any errors or warnings printed.

10. **Report** to the user what to commit: `git add prep/webllm-test/results-mac`. `prep/webllm-test/chrome-profile/` holds the downloaded models (git ignores it); it can be deleted afterwards to free about 3.5 GB.
