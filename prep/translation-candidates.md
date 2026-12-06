# Demo 4.2 with long-distance, meaning-based gender agreement: what was run, and what was chosen

This is the report on the work planned in `prep/long-distance-gender-plan.md`. Everything here was run on this computer (RTX 3060, Chrome 158 on Linux), with the scripts in `prep/winograd/` and `prep/webllm-test/translation-test.mjs`.

## Outcome

Demo 4.2 now runs **OPUS-MT tc-big en→fr** (Helsinki-NLP, 233M parameters, CC-BY 4.0), quantized to 8 bits and exported to ONNX with its attention weights as outputs. **ONNX Runtime Web** runs it in the browser (WASM, single-threaded). The fifth example is Google's 2017 sentence, with nouns whose articles are visible. Jim's choice of cue words makes each one fit only one noun: an animal can't be closed, and a road can't be tired. Google's "wide" can describe the horse too (it doesn't fit), so that version was dropped.

| English | French (browser) | the pronoun's row |
|---|---|---|
| The horse did not cross the road because it was too **tired**. | Le cheval ne traversa pas la route parce qu'**il** était trop fatigué. | **horse 0.60**, road 0.06 |
| The horse did not cross the road because it was **closed**. | Le cheval ne traversa pas la route parce qu'**elle** était **fermée**. | **road 0.48**, horse 0.17 |

The twins differ only in the pronoun and the adjective, and the adjective agrees too (*fermée*). The pronoun's brightest English cell moves from *horse* to *road* (screenshots: `prep/translation-test/example-5.png`, `example-6.png`). The original GRU fails this pair: it writes "…car c'était fermé", with no pronoun, and even when it writes the right pronoun, its pronoun row is on *it* (0.67) and about 0 on both nouns (`prep/winograd/results/gru-tired-closed.json`: both twins right on 7 of 32 pairs, the row on the referent in 0 of 50 sentences).

On the whole family of 32 noun pairs (16 masculine-animal/feminine-path, 16 the other way around), the browser gets both twins right on 28. **The drawing is reliable in the gender order of the demo sentence (masculine animal, feminine path), but not in the other order** (section 3.1).

**Jim's original sentence ("The rabbit passed the turtle because it is fast/slow") is not achievable with any model that fits in a browser.** No dedicated translation model got that pattern right. The best of all the models was MADLAD-400 3B, with 8 of 28 pairs. With beam search, Llama-3.2-3B got 13 of 28. Section 1 has the full table.

## Criteria

| | target | result (measured in the browser) | |
|---|---|---|---|
| **P** | ≥ 90% of twin pairs right, nouns not used for tuning | tired/closed: **23/26 held-out pairs (88%)**, 28/32 overall (float32: 29/32). tired/wide: 25/26 | ✗ by one pair |
| **L** | pronoun row: referent ≥ 0.3 and ≥ 2× the other noun in ≥ 80%; brighter noun switches in ≥ 80% of twins | tired/closed, masculine animal / feminine path (as in horse/road): **27/32 (84%), switches 16/16**; feminine animal / masculine path: 16/32, switches 5/16. Overall on held-out pairs: 35/52 (67%), 18/26. (tired/wide: 49/52, 25/26) | ✓ for the demo's order, ✗ overall |
| **R** | examples 1–4 translate correctly and keep their features | all four translations identical to the GRU's. Example 1, *She buys a young horse* → *Elle achète un jeune cheval*: diagonal, each word's largest cell is its counterpart, 0.72–0.86. Example 2, *She buys a fast horse* → *Elle achète un cheval rapide*: crossed, *cheval* ← horse 0.57, *rapide* ← fast 0.71. Example 3: *la* ← kitchen 0.22. Example 4: *ne* ← not 0.57, *pas* ← not 0.51 | ✓ |
| **U** | one rule, fixed globally, chosen on dev, checked on held-out | one rule (below). Heads chosen on 20 hand-aligned dev sentences and 6 dev twin pairs, none of them examples 1–5 | ✓ |
| **H** | describable truthfully in one sentence | "How much the model looked at each English word while writing each French word: directly, or through a French word it had already written." Section 2 shows that the path drawn is the one the model uses | ✓ |
| **B** | ≤ ~300 MB (1 GB ceiling); ~2 s per 12-word sentence | **343 MB** download (Jim allowed up to 1 GB), cached by the browser. **0.5–0.6 s** per sentence (median 0.57 s, max 0.70 s; 12+ words: 0.60 s), the same with Demo 5's Llama loaded | ✓ (over the 300 MB target) |

