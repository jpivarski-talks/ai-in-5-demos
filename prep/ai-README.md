# ai-in-5-demos

Interactive widgets for an introduction to AI: optimization → compression → generalization → attention → few-shot learning. Every page is a 16:9 stage (1600×900, scaled to fit the window or an `<iframe>`). They share one layout: the main view on the left, controls below it, the big readout at the top right, and the history plot at the bottom right.

[`index.html`](index.html) is the talk (below). Each demo page also opens on its own, for working on it; ←/→ step between them. The navigation arrows hide automatically inside an iframe, or with `?embed` in the URL.

There's no build step. Each page is plain HTML and JavaScript. The main library is TensorFlow.js 4.22.0, vendored in `lib/` so the pages work offline (Demo 4.2 also uses ONNX Runtime Web and Demo 5 WebLLM, both in `lib/`). In the talk, the demos that use it share `index.html`'s copy (`common/tf-host.js`, lent to them by `common/tf.js`), which compiles their GPU programs in invisible iframes while the first slides are up, so the first click of **optimize** doesn't freeze; a demo page on its own loads its own copy.

## Running

```bash
python3 -m http.server 8000        # then open http://localhost:8000/ (the talk)
```

or use GitHub Pages (Settings → Pages → deploy from the `main` branch, root folder). Demos 1–3 also work straight from `file://`. Demos 4 and 5 fetch files, so they need a server.


## The talk

