# Plan: a Demo 4.2 translator that shows long-distance, meaning-based gender agreement

For Claude Code, working in the root of the `ai-in-5-demos` repository on a git branch. Suggested home for this file: `prep/long-distance-gender-plan.md`. Suggested home for the two companion files (section 4): `prep/winograd/`.

This document was written at the end of a long investigation that you have not seen. Sections 2 to 4 carry over everything that was learned, so that you do not repeat it. Sections 5 to 8 are the work.

## 1. What Jim wants

Demo 4.2 (`demo4-attention/2-translation.html`, embedded by `index.html` as a full-slide iframe) takes a typed English sentence, shows a French translation, and draws an attention matrix with French words down the side and English words across the top. Jim uses four sentences in the talk and wants to add a fifth kind, more ambitious than the others:

> A sentence with two nouns of different French gender, each with a visible article, followed by a clause that refers to one of them as "it". Which noun "it" means is decided by the meaning of the sentence, not its syntax. The model must write the correctly gendered French pronoun (il or elle), and the matrix must show a strong weight between that pronoun and the distant noun that determines its gender.

The point for the audience is that long-distance word correlations give the model access to information beyond syntax. The audience does not speak French, which is why the articles (le, la) have to be visible: they are how Jim shows which noun has which gender.

The model that does this replaces the current one in Demo 4.2. Everything else in the talk stays as it is.

### 1.1 The five examples

The first four are regressions: they work today and must keep working, with the same visual story. The reference column is the current model, run through the repo's own `seq2seq.js` [measured].

| # | English | What the matrix must show | Current model |
|---|---|---|---|
| 1 | She buys a new car. | Nearly diagonal: one French word per English word. | "Elle achète une nouvelle voiture." Diagonal weights 0.83 to 0.98. |
| 2 | She buys a red car. | The adjective follows the noun in French, so the matrix is not diagonal. | "Elle achète une voiture rouge." voiture←car 0.98, rouge←red 0.95. |
| 3 | He is in the kitchen. | "la" attends to "kitchen" as well as "the", because the article's gender depends on the noun. | "Il est dans la cuisine." Row "la": kitchen 0.49, the 0.34. |
| 4 | I do not eat cheese. | The single word "not" becomes both "ne" and "pas", separated by the verb. | "Je ne mange pas de fromage." ne←not 0.64, pas←not 0.62. |
| 5 | (to be chosen, see section 7) | The pronoun's row has a strong weight on the noun it refers to, and that weight moves to the other noun when one word of the sentence changes. | Fails: writes "il" for both versions, with the pronoun's weight on "it" only. |

Jim changed example 4 from "I don't like cheese" to avoid contractions in both languages. Keep the examples free of contractions.

### 1.2 Hard constraints

1. It runs in a browser, with no build step, in plain HTML and JavaScript, like every other page (see `prep/ai-README.md`). Libraries are vendored in `lib/`, not loaded from a CDN. After the first load it must work offline.
2. The attention weights that are drawn come from the model that produced the translation, computed in the browser for whatever sentence is typed. Nothing is precomputed or hard-coded per sentence.
3. Ideally there is a single attention head. If there are several, one fixed, reasonable aggregation is used for every sentence.
4. Memory and speed stay modest. Note that `index.html` already preloads Demo 5's Llama-3.2-3B (1.7 GB download, 2.3 to 3.0 GB of GPU memory, see `common/llm-host.js`), so the new model has to coexist with that.
5. `index.html` and the other demos are unchanged. In particular, Demo 4.1 (`1-embedding.html`) loads the same `demo4-attention/model/` through `Seq2Seq.Translator.load` and uses `tr.vector` and `tr.nearest` on the English embedding in `weights.bin`. Do not delete or change `seq2seq.js` or `model/` unless you give 4.1 another source for those vectors and show that it still works.
6. The page keeps its look and its small scripting hook (`window.demo = { tr, go(sentence), res }`), which is useful for testing.

### 1.3 Acceptance criteria (proposed targets; Jim may adjust them)