Memory is the cost to watch: the translator adds about **0.7–0.9 GB** to the browser's memory (resident set: 1.08 GB for an empty page, 2.0 GB with the model loaded, 1.8 GB after garbage collection). In the deck, with Llama-3.2-3B ready on WebGPU as well, the test browser peaked at 3.55 GB. **Tested by Jim on the 13-inch M2 MacBook Pro (2022, 8 GB) with both models loaded: no memory spike and no slow-down**, so it should be fine on the presenting Mac, which is newer.

## 1. Which models write the right pronoun

`prep/winograd/testset3.py` has three patterns, each with ≥ 14 noun pairs. "pass" and "flee" use each pair in both orders. "cross" has 16 masculine-animal/feminine-path and 16 feminine-animal/masculine-path pairs. Every noun takes *le* or *la* (no *l'*). The first 6 pairs of each pattern are "dev" pairs, and the rest are held out. Runner: `run_hf.py`, and the whole sweep is `run_all.sh`. The table counts pairs with both twins right, out of all pairs (dodges like *c'était* and mistranslated nouns count as failures), with the held-out pairs in parentheses. b1 is greedy, b5 is beam 5.

| model | size | pass (fast/slow) | flee (afraid/dangerous) | cross (tired/wide) |
|---|---|---|---|---|
| OPUS-MT en-fr, b1 | 75M | 0/28 | 0/28 | 8/32 |
| **OPUS-MT tc-big en-fr, b1** | **233M** | 1/28 | 0/28 | **30/32 (25/26)** |
| OPUS-MT tc-big en-fr, b5 | | 0/28 | 0/28 | 29/32 |
| OPUS-MT tc-big, **int8 ONNX, in the browser** | 343 MB | 4/28 | 0/28 | **31/32 (25/26)** |

Added later, the pattern used in the demo, "…because it was {too tired | closed}" (both twins right, out of 32; held-out pairs in parentheses): OPUS-MT en-fr 19 (15/26), **tc-big 29 (24/26), and 28 (23/26) in the browser**, T5-base 26 (21/26), NLLB-600M 31 (25/26). The original GRU gets 7.
| T5-small, b1 | 60M | 0/28 | 5/28 | 4/32 |
| T5-base, b1 | 223M | 10/28 | 15/28 | 25/32 (20/26) |
| T5-large, b1 | 738M | 4/28 | 18/28 | 25/32 |
| Flan-T5 base / large | | 0/28 | 0/28 | 0/32 / 2/32 |
| M2M-100 418M, b1 | 418M | 0/28 | 1/28 | 7/32 |
| NLLB-200 distilled 600M, b1 | 600M | 1/28 | 17/28 | 31/32 (25/26) |
| NLLB-200 distilled 1.3B, b1 | 1.3B | 1/28 | 17/28 | 31/32 |
| NLLB-200 3.3B, b5 | 3.3B | 2/28 | 21/28 | 31/32 |
| MADLAD-400 3B, b1 | 3B | 8/28 | 24/28 | 31/32 |
| Llama-3.2-1B base, few-shot, b1 | 1B | 5/28 | 4/28 | 12/32 |
| Llama-3.2-3B base, few-shot, b5 | 3B | 13/28 | 9/28 | 25/32 |

Notes:

- The original test sets (`testset.py`, 47 pairs in 12 patterns) are summarized by `python summarize.py out/*_testset_*.json`. No model gets more than 15 of 47 pairs.
- The Llama models are the `unsloth/` mirrors (same weights), because Meta's gated repositories refused this token.
- The small OPUS-MT avoids the choice by writing *c'était* in "pass" and "flee". T5-base is the other small model that does "cross" (and partly "flee"), but it often drops or mistranslates a noun (7 of 32 pairs unscorable).
- **Gate 1:** tc-big is the smallest model under 1 GB that meets P on a pattern. It also translates examples 1–4 exactly as the GRU did.

## 2. Where the gender comes from (causal, independent of any drawing)

`causal.py` teacher-forces tc-big's own translation of each "cross" sentence. At the step that writes the pronoun, it measures d = logit(*il*) − logit(*elle*), then blocks attention links at that step only and sees whether the choice survives (64 sentences, 62 right without intervention):

| blocked at the pronoun step | right | mean d (+ = right) |
|---|---|---|
| nothing | 62/64 | +2.20 |
| cross-attention to both English nouns | 61/64 | +2.20 |
| cross-attention to the cue word (tired/wide) | 57/64 | +1.55 |
| all cross-attention except `</s>` | 35/64 | +0.55 |
| decoder self-attention to the French nouns and their articles | 37/64 | +0.21 |
| the same, layer 4 only / layer 5 only | 58/64 / 53/64 | +1.72 / +0.85 |
| **only heads (4,4) and (5,13), to the referent French noun only** | **38/64** | **+0.18** |
| only heads (4,4) and (5,13), to the other French noun only | 64/64 | +2.74 |

