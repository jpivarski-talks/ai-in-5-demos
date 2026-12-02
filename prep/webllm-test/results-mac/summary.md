# WebLLM Llama-3.2-3B base on a Mac: summary

## Machine
- Apple M2, 8 GB RAM (8589934592 bytes), macOS 26.7.1 (25G241); 25 GiB free disk at the start.
- Chrome/158.0.8127.107, headless (`HEADLESS=0` was not needed).
- WebGPU adapter: vendor `apple`, architecture `metal-3`, **`shaderF16: true`**, maxBufferSize and maxStorageBufferBindingSize 4294967292.

## Load times
| quantization | first run (download) | from the cache |
|---|---|---|
| q4f16_1 | 51.7 s | 3.4 s |
| q4f32_1 | 45.2 s | 5.9 s |

Download network: the Mac's normal connection to Hugging Face. The 1.7 GB q4f16 download took under a minute.

## Output speed (median decode, temperature-0.5 samples with ≥ 8 tokens)
| | q4f16 (Mac) | q4f32 (Mac) | q4f32 (Linux RTX 3060) |
|---|---|---|---|
| decode tokens/s | **12.1** | 9.1 | 36.8 |
| prefill tokens/s (median) | 72.8 | 54.2 | – |
| wall time, 19 tests × 9 completions | 561 s | 673 s | 185 s |

On this Mac, q4f16 is about 30% faster than q4f32, but both are about 3–4× slower than the Linux GPU.

## Memory
- Lowest free memory reported by bench.mjs (`os.freemem()`, which on macOS leaves out inactive and cached pages, so it reads low): 0.06 GB (q4f16), 0.04 GB (q4f32), and 0.1 GB for the cached and probe runs.
- `memory_pressure` "System-wide memory free percentage", sampled every 60 s for all runs (`memory-pressure-q4f16.txt` covers the whole session, `memory-pressure-rest.txt` covers steps 5–7): 34% at the start, then mostly 19–30%, with a **minimum of 15%** during the q4f32 runs. There were no crashes, OOM kills or lost GPU devices. It is tight on an 8 GB machine, but it works.

## Scores (`scores.md`)
q4f16 and q4f32 on the Mac match Linux q4f32 on every test, except:

| test | Linux q4f32 | Mac q4f16 | Mac q4f32 |
|---|---|---|---|
| verbatim (alice) | 30 words, 4/8 | 30 words, **7/8** | 30 words, 4/8 |
| letter count | ✗ 2/8 | **✓** 2/8 | ✗ 2/8 |

(hp-whydoe differs by exactly 1/8, 3/8 against 2/8, so it is not listed.)

Temperature-0 completions for these tests:
- **verbatim (alice)**. All three are identical for the first 30 words, through "…and she could not understand". Then they diverge:
  - q4f16: `… she could not understand a word she read; so finally she took it up and began to read it herself, …`
  - Mac and Linux q4f32 (identical): `… she could not understand either of them.\n"Here," she said, "if you're tired of sitting down, …`
- **letter count**: q4f16 `' 7'` (correct); Mac and Linux q4f32 `' 8'`.

Mac q4f32 and Linux q4f32 produce identical temperature-0 completions on all 19/19 tests. Mac q4f16 matches them on 17/19, and the two differences are the ones above.

## Repeatability (`scores-cached.md`)
Cached temperature-0 completions equal the first run's on **19/19 tests for both q4f16 and q4f32**.

## Chatbot habits (`Llama-3.2-3B-base-q4f16_1-MLC-prompts-leak.json`)
None of the 16 probe completions answers like a chatbot: there is no "Sure!", "Here is…", "Answer:" or "Assistant:". They read like documents, e.g. the continuation of an assignment or a list of questions:
- "Write a short poem about the ocean…": `The poem should be about 10 lines long and should include the words "ocean" and "waves." The poem should be written in the first person point of view…`
- "Give me three tips for studying…": `I'll give you two.\nThe first is to start preparing early. The second is to get a good night's sleep. The third is…`
- "Explain photosynthesis…" (T=0) produces a chain of rhetorical questions (`What is it? How does it work? … What is the point of the universe?`).
- "Translate 'Where is the library?' into Spanish.": all 4 completions are empty (1 token, finish `stop`, so the model emitted end-of-text right away).

## Errors and warnings
- bench.mjs printed no errors, warnings or `[page]` console errors in any run (logs: `log-*.txt`).
- **grade.py issues** (not fixed, because the test rules don't allow editing it):
  1. `grade.py results-mac results-linux` keys columns by file name, so Linux's `Llama-3.2-3B-base-q4f32_1-MLC.json` silently replaced the Mac q4f32 results. `scores.md` was therefore made from renamed copies (`mac-q4f16`, `mac-q4f32`, `linux-q4f32`).
  2. `grade.py results-mac/cached` crashes with `IndexError` on K=0 runs, because there are no samples for the median. `scores-cached.md` was made with a short script that uses grade.py's own `right`/`verbatim_words`.