- **P, pronoun.** On a family of sentences built from the headline pattern, with at least 12 noun pairs in both orders (24 twin pairs), at least 90% of twin pairs have both pronouns right. Measured with the same weights (after quantization) and the same decoding (greedy or beam) that the browser uses, on nouns that were not used to tune anything.
- **L, link.** In the matrix the page draws, in the pronoun's row, the cell under the noun it refers to is at least 0.3 and at least twice the cell under the other noun, in at least 80% of sentences. Between the twins, the brighter of the two noun cells switches in at least 80% of pairs. (The page's colormap is dark red at 0.1, bright red near 0.4, and prints the number at 0.4 and above.)
- **R, regressions.** Examples 1 to 4 translate correctly and keep their features: in 1 and 2 each French word's largest cell is its English counterpart and is at least 0.5; in 3 the row for "la" has at least 0.2 on "kitchen"; in 4 the rows for "ne" and "pas" both have their largest cell on "not".
- **U, one rule.** The same display rule for every sentence. Any choice of layer, head, or weighting is fixed globally, chosen on development sentences, and checked on held-out ones.
- **H, honest.** The quantity drawn can be described truthfully to a lay audience in one sentence. If the criteria cannot be met, say so with numbers instead of bending the display.
- **B, browser.** Targets: at most about 300 MB to download (ask before going above that; 1 GB is a ceiling), and translation plus matrix in about 2 seconds for a 12-word sentence on a laptop.

## 2. Evidence labels used below

- **[measured]**: run during the investigation, with the conditions stated.
- **[published]**: from a paper or post that was looked up; links in appendix D.
- **[third-party]**: from a web page that was not independently checked.
- **[from memory]** and **[untested]**: plausible, not verified. Check before relying on them.

The investigation's sandbox could not reach Hugging Face. Nothing hosted only there was tested: not OPUS-MT, T5, mBART, MADLAD, the standard NLLB checkpoints, or any language model. You have access that the investigation did not, so prefer your own runs to anything below that is not marked [measured]. The repo's `prep/webllm-candidates.md` sets the standard: a real test, not a survey.

## 3. What is already known

### 3.1 The current model

`training/train_translator.py` trains it and `demo4-attention/seq2seq.js` runs it in the browser. It is a bidirectional GRU encoder, a GRU decoder, and one additive (Bahdanau) attention head between them. Tokens are whole words (11,476 English, 14,399 French). It has 8.4M parameters, stored as 16.8 MB of float16, and was trained on Tatoeba sentence pairs in about 15 minutes on an RTX 3060. `translate(text)` returns `{ src, tgt, att, srcCased, tgtCased, unknown }`, where `att[i][j]` is the weight of English word `j` when writing French word `i`.

### 3.2 Why the current model cannot meet the goal [measured]

It does not choose the pronoun by meaning. A result that looked like success ("The rabbit passed the frog because it is fast/slow" giving il/elle) was a coin flip: il 49% against elle 41% for "fast", elle 51% against il 39% for "slow". Across 160 masculine-subject, feminine-object noun pairs in that template, the right pattern appeared 10% of the time. With the roles reversed it appeared 2% of the time, and il/il 75%. The word "slow" nudges the model slightly toward "elle" whichever animal is slow. Even with a single feminine noun and no competitor, "it" became "elle" at most about a third of the time.

More important for this plan is where its real long-distance agreement travels. Adjective gender is right 91 to 100% of the time in simple sentences ("The house was not very big" gives "grande"). Swapping the noun for one of the other gender and patching one internal pathway at a time showed:

| Decision | Through attention at that step | Through the encoder's recurrent state | Through the decoder's recurrent state |
|---|---|---|---|
| Adjective after the noun ("grande") | about 0% (weight on the noun: 0.004) | about 1% | 99% |
| Article before the noun, "He is in the kitchen" | about half (weight on the noun: 0.54) | about half | about 1% |
| Article before the noun, "I like the kitchen" | 5% (weight on the noun: 0.09) | 89% | 4% |

Two interventions make the same point. If the attention head is forbidden from looking at "kitchen" at all, "I like the kitchen" still comes out as "J'aime la cuisine", because the encoder had already copied the noun into its neighbours' vectors. If one French word is overwritten ("She is very happy", forcing "Il"), everything after it follows the French ("Il est très heureux") and ignores the English.

The conclusion: in a recurrent model the hidden states are a second and third wire between distant words, and the attention matrix shows neither. No amount of retraining this architecture makes the matrix a faithful picture of long-distance links. The replacement has to be a model in which attention is the only connection between positions, which means a Transformer. That is necessary, not sufficient (section 3.5).