So the gender is read from the French side. Two decoder self-attention heads at the pronoun step look at the French noun the pronoun refers to (head 4.4: 0.73 against 0.15 for the other noun; head 5.13: 0.60 against 0.12), and blocking just that one link drops the model to chance. The English nouns are not consulted directly at that step. The encoder does no visible coreference: no encoder head puts more than 0.11 on either noun from "it". Unlike in Google's 2017 figure, **the link is not in the encoder's self-attention**, so a plain French × English cross-attention matrix cannot show it. The drawing has to follow the pronoun through the French noun.

## 3. The drawing

### 3.1 "closed" with a feminine animal

In "La vache n'a pas traversé le canal parce qu'**il** était fermé", the pronoun is right (15 of 16 such pairs), but the drawing doesn't point at *canal*. The model still reads the gender from the noun: in this order too, blocking only the referent noun in heads (4,4) and (5,13) at the pronoun step drops it to 10 of 32 (`causal.py --schema close --order fm`), and in the horse/road order to 14 of 32. But here the drawn head (5,13) is undecided (0.39 to the referent against 0.38 to the other noun), while head (4,4) carries the choice (0.56 against 0.31). With the masculine-animal/feminine-path order of the demo sentence, head (5,13) is clear (0.61 against 0.18). Drawing head (4,4) too would show this case, but it breaks examples 1, 2 and 4 (below), so the rule was kept. **So the twins shown in the talk should keep that order: a masculine animal and a feminine path** (cheval/route, chat/rue, lapin/rivière, renard/route, loup/rivière).


Each row of the matrix is a French word, and each column an English word. `explore.py` and `align.py` scored the candidate rules. One rule applies to every sentence:

- **X** = the cross-attention of decoder layer 4, heads 10, 8 and 0, averaged, at the step that writes each French word. English subword pieces are summed into words, and `</s>` is dropped, with each row renormalized. These are the layer-4 heads whose argmax alignment accuracy is ≥ 0.85 on 20 hand-aligned dev sentences, a threshold rule rather than hand-picked heads.
- **D** = the decoder self-attention of head 13 of layer 5 (the coreference head of section 2), from that step to the French words already written. Its weight on the step's own position counts as direct (s).
- **matrix = 0.25 X + 0.75 (D X + s X)**, rows normalized to 1.

What was tried and rejected, on the dev pairs:

- Cross-attention alone, any layer or the mean over layers or heads: L 0/12. The pronoun row looks at *it*, never at a noun.
- Mean-over-heads compositions: L ≤ 4/12, too diluted.
- Head 4.4 instead of 5.13: L 12/12. But that head also links every verb and adjective to its subject (*achète* → *elle*), which broke the earlier examples 1 and 2 and example 4.
- "Shift" rows (the step whose input is the word): a nearly perfect aligner (layer 2, head 11: 1.00), but it loses example 3's point, since the article's gender has to be decided while writing *la*.

The earlier examples 1 and 2 were *She buys a new car* / *She buys a red car*. With them, *voiture*'s row split between *red* and *car* (car 0.49, just under R's 0.5) in every principled choice of aligner heads. Jim replaced them with *She buys a young horse* / *She buys a fast horse*, which the rule passes on every word without any change to it. They are a cleaner pair anyway: *jeune* and *rapide* are spelled the same in both genders, as *rouge* is, while *nouvelle* agrees with its noun. They were found by a search over subjects, verbs, nouns and adjectives (*young* against *sick*, *rich*, *fast*, *red*, …), keeping pairs whose every French word has its counterpart as its largest cell at ≥ 0.5. "She has …" pairs also pass, but French *a* ("has") next to English "a" would confuse the audience.

Other twins for sentence 5, keeping its gender order (pronoun row with *too tired* / *closed*, in Python): *fox/road* (fox 0.42 / road 0.61), *rabbit/river* (rabbit 0.60 / river 0.53), *wolf/river* (wolf 0.45 / river 0.52). **Avoid *dog/street* and *cat/street*:** with "closed", the model writes *il* (wrong). Road-only cues that were tried, with "too tired" as the twin (both twins right out of 32, native int8): closed 29, too rocky 26, too steep 25, under construction 25, too slippery 24, too crowded 24, too muddy 23, bumpy 20, too bumpy 18, too busy 17.

## 4. In the browser

