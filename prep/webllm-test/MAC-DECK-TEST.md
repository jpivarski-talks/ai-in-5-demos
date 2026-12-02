# Test: the talk with the in-browser language model, on this Mac (for Claude Code)

**Context.** The deck (`index.html`) now loads the few-shot demo's language model in the background from the first slide:
- `common/llm-host.js` runs WebLLM in a worker (`common/llm-worker.js`);
- the model is Llama-3.2-3B base from Hugging Face: the q4f16_1 build when WebGPU has `shader-f16`, otherwise q4f32_1;
- the few-shot slide (`#/few-shot`, `demo5-few-shot/1-complete.html`) borrows that model;
- holding R shows its status next to the window size.

`prep/webllm-test/MAC-TEST.md` (done before this) tested the model itself. This test checks the talk.

**Rules.**
- Write results only to `prep/webllm-test/results-mac/deck/`, and change no other file.
- Don't commit; the user will.

## Steps

1. **Automated run.** In `prep/webllm-test`, with `npm install` already done:
   ```
   RESULTS=results-mac/deck node deck-test.mjs 40
   ```
   - It serves the repository, opens the deck at the first slide in its own new browser profile, and records how long the model takes to become ready while it steps through slides (a first visit: it downloads 1.7 GB).
   - Then it goes to the few-shot slide and runs every preset at temperature 0 with 40 tokens, through the page's buttons.
   - Then it tests **stop**, and leaving the slide in the middle of a completion and coming back.
   - Use `HEADLESS=0` if the headless browser had no WebGPU adapter in the earlier test.

2. **Cached load.** Run it again to time a load from the browser's cache:
   ```
   RESULTS=results-mac/deck-cached node deck-test.mjs 40
   ```

3. **Compare.** For each preset, compare the completions with the temperature-0 completions of the same model in `results-mac/` (from MAC-TEST.md). They should match, except where the preset's prompt differs from the test prompt (e.g. no stop sequence, 40 tokens).
   - The *verbatim* preset should show few or no yellow marks (`marks`) in its first 40 tokens.

4. **By hand, with the user.** Ask the user to do this, and record what they say:
   - In a terminal: `cd` to the repository and `python3 -m http.server 8000`.
   - In Chrome, open <http://localhost:8000/> and, as in a talk, step through the first ten or so slides, including the ocean-model, snowflake, circle, and spirals demos.
     - Note whether the TF.js demos' optimizations run smoothly while the model loads.
     - Hold R now and then to see "language model: loading N%" and "ready".
   - Then go to <http://localhost:8000/#/few-shot> and press a few presets and **complete**. Check that:
     - text streams in blue;
     - **stop** works;
     - the *verbatim* preset highlights only real differences from the book;
     - typing in the box turns the highlighting off.
   - Open <http://localhost:8000/demo5-few-shot/1-complete.html> on its own: it loads the model itself, and **complete** pressed during loading shows "loading the model… N%".
   - Stop the server afterwards.

5. **Write `results-mac/deck/summary.md`**, short and factual:
   - which model loaded (`model` in `deck-test.json`);
   - ready times, first visit and cached;
   - per-preset completions and whether they match MAC-TEST.md's;
   - the stop and leave-the-slide results;
   - page errors (`errors`);
   - what the user saw by hand, including whether the demos stayed smooth while the model was loading.

6. **Report** to the user what to commit: `git add prep/webllm-test/results-mac/deck prep/webllm-test/results-mac/deck-cached`. `chrome-profile-deck/` (git ignores it) can be deleted afterwards to free about 1.8 GB.