### 3.3 Dedicated Transformer translation models [measured]

Three models were run on 47 twin pairs across 12 patterns (passing fast/slow, fits too big/too small, broke heavy/fragile, and so on). A pair counts only if both twins get the right pronoun. A pair is scorable only if both nouns come through with different genders and a gendered pronoun appears.

| Model | Conditions | Pairs both right | Same pronoun for both twins |
|---|---|---|---|
| M2M-100, 418M | CTranslate2, beam 5 | 0 of 23 | 91% |
| M2M-100, 1.2B | CTranslate2, beam 5 | 1 of 26 | 96% |
| NLLB-200 distilled, 600M | 8-bit ONNX export from an Android app, greedy | 5 of 46 | 89% |

Jim's own example fails on all three. NLLB writes "Le lapin a passé la tortue parce qu'elle est rapide" and "…parce qu'elle est lente": the nearer noun both times. NLLB got the famous trophy and suitcase pair right and the four other "fit" pairs wrong, which suggests it has seen that sentence, not that it reasons about sizes.

One pattern is different. NLLB got all three "ran away from … because it was afraid / dangerous" pairs, so that pattern and three similar ones were tested on more nouns, in both orders:

| Pattern (cue for first noun / cue for second noun) | NLLB-200 600M | M2M-100 1.2B |
|---|---|---|
| ran away from: afraid / dangerous | 14 of 15 | 6 of 8 |
| ate: hungry / delicious | 4 of 8 | 0 of 7 |
| followed: lost / leading the way | 0 of 6 | 0 of 6 |
| attacked: hungry / weak | 0 of 6 | 0 of 4 |

Examples from NLLB: "La souris s'est enfuie du chat parce qu'elle avait peur" and "…parce qu'il était dangereux"; "Le renard s'est enfui de la poule parce qu'il avait peur" and "…parce qu'elle était dangereuse". So NLLB has one learned association (fear belongs to the one fleeing, danger to the thing fled from) that flips the pronoun on a single non-syntactic word, consistently. It is not general reasoning: "Le loup a attaqué la chèvre parce qu'elle avait faim" makes the goat the hungry one.

Speed, for scale: on one CPU core, these took roughly 1 to 2 seconds per sentence.

### 3.4 Published evidence

- Wino-X (Emelin and Sennrich, EMNLP 2021) is a benchmark built for exactly this test in French, German and Russian. It found the task exceptionally hard for translation models, which fall back on biases and miss the disambiguating word [published].
- A 2023 EACL study, "Evaluating and Improving the Coreference Capabilities of Machine Translation Models", compared commercial and open-source translation systems with dedicated coreference resolvers on Wino-X and related sets. The resolvers were far ahead [published].
- Language models, as opposed to translation models, reached around 90% on Winograd-style tests years ago (Kocijan and colleagues, "The Defeat of the Winograd Schema Challenge") [published].
- The precedent for the picture Jim wants: Google's 2017 post introducing the Transformer shows an English-to-French model translating "The animal didn't cross the street because it was too tired" and the same sentence ending in "wide", and reports that both came out right. Its figure is the encoder's self-attention for the word "it", going from the fifth to the sixth layer, in one of eight heads: the weight sits on "animal" in one sentence and "street" in the other [published]. The paper's Figure 4 likewise shows two heads in layer 5 of 6 of the encoder that appear to resolve a pronoun [published]. The deck's slide just before Demo 4.2 already shows this sentence (`img/self-attention.gif`).

### 3.5 What follows for the design

1. Jim's belief is that a Transformer must put a strong attention weight between "it" and its noun to get the gender right. The precedent supports this for one model, one sentence pair, one head, in the **encoder's self-attention** (English word to English word). Treat it as a hypothesis to test on each candidate, not a guarantee. In a multi-layer model the information can be relayed through intermediate tokens.
2. The current page draws decoder-to-encoder attention (French rows, English columns). In a Transformer that matrix will most likely put the pronoun's weight on "it", as the GRU does. To show the noun in a French-by-English matrix, the drawing has to compose the two steps: the pronoun looks at "it", and "it" looked at the noun.
3. The gender may also arrive from the French side. In the GRU, the adjective took its gender from the French words already written. The Transformer equivalent is the decoder's self-attention from "elle" back to "la poule". If that is the route a candidate uses, a faithful picture needs earlier French words as extra columns, or it will miss the link. Measure which route each candidate uses before designing the display.
4. Pretrained models use subword tokens and add special tokens (end of sentence, language tags). The page shows whole words, so attention has to be merged to words, and special tokens, which tend to soak up weight, have to be handled deliberately.
5. Multi-layer cross-attention is not automatically a clean word alignment. Examples 1 to 4 are not free: they need the same care as example 5.