- **Export** (`export_onnx.py`): an encoder graph, and a one-step decoder graph with a key/value cache, written by hand from the Hugging Face weights. Each step outputs the attention rows of every layer and head, so the drawing uses the same pass that produced the translation. The float32 export gives the same greedy translations as Hugging Face on 200 of 200 sentences, with identical attention. int8 dynamic quantization (MatMul and Gather) makes it 343 MB and 3.3× faster. It changes the wording of 39 of 176 test sentences, mostly tense (*traversa* against *traversait*), and gets one more "cross" pair right.
- **Browser** (`demo4-attention/transformer-mt.js`): a SentencePiece unigram tokenizer in JS (identical English token ids to Python on 200 of 200 sentences), greedy decoding, and the drawing rule. WASM's int8 kernels round differently from the native ones, so 169 of 200 French outputs are token-for-token identical to Python's int8 run. The others differ in tense. All the criteria above were measured on the browser's own outputs (`prep/winograd/score_browser.py` on `prep/translation-test/browser-results.json`).
- **Weights:** on Hugging Face at [jpivarski/opus-mt-tc-big-en-fr-attention-onnx](https://huggingface.co/jpivarski/opus-mt-tc-big-en-fr-attention-onnx), cached in the browser's Cache API (`demo4-translator-v1`), so the page works offline after one visit. `?model=URL/` loads them from somewhere else.
- **Runtime:** ONNX Runtime Web 1.31.1, in `lib/onnxruntime-web/` (MIT), with the WASM backend. It runs single-threaded, because GitHub Pages doesn't send the cross-origin-isolation headers that threads need.
- **In the deck:** `common/translator-host.js`, loaded by `index.html` (its only change), starts loading the model 3 s after the deck opens, and the slide's iframe borrows it, as Demo 5 does with Llama. Measured with Llama-3.2-3B on WebGPU loading at the same time: the translator was ready 4.4 s after opening from the cache (5.5 s from Hugging Face on this network), and translations took 0.50–0.60 s.
- **Demo 4.1** still uses `seq2seq.js` and `model/` (unchanged), and still works (`prep/translation-test/demo4.1-check.png`).

## 5. Open points for Jim

1. **What the talk can say.** The model was not taught this pattern: these are the original OPUS-MT weights, trained on general parallel text. But it only gets this kind of sentence right (not "passed … fast/slow" or "ran away … afraid/dangerous"). The honest summary: "it learned that animals get tired and roads get closed, and when it writes the pronoun, it looks back at the French noun that the pronoun refers to." Keep the demo sentence's gender order (section 3.1).
2. ~~Example 2~~: settled by Jim's new pair, *a young horse* / *a fast horse*, which passes. The article still looks at *a*, not at the noun (*un* ← a 0.74, horse 0.04): this model mostly chooses the article's gender without attending to the English noun. Example 3 (*la* ← kitchen 0.22) is where that link shows.
3. **Memory:** settled. The 8 GB M2 runs both models smoothly. If it's ever needed: removing the embedding table's three copies (encoder input, decoder input, output layer, all tied) would save about 108 MB of download and about 200 MB of memory, at the cost of hand-editing the ONNX graphs.
5. **Type "did not", not "didn't".** With "didn't", the "closed" twin comes out *il* (wrong), on the Mac and on Linux alike. Across the family, "didn't" drops the score from 29 to 24 pairs with both twins right. The pronoun's row still points at *road* (0.39) in that case: the drawn head says road, and the other gender head wins. After pulling new versions of the repository, do one hard reload (⌘⇧R): a stale cached copy of WebLLM once stopped Demo 5 from loading on the Mac.
4. **The talk's narration of example 4** changes slightly: the new model writes *ne* while looking at *not* 0.57 and *eat* 0.3, and *pas* at *not* 0.5 and *cheese* 0.3.

## Reproducing

```bash
python3 -m venv --system-site-packages training/.venv     # torch, transformers from the system
training/.venv/bin/pip install sentencepiece sacremoses onnx onnxruntime datasets accelerate protobuf
cd prep/winograd
./run_all.sh && python summarize.py out/*_testset3_*.json                       # section 1
../../training/.venv/bin/python causal.py Helsinki-NLP/opus-mt-tc-big-en-fr      # section 2
../../training/.venv/bin/python cache_attn.py Helsinki-NLP/opus-mt-tc-big-en-fr cache/tcbig.pkl
../../training/.venv/bin/python align.py cache/tcbig.pkl                          # section 3
../../training/.venv/bin/python explore.py cache/tcbig.pkl --rules heads2
../../training/.venv/bin/python export_onnx.py ../../training/data/onnx-tcbig     # section 4
../../training/.venv/bin/python verify_onnx.py ../../training/data/onnx-tcbig int8
cd ../webllm-test && LOCAL_DIR=../../training/data/onnx-tcbig node translation-test.mjs
cd ../winograd && ../../training/.venv/bin/python score_browser.py ../translation-test/browser-results.json
```