[`index.html`](index.html) is the slide deck: a title slide, then a placeholder slide before each demo, each demo as a full, interactive slide, and an empty slide at the end. It uses [reveal.js](https://revealjs.com) 6.0.2, vendored in `lib/reveal/` (MIT license), with `talk.css` matching the demos' look. Start the same server as above and open http://localhost:8000/ (the last demo also needs `./serve-llm.sh`). Comments at the top of `index.html` explain how to write slides: ordinary flowing text, `class="at"` with `left`/`top` in slide pixels for exact placement, `class="fragment"` for step-by-step reveals, and `<aside class="notes">` for speaker notes (press S).

Keys: → / PageDown next, ← / PageUp previous, also while a demo has the keyboard: the demos pass those keys to the deck (in `common/stage.js`), except arrows while you're typing in a text box. Arriving on a demo slide gives it the keyboard, so keys like the space bar work right away. A demo restarts each time you come back to it. Hold R (anywhere but a text box) to see the 1600×900 slide's outline and how many pixels the window is from 16:9, for sizing a window to design in; ? lists reveal.js's own keys.

## The demos

| page | what's on it | controls |
|---|---|---|
| 0.1 `demo0-space/1-ocean-data.html` | 658 Argo floats' sea-surface temperatures on a latitude/longitude map; hover over a float for its temperature, salinity, pressure, place, and date | hover |
| 0.2 `…/2-ocean-model.html` | a smooth model of temperature as a function of (longitude, latitude), TF.js network 2 → 32 → 32 → 1 (tanh), fit by Adam from a random start; the land is painted over it or (**over land**) shows the model's extrapolation | **random model**, **optimize model**, **model** (off at first; **optimize model** turns it on), **over land** |
| 0.3 `…/3-projections.html` | the continents, a 30° grid, identical circles on the globe (Tissot), and the floats, morphed smoothly between projections; **random drift** keeps transforming the map at random (a random walk, low-pass filtered twice), **with folds** it also folds over itself (translucent land: overlaps look darker) | projections, **random drift** (space), **with folds**, **grid**, **circles**, **data** |
| 1.1 `demo1-optimization/1-simulation.html` | frictionless ball on a 15-node slide, timer, bar history | presets, **release** (space); drag nodes by hand |
| 1.2 `…/2-random.html` | random smooth slides (Chebyshev), time computed without animation | **random** (space) |
| 1.3 `…/3-optimize.html` | gradient-free (1+1) evolution strategy on the 15 heights | **randomize**, **optimize** (space; starts from the current slide), **show optimal** (the cycloid) |
| 2.1 `demo2-compression/1-fourier-1d.html` | 8 cosine templates fit to data | **1…8** (or keys 1–8 / space), **new data** |
| 2.2 `…/2-fourier-image.html` | 2D cosine templates (JPEG-style), one frequency level per click; auto-advances after 10, up to 2000 numbers | **add template** (space), **show difference**, **reset** |
| 2.3 `…/3-logistic-1d.html` | 5 logistics with draggable handles (midpoint, right end, 90% point) | **randomize** (the logistics start identical), **optimize** (space), **new data** |
| 2.4 `…/4-adaptive-image.html` | 333 adaptive functions, 1999 numbers (300 rotated Gaussian blobs A·exp(−u²/2a²−v²/2b²), 33 edges A·tanh(s·u)·exp(−v²/2ℓ²)), fit with Adam; the weakest are periodically moved to where the error is largest | **optimize** (space), **show difference**, **reset** |
| 3.0a `demo3-generalization/0a-sawtooth-wide.html` | one hidden layer of soft ReLUs fit to a triangle wave of 32 straight segments (with a little fixed noise): it needs about one node per corner (32 fit; fewer skip teeth). Optimized by Levenberg–Marquardt with the output layer solved exactly (Adam stalls on this), moving an unneeded node to where the error is largest when progress stalls; **asymmetric** fits too (32 nodes still suffice) | **new start**, **optimize** (space), number of **nodes**, **asymmetric** |
| 3.0b `…/0b-sawtooth-deep.html` | the same data, two soft ReLUs per layer: each layer can fold its input in half, so 5 layers (31 parameters) make 2⁵ = 32 segments. Starts near that solution, each fold nudged by ~1% (from farther away, no optimizer finds it); **asymmetric** makes the teeth unequal by fixed random amounts (a few full height, a few small, the rest medium, corners moved sideways; `asymSeed` in `sawtooth-page.js`), which 5 layers can't fit | **new start**, **optimize** (space), number of **layers** (1–6; the diagram has room for 6, so changing it only moves the output box), **asymmetric** |
| 3.1 `demo3-generalization/1-overfit.html` | 1 hidden layer × 1000 neurons overfitting noisy XOR; loss on this data vs new data | **resample data**, **reset model**, **optimize** |
| 3.2 `…/2-circle.html` | 2 → 3 → 1 network with live weights; the fit and the hidden layer's 3D space (drag to rotate), larger and centered, with the network below; no loss plot (the original talk's version, with the loss, is `2-circle-v1.html`) | **new data**, **random model**, **optimize model** |
| 3.3 `…/3-spirals.html` | the gist's 2 → 100 → 2 → 3 network; the fit and the warped (u, v) space of the 2D layer, larger and centered, with the network below; no loss plot (the original talk's version is `3-spirals-v1.html`) | **new data**, **random model**, **optimize model** |
| 3.4 `demo3-generalization/4-snowflake.html` | a paper snowflake (cuts in the 1/8 wedge, unfolded by the square's 8 symmetries), fit by two one-hidden-layer networks of 14 nodes: on the left directly from (x, y), on the right from the paper folded three times (a fixed transformation). Click the right square to fold the paper (the fit in the 1/8 wedge) or unfold it (the same fit on the whole paper, with the snowflake's symmetries); it starts unfolded | **new data**, **random model**, **optimize model**; click the right square |
| 4.1 `demo4-attention/1-embedding.html` | type a word + Enter: its 100-d vector and the nearest words around it. Each word's distance from the center is its dissimilarity (1 − cosine similarity, minus the nearest word's) and the angles come from radius-constrained multidimensional scaling, so the plot is a crop of the whole vocabulary laid out that way, zoomed to about 40 readable words. Or type a sum/difference such as *king − man + woman*: the words' vectors are added (`-` or `−` subtracts) and the plot is centered on the result | text field |
| 4.2 `…/2-translation.html` | type an English sentence + Enter: French translation (OPUS-MT tc-big, a Transformer) and its attention matrix ("hot" colormap): how much the model looked at each English word while writing each French word, directly or through a French word it had already written. *The horse did not cross the road because it was too tired / closed* gives *il* / *elle*, and the pronoun's row lights up *horse* / *road* | text field |
| 4.3 `demo4-attention/3-verb-classes.html` | four verb microclasses (pure contact, contact through motion, change of state by contact and motion, pure change of state) in four sentence frames: blue grammatical, orange not; clicking anywhere in a column swaps in another member of its class (from VerbNet), and the pattern stays the same | click a column (space: all four) |
| 5 `demo5-few-shot/1-complete.html` | base LLM completes the text box (completion in blue); starts empty, temperature 1 | presets (they only fill in the text box; **verbatim** also highlights, in yellow, where the completion differs from the book, until you type in the box or pick another preset), **complete** (Ctrl/⌘-Enter; runs until **stop** unless max tokens is set in ⚙), temperature, ⚙ settings |