## 4. The companion files

`winograd_en_fr_harness.zip` contains:

- `testset.py`: the main set, 47 twin pairs (94 sentences) in 12 patterns. `testset2.py`: the follow-up set, 36 pairs in 4 patterns. Each has a noun lexicon `N` (English noun to accepted French translations with gender) and `items()`, which yields `{id, schema, A, B, ref, en}`. The id is `pattern|A|B|ref`, where `ref` is `A` or `B`: the noun that "it" refers to.
- `score.py`: `python3 score.py out.json [-v]`, with `TESTSET=testset2` in the environment for the follow-up set. `out.json` maps each id to the model's French. Verdicts are `right`, `wrong`, `dodge` (no il or elle after the nouns, for example "c'est"), and `nouns` (a noun was dropped or mistranslated, or both came out the same gender). It reports sentence accuracy, pair accuracy, how often both twins get the same pronoun, and two habits (how often "il", how often the first noun).
- `run_m2m.py` and `run_nllb.py`: the runners that were used. They contain sandbox paths and unusual model formats. Use them as records, not as tools; write a generic Hugging Face runner instead.

`winograd_en_fr_results.csv` has one row per sentence with every model's translation and verdict.

Scorer caveats: it takes the last il or elle in the sentence as the pronoun, and it recognises nouns only from the lexicon. When you add nouns, add their French forms. Read the `-v` output for any model you intend to recommend; do not trust the totals alone.

## 5. Candidate routes

No route is known to work end to end. They are ordered by how cheap they are to rule in or out.

### Route A: an existing encoder-decoder translation model, run through ONNX in the browser

| Candidate | Behaviour on the tests | Browser footprint |
|---|---|---|
| OPUS-MT English-French (Marian, roughly 75M parameters [from memory]) | [untested] | About 100 MB quantized, runs on WASM through Transformers.js [third-party] |
| OPUS-MT "tc-big" English-French (roughly 230M [from memory]) | [untested] | About 265 MB quantized for a comparable pair [third-party] |
| T5 or Flan-T5, small and base ("translate English to French:") | [untested] | Small enough |
| NLLB-200 distilled 600M | Passes the "ran away" pattern, fails the rest [measured, 8-bit, greedy] | About 0.9 to 1 GB quantized: heavy |
| M2M-100 418M | Fails [measured]. Skip. | |
| NLLB 1.3B and 3.3B, MADLAD-400 | [untested] | Too big for the browser. Run them in Python only, to learn the ceiling for dedicated translation models. |

Test the small OPUS-MT model first. If it passes any pattern consistently it is by far the best fit. The expectation, from section 3.3, is that it will not pass most patterns.

Licences [from memory, check the model cards]: NLLB-200 is CC-BY-NC, which Jim must accept explicitly; OPUS-MT models are CC-BY or Apache; M2M-100 is MIT; T5 is Apache.

### Route B: a small model trained here, with the pattern in its training data

Replace the GRU with a small Transformer trained by a new script in `training/`, keeping whole-word tokens, a file of tens of megabytes, and hand-written inference in JavaScript in the style of `seq2seq.js`. Add synthetic twin sentences to the Tatoeba data so that the model learns the pattern. A variant (B′) fine-tunes a small OPUS-MT model on the same synthetic sentences instead of training from scratch.

What this buys: tiny, fast, whole words on the axes, and very few attention matrices. With single-head layers, and an architecture in which attention is the only connection between positions, an aggregated picture is close to exact by construction. One sketch [untested]: an encoder that is only embeddings plus positions, and a decoder of two or three layers, each with one self-attention head over the French so far and one cross-attention head over the English. Then every cross-word dependency is one of a handful of matrices.

What it costs: the capability is taught, not found. The model will generalise to unseen nouns in a taught pattern if trained well, and probably not to unseen patterns. Whether that still makes Jim's point ("the model uses meaning") is his decision, and the talk would need to say that the model was shown examples of this kind of sentence. Ask before investing (section 8). If you take this route, hold out nouns and at least one whole pattern, and report both.

### Route C: a language model used as the translator

This is the only family with published evidence of doing these inferences in general. The deck already loads Llama-3.2-3B base for Demo 5, and a base model translates from a few-shot prompt ("English: … French: …"). The obstacle is constraint 2: WebLLM returns text and token probabilities, not attention weights [from memory, verify], so getting them means rebuilding the model library with extra outputs or running a second copy in another runtime. The matrices are also many layers by many heads over one sequence that holds both languages. Treat this as the last resort for the browser. It is still cheap to test in Python, and worth doing, because it tells Jim what the ceiling is and whether fast/slow is achievable at all.

## 6. Work plan

Stop at each gate and report to Jim with numbers before going on.

### Phase 0: set up

1. Work on a branch. Put this file in `prep/` and the two companion files in `prep/winograd/`.
2. Confirm the harness runs: score the translations in the CSV and reproduce the tables in section 3.3.
3. Record the current model's outputs for examples 1 to 4 with the snippet in appendix B, and keep them as the regression reference.

### Phase 1: which models write the right pronoun (Python)

1. Write a generic runner for Hugging Face sequence-to-sequence models that writes `{id: french}`. Use the standard checkpoints. Note per model: language tags for NLLB and M2M-100, the task prefix for T5.
2. Extend the test sets. Add Google's pattern with nouns that take a visible article ("The dog did not cross the street because it was too tired / too wide"). Add more noun pairs to "ran away". Keep to nouns whose French article is le or la (not l'), with one common translation.
3. Run every Route A candidate, plus the larger models as ceilings, plus Route C's language models through a few-shot prompt (Llama-3.2-3B base, since it is already in the deck, and its 1B sibling). Run each with greedy decoding and with beam search, and again after quantization, because near-ties flip.
4. Report a table: model, size, pairs right per pattern, overall.

**Gate 1.** If a browser-sized model meets criterion P on at least one pattern, go to phase 2 with it. If only models too big for the browser do, or none, report that and ask Jim to choose between Route B and Route C.

### Phase 2: which picture shows the link (Python)

Do this before any browser work. It is the main technical risk.

1. For each surviving candidate, get every attention tensor for each test sentence in one teacher-forced forward pass: encoder self-attention, decoder self-attention, cross-attention, for every layer and head. In Hugging Face this is `output_attentions=True`; some models need the "eager" attention implementation to return them.
2. Merge subwords to words. Define display words with the repo's own tokenizer rules (`tokenize_en` and `tokenize_fr` in `training/train_translator.py`, mirrored in `seq2seq.js`), so that "qu'" and "il" stay separate rows as they are today. Map subword pieces to those words by character position. Sum over the pieces of an English word; for a French word that is several pieces, try the first piece and the mean.
3. Decide what to do with special tokens: drop their columns and renormalise each row, or keep them. Report how much weight they hold.
4. First find out where the model gets the gender, causally, independent of any drawing: swap the referent noun for one of the other gender and see what changes; block or patch individual attention layers. This tells you whether the route is English-side (encoder self-attention), French-side (decoder self-attention), or direct.
5. Then evaluate candidate drawings against criteria L and R, simplest first:
   - cross-attention averaged over heads, for each single layer, and averaged over all layers;
   - cross-attention composed with the encoder's self-attention, either one fixed layer and head (as in Google's figure) or "attention rollout" over the layers [from memory: Abnar and Zuidema, 2020];
   - the same with the decoder's self-attention included, which adds earlier French words as columns.
6. Choose layers, heads and weights on half of the noun pairs and report the scores on the other half.

**Gate 2.** If one fixed drawing meets L and R, go on. If the link shows only in a different view from the one that makes examples 1 to 4 clean, propose a single toggle and ask. If the model gets the pronoun right but no attention-based drawing shows why, report that plainly, with the causal result from step 4, and ask. Do not select heads per sentence or rescale rows to manufacture the effect.

### Phase 3: the browser