The talk's Demo 4.2 sentences: *She buys a young horse.* · *She buys a fast horse.* · *He is in the kitchen.* · *I do not eat cheese.* · *The horse did not cross the road because it was too tired.* / *…because it was closed.* Other good ones: *My older sister bought a beautiful blue car yesterday.* · *The white car is new.* · *He has a red bicycle and a black car.* · *The old man reads a book.* · *The horse did not cross the road because it was too tired.* / *…because it was closed.* (also *fox*/*road*, *rabbit*/*river*, *wolf*/*river*: keep a masculine animal and a feminine path, and avoid *dog*/*street* and *cat*/*street*)

## Demo 4's translators

**Demo 4.2** runs [OPUS-MT tc-big en→fr](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-fr) (Helsinki-NLP, 233M parameters, CC-BY 4.0), a Transformer, so attention is the only connection between words and the matrix can be a faithful picture. It's quantized to 8 bits and exported to ONNX with every attention weight as an output (`prep/winograd/export_onnx.py`), hosted at [jpivarski/opus-mt-tc-big-en-fr-attention-onnx](https://huggingface.co/jpivarski/opus-mt-tc-big-en-fr-attention-onnx), and run by [ONNX Runtime Web](https://onnxruntime.ai) 1.31.1 (WASM, vendored in `lib/onnxruntime-web/`, MIT) through `demo4-attention/transformer-mt.js`.
- **Download:** 343 MB the first time; the browser keeps it (Cache API) after that. In the talk, `common/translator-host.js` (loaded by `index.html`) starts loading it 3 s after the deck opens, and the slide borrows it, as Demo 5 borrows its model. On its own, the page loads it itself.
- **Speed and memory:** 0.5–0.6 s per sentence in Chrome on Linux (single-threaded WASM), the same with Demo 5's model loaded. It adds about 0.7–0.9 GB to the browser's memory; on the 13-inch M2 MacBook Pro (8 GB), the deck runs smoothly with both models loaded. Type *did not*, not *didn't*: the contraction makes the "closed" twin come out wrong.
- **The matrix** is one fixed rule for every sentence: the cross-attention of the word-aligning heads (decoder layer 4, heads 10, 8, 0), plus the path through the French words already written, through the decoder's coreference head (layer 5, head 13), the head through which a pronoun gets its gender from its noun. `prep/translation-candidates.md` has the tests behind the choice of model and rule (and the causal evidence that this is the path the model uses), and the limits: the model gets *tired/closed* right on 28 of 32 noun pairs in the browser (the drawing is reliable when the animal is masculine and the path feminine, as in the demo sentence), but no browser-sized model gets *The rabbit passed the turtle because it is fast/slow*.
- **Tests:** `prep/webllm-test/translation-test.mjs` checks the page against Python (`prep/translation-test/reference_int8.json`) in headless Chrome; `prep/winograd/score_browser.py` scores its output.

**Demo 4.1** still uses the earlier model below, for its word vectors. There was no off-the-shelf English→French model with exactly one attention head, so `training/train_translator.py` trains one. It's the architecture of Bahdanau, Cho & Bengio (2014), [arXiv:1409.0473](https://arxiv.org/abs/1409.0473):
- a bidirectional GRU encoder;
- a GRU decoder;
- **one** additive attention between them.

Tokens are whole words. The English embedding (100-d) starts from GloVe and is fine-tuned. The model has 8.4M parameters and took 15 minutes to train on an RTX 3060. Its float16 weights (`demo4-attention/model/`, 17 MB) run in the browser in plain JavaScript (`demo4-attention/seq2seq.js`), so no Python server is needed. The JS output matches PyTorch's on the reference sentences (`model/reference.json`).

To retrain, put the data in `training/data/` and run the script with Python ≥ 3.10, `torch` 2.13, and `numpy` 2.5:
- `fra-eng/fra.txt`, from <https://www.manythings.org/anki/fra-eng.zip>;
- `glove.6B.100d.txt`, from `glove.6B.zip` at <https://nlp.stanford.edu/projects/glove/> (mirrored at <https://huggingface.co/stanfordnlp/glove>).

## Demo 5's base model

**The model now runs in the browser.** Demo 5 runs **Llama-3.2-3B base** in the browser with [WebLLM](https://github.com/mlc-ai/web-llm) 0.2.89, vendored in `lib/web-llm/` along with WebLLM's prebuilt GPU libraries for Llama-3.2-3B-Instruct, which have the same architecture as the base model. No server is needed.

- **The weights:** `training/convert_to_webllm.py` converted them, and they're hosted at [jpivarski/Llama-3.2-3B-base-q4f16_1-MLC](https://huggingface.co/jpivarski/Llama-3.2-3B-base-q4f16_1-MLC) for browsers with WebGPU's 16-bit floats (`shader-f16`) and at [jpivarski/Llama-3.2-3B-base-q4f32_1-MLC](https://huggingface.co/jpivarski/Llama-3.2-3B-base-q4f32_1-MLC) otherwise.
- **Download:** 1.7 GB the first time; the browser keeps it after that.
- **Loading during the talk:** `index.html` loads `common/llm-host.js`, which starts the download and GPU setup in a worker (`common/llm-worker.js`) a second after the deck opens. The few-shot slide's iframe borrows that engine, so it's ready long before the slide. Hold R to see its status ("language model: loading 37%" or "ready") next to the window size. On its own, `demo5-few-shot/1-complete.html` loads the model itself.
- **The start-of-text token:** WebLLM's raw completions leave it out, so the page adds `<|begin_of_text|>` in front of the text box's contents before sending them; the text box itself is unchanged.
- **Settings:** the ⚙ dialog's endpoint field is blank by default, meaning the model runs in the browser. Set it to an OpenAI-compatible server (e.g. `./serve-llm.sh`, below) to use that instead.
- **Without WebGPU** (e.g. Chrome on Linux, where it's off by default), the page falls back to `http://localhost:8080`, so `./serve-llm.sh` works there with no settings. Turning WebGPU on in Chrome on Linux doesn't help in the deck: on an NVIDIA GPU, Chrome either loses the model's GPU device at the first completion or, with ANGLE on Vulkan, can't run the TF.js demos' WebGL. The page on its own works with `--enable-unsafe-webgpu --enable-features=Vulkan --use-angle=vulkan`.
- **Measured on a 13-inch M2 MacBook Pro with 8 GB** (`prep/webllm-test/results-mac/summary.md`): q4f16_1 loads in 52 s the first time (download) and 3.4 s from the cache, writes 12 tokens/s, and matches the Linux q4f32 scores. Memory is tight but sufficient (free memory down to 15%).
- **Tests:** `prep/webllm-candidates.md` compares small base models; `prep/webllm-test/` has the test kit and results.

The rest of this section describes the earlier llama-server setup, which still works through ⚙.

`./serve-llm.sh` now starts **Llama-2-13B** base by default (TheBloke's Q4_K_M GGUF, about 9 GB of memory): its training data is from before ChatGPT, so its completions show no chatbot habits. The presets (few-shot, cloze, verbatim, ingredients, category, emotion, letter count) were chosen from `prep/few-shot-candidates.md`, which has the tests behind them. The rest of this section describes the earlier Qwen3-8B setup and its presets.

OpenRouter currently lists no base (pre-trained only) model with a live provider. Instead, the page talks to any OpenAI-compatible `/v1/completions` endpoint, by default llama.cpp on the presenting laptop:

```bash
brew install llama.cpp
./serve-llm.sh          # Qwen3-8B-Base, Q4_K_M (≈5 GB download the first time); same as `qwen`
./serve-llm.sh llama    # Llama-3.1-8B (base), Q4_K_M (≈5 GB)
./serve-llm.sh big      # Qwen3-30B-A3B-Base, Q4_K_M (≈18 GB; needs ≥ 32 GB RAM)
```

The measurements in this paragraph are for Qwen3-8B-Base (the default); Llama-3.1-8B hasn't been tested on the presets yet. All seven presets complete correctly with Qwen3-8B-Base at temperature 0; *bicycles* reasons step by step for a few lines before reaching 8 wheels. A preset only fills in the text box, so completing it behaves exactly as if it had been typed: same temperature, same max tokens. With max tokens blank (the default) the model keeps writing until you press **stop**, and after answering it usually invents more examples of its own. The default is temperature 0.5. The temperature box is the only thing that controls randomness: the page turns off llama.cpp's built-in trimming of unlikely words (top-k 40, top-p 0.95, min-p 0.05), which otherwise mutes high temperatures. So temperature 2 really is gibberish, and temperature 1 is plain sampling from the model. At temperature 0.5, *capitals*, both translations, and *syllogisms* were right 8 times out of 8, and *bicycles* 6 of 8. *text → data* was right only 3 of 8 times (it often says Lima, where Diego was born, instead of Montreal), and *made-up language* 2 of 8 (it invents new words). Type 0 in the temperature box (next to **complete**) for those two. Their answers are *lives in=Montreal* and *Kina pim nam sula tal.* Left running, completions start repeating themselves: badly at temperature 0, noticeably at 0.5 after several hundred words, hardly at all at 1. That was tested with the same GGUF file and llama.cpp b12017 on Linux, not yet on a Mac. The ⚙ button changes the endpoint, model name, API key, and maximum tokens. These are stored only in the browser's localStorage. If a base model reappears on OpenRouter, set the endpoint to `https://openrouter.ai/api`, the model name, and your key.

Use Chrome. A page served from GitHub Pages (https) may call `http://localhost:8080`, but Chrome asks once for permission to reach the local network. Serving the pages locally (above) avoids that.

## Credits

- Demo 0 data: Argo float data and metadata from the Global Data Assembly Centre (Argo GDAC), [SEANOE, doi:10.17882/42182](https://doi.org/10.17882/42182), via Ifremer's ERDDAP server; land outlines from [Natural Earth](https://www.naturalearthdata.com) (public domain). `demo0-space/make-data.py` (Python standard library only) downloads both and writes `argo.js` and `world.js`. Projections follow J. P. Snyder, *Map Projections: A Working Manual* (USGS Professional Paper 1395, 1987).
- Demo 4.3 verb classes: Gropen, Pinker, Hollander, Goldberg & Wilson, *Language* 65 (1989); B. Levin, *English Verb Classes and Alternations* (1993); [VerbNet](https://verbs.colorado.edu/verbnet/) classes touch-20, hit-18.1, cut-21.1, break-45.1 (verbs in `prep/verb_microclass_sentences.csv`).
- Demo 2 image: Preston Foster in *Kansas City Confidential* (1952), public domain, [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Preston_Foster_in_Kansas_City_Confidential.jpg). Cropped, greyscale, 128×128.
- Demo 4.2 model: [OPUS-MT tc-big en-fr](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-fr), J. Tiedemann & S. Thottingal, *OPUS-MT — Building open translation services for the World* (EAMT 2020), CC-BY 4.0; converted (not retrained) at [jpivarski/opus-mt-tc-big-en-fr-attention-onnx](https://huggingface.co/jpivarski/opus-mt-tc-big-en-fr-attention-onnx). Run by [ONNX Runtime Web](https://github.com/microsoft/onnxruntime), MIT (`lib/onnxruntime-web/LICENSE`).
- Demo 4.1 training data: [Tatoeba](https://tatoeba.org) sentence pairs via [manythings.org/anki](https://www.manythings.org/anki/), CC-BY 2.0 (France). The word vectors are [GloVe](https://nlp.stanford.edu/projects/glove/) (Pennington, Socher & Manning 2014), Public Domain Dedication and License.
- Demo 3.3 follows [this notebook](https://gist.github.com/jpivarski/f99371614ecaa48ace90a6025d430247), adapted from [Atcold/pytorch-Deep-Learning](https://github.com/Atcold/pytorch-Deep-Learning). The colors follow the [TensorFlow Playground](https://playground.tensorflow.org).
- Demo 5 in the browser: **Built with Llama.** [Llama 3.2](https://huggingface.co/meta-llama/Llama-3.2-3B) is licensed under the Llama 3.2 Community License, Copyright © Meta Platforms, Inc. All Rights Reserved; see the license and Acceptable Use Policy in the [converted model's repository](https://huggingface.co/jpivarski/Llama-3.2-3B-base-q4f16_1-MLC). [WebLLM](https://github.com/mlc-ai/web-llm) is Apache 2.0 (`lib/web-llm/LICENSE`).
- Demo 5 models with llama-server: [Llama 3.1 8B](https://huggingface.co/meta-llama/Llama-3.1-8B) base model (Llama 3.1 Community License) and [Qwen3](https://huggingface.co/Qwen/Qwen3-8B-Base) base models (Apache 2.0), GGUF conversions by [mradermacher](https://huggingface.co/mradermacher).