1. Export the model with the attention tensors that the chosen drawing needs as extra outputs, and quantize. Check against PyTorch on all test sentences: identical translations, and attention that agrees closely. Save reference outputs for a parity test, as `model/reference.json` does for the GRU.
2. Vendor the runtime in `lib/` (ONNX Runtime Web or Transformers.js), or write the inference by hand for a Route B model. Check the current documentation for which backends are stable for sequence-to-sequence models; one recent write-up says WASM is the dependable one and WebGPU is not yet [third-party]. The tokenizer has to run in the browser too.
3. Decide where the weights live. GitHub rejects files over 100 MB and the site is served by GitHub Pages. Either shard the weights (as `training/convert_to_webllm.py` does, in 32 MB pieces) or host them on Hugging Face as Demo 5 does. The browser must cache them so that the talk works offline after one visit. Ask Jim which.
4. Add a new backend file beside `seq2seq.js`, with a `translate` that returns the same shape as today (`unknown` becomes an empty list for a subword model). Change `2-translation.html` as little as possible: swap the loader, keep the layout, the colormap, the row-by-row reveal, and `window.demo`. Update its citation line to credit the new model and data. Leave Demo 4.1 on `seq2seq.js`.
5. Measure download size, time to ready, time per sentence, and memory in a real browser, with Demo 5's model loaded at the same time. `prep/webllm-test` is the precedent for headless testing with WebGPU.

### Phase 4: verify and document

1. Take screenshots of all five examples from the real page, alone and inside `index.html`.
2. Re-run criteria P, L and R through the browser code path, not the Python one.
3. Check that Demo 4.1 and the rest of the deck still work.
4. Write `prep/translation-candidates.md` in the style of `prep/webllm-candidates.md`: what was run, on what, with the tables. Update the row for 4.2 in `prep/ai-README.md`, and the references and credits in `README.md`, including the model's licence.

## 7. Choosing sentence 5

Constraints from the audience:

- Both articles visible. A masculine first noun and a feminine second noun give "Le … la …" or "Le … de la …". The other order can produce "du" (de + le), which hides the article. Avoid nouns that begin with a vowel in French (l'animal, l'araignée).
- Each noun has one ordinary French translation, with an unambiguous gender.
- The twin sentences differ by one word or short phrase, and neither has a contraction.

Candidates:

- "The fox ran away from the hen because it was afraid / dangerous." NLLB gives "Le renard s'est enfui de la poule parce qu'il avait peur / parce qu'elle était dangereuse" [measured, 8-bit, greedy]. It works, but a fox fleeing a hen is odd. Look for a natural masculine prey and feminine predator with visible articles, for example zebra and lioness [untested].
- "The dog did not cross the street because it was too tired / too wide" [untested]. This is Google's pair with a noun whose article is visible, and it connects to the slide that precedes the demo.
- "The rabbit passed the turtle because it is fast / slow." Jim's original. It failed on every dedicated translation model tested [measured]. Keep it in the test set; it is the natural target if Route C is chosen.

Whatever is chosen, criterion P applies to the whole family of noun pairs, not to the one sentence shown.

## 8. Questions for Jim (stop and ask)

1. If no existing browser-sized model passes: is a small model that was taught the pattern (Route B) acceptable for the point being made, given that the talk would have to say so?
2. What are the real limits on download size and delay? Is about 1 GB for NLLB tolerable alongside Demo 5's model?
3. If the pronoun link and the clean alignments of examples 1 to 4 need different views, is one toggle acceptable? If the gender travels through the French side, are extra columns for earlier French words acceptable?
4. Where should the weights live: sharded in the repo, or on Hugging Face?
5. Is NLLB's non-commercial licence acceptable, if NLLB is the choice?
6. May `index.html` change in one respect, to preload the translation model as it preloads Demo 5's?

## Appendix A: current model on the regression sentences [measured]

Weights of 0.10 and above, largest first.

```
She buys a new car.     → Elle achète une nouvelle voiture.
  elle: she 0.98 | achète: buys 0.94 | une: a 0.83 | nouvelle: new 0.91 | voiture: car 0.96

She buys a red car.     → Elle achète une voiture rouge.
  elle: she 0.96 | achète: buys 0.93 | une: a 0.85 | voiture: car 0.98 | rouge: red 0.95

He is in the kitchen.   → Il est dans la cuisine.
  il: he 0.93 | est: is 0.47, in 0.28 | dans: in 0.65, kitchen 0.22
  la: kitchen 0.49, the 0.34, in 0.10 | cuisine: kitchen 0.95

I do not eat cheese.    → Je ne mange pas de fromage.
  je: i 0.97 | ne: not 0.64, eat 0.13, i 0.11, do 0.10 | mange: eat 0.88
  pas: not 0.62, . 0.13, eat 0.12 | de: cheese 0.79 | fromage: cheese 0.99
```

On the two candidate patterns for sentence 5 the current model writes "il" for both twins ("…parce qu'il était trop fatigué" and "…parce qu'il était trop large"; "…parce qu'il avait peur" and "…parce qu'il était dangereux"), with the pronoun's weight on "it" (0.63 to 0.82) and less than 0.10 on either noun.

## Appendix B: running the current model without a browser

`seq2seq.js` loads in Node and defines a global `Seq2Seq`. This reproduces the page's numbers exactly (checked against `model/reference.json`: 12 of 12 translations, zero difference in attention).

```js
const fs = require("fs"), P = "demo4-attention/";
require("./" + P + "seq2seq.js");
const m = P + "model/", b = fs.readFileSync(m + "weights.bin");
const tr = new Seq2Seq.Translator(
  JSON.parse(fs.readFileSync(m + "manifest.json")),
  b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength),
  JSON.parse(fs.readFileSync(m + "vocab_en.json")),
  JSON.parse(fs.readFileSync(m + "vocab_fr.json")));
const r = tr.translate("He is in the kitchen.");
console.log(Seq2Seq.detokenizeFr(r.tgtCased), r.att);
```

In a headless browser, the page's hook does the same: `window.demo.go("He is in the kitchen.")`, then read `window.demo.res`.

## Appendix C: details of the earlier measurements

- GRU, pronoun: template "The S passed the O because it is fast/slow", 16 masculine and 10 feminine nouns that the model translates with the right article. With the conjunction held fixed, "slow" raises the preference for "elle" by 0.13 to 0.21 logits in all four gender combinations, including the ones where meaning says it should fall.
- GRU, adjectives: with a noun of the other gender between the subject and the adjective, the adjective agrees with the nearer noun 78 to 100% of the time. The model's habit is recency, for adjectives and pronouns alike.
- GRU, pathway patching: 50 to 60 sentence pairs per template, in both directions (feminine to masculine and back), with attention weights frozen while a pathway is patched. Of the decoder state's 99%, 83 to 91% traces to the French words already written.
- Transformer tests: M2M-100 often dropped or mistranslated a noun (35 and 38 of 94 sentences unscorable), which is why its denominators are small. NLLB had 2 of 94.
- Hardware: all of this ran on one CPU core. The repo's notes say Jim's machine has an RTX 3060 and headless Chrome with WebGPU.

## Appendix D: references

- D. Emelin and R. Sennrich, "Wino-X: Multilingual Winograd Schemas for Commonsense Reasoning and Coreference Resolution," EMNLP 2021. https://aclanthology.org/2021.emnlp-main.670/ (code: https://github.com/demelin/Wino-X; the data is on Hugging Face as `demelin/wino_x`, which the investigation could not reach and you can)
- "Evaluating and Improving the Coreference Capabilities of Machine Translation Models," EACL 2023. https://aclanthology.org/2023.eacl-main.69.pdf
- V. Kocijan et al., "The Defeat of the Winograd Schema Challenge." https://arxiv.org/abs/2201.02387
- J. Uszkoreit, "Transformer: A Novel Neural Network Architecture for Language Understanding," Google Research blog, 31 August 2017. https://research.google/blog/transformer-a-novel-neural-network-architecture-for-language-understanding/
- A. Vaswani et al., "Attention Is All You Need," 2017, Figure 4. https://arxiv.org/abs/1706.03762
- From memory, to verify before use: S. Abnar and W. Zuidema, "Quantifying Attention Flow in Transformers" (2020), for attention rollout; J. Ferrando et al. (2022), for attributing a translation to source words and to earlier target words; E. Voita et al., "Context-Aware Neural Machine Translation Learns Anaphora Resolution" (2018); K. Clark et al., "What Does BERT Look At?" (2019), which reports a head that tracks coreference; S. Garg et al. (2019), on which Transformer layers give the cleanest word alignment.
