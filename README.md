# ai-in-5-demos

Presentation video (1.5 hours): https://youtu.be/0jdn4yg7P7M?si=kbrD5vpyh5Fuv_DY

## YouTube description

This presentation is about how chatbots like ChatGPT and Claude are built, assuming no background. The story starts at the beginning with data and curve-fitting, builds up to neural networks, then focuses on language modeling with word embeddings and attention, to arrive at the surprising discovery of few-shot learning. It is a mathematical approach, but no math is required: the functionality is shown using interactive demos, rather than formulas.

You can run the demos yourself at https://jpivarski-talks.github.io/ai-in-5-demos/ That's a good way to learn!

Only one of the demos, few-shot learning, requires extra software, which can be installed and run like this:
  1. Install llama.cpp: https://github.com/ggml-org/llama.cpp
  2. Start the server with Llama-2-13B base, file llama-2-13b.Q4_K_M.gguf from https://huggingface.co/TheBloke/Llama-2-13B-GGUF (~9 GB, downloaded on the first run): llama-server --hf-repo TheBloke/Llama-2-13B-GGUF --hf-file llama-2-13b.Q4_K_M.gguf --port 8080 --ctx-size 4096 --context-shift
  3. After pressing "Complete" on https://jpivarski-talks.github.io/ai-in-5-demos/#/few-shot, allow it to access your local LLM on port 8080.

The argument has three main parts:
  1. How to find hidden geometric patterns in spatial data: data as points in space, models as fitted functions, coordinate transformations, and neural networks as searches for patterns of patterns (of patterns…).
  2. How to turn linguistic meaning into geometry: word embeddings, word arithmetic, attention matrices, and the deep syntactic patterns in natural language that point to world-modeling.
  3. How to build systems that talk using linguistic patterns learned from millions of humans: base LLMs and few-shot learning, instruction tuning and chatbots, tools, reasoning, and agents.

Jim Pivarski, University of Chicago, Data Science Institute

```
CHAPTERS
0:00 Introduction
2:07 The storyline: an outline of the talk
4:40 1. Data can be represented as points in space
6:52 Demo: ocean temperatures as points in space
7:59 2. Models are smooth functions over space, fitted to match the training data
9:48 Demo: fitting a model to ocean temperatures
11:27 3. Space can be transformed to different coordinate systems, taking the data with it
12:25 Demo: map projections
14:45 4. A neural network is a model that discovers patterns of patterns in space
16:46 Why "neural"? Artificial vs. real neurons
22:17 Layers: chaining artificial neurons
23:28 Why layers? Symmetry and folding space
26:52 Demo: a network learns to fold space (2D → 3D)
30:04 Demo: unwinding a spiral
33:25 Deep learning is a search for symmetries
34:34 5. Meanings of words can be represented as points in space
36:32 Demo: word embeddings (big, mouse, Monday, strawberry)
39:59 Demo: word arithmetic (king − man + woman ≈ queen)
42:26 6. Relationships between words can be encoded in an attention matrix
45:25 Context windows
46:26 Demo: attention in English → French translation
50:49 7. Natural language has syntax patterns that point to world-modeling
52:07 Verb microclasses: touch, hit, cut, break
58:22 8. Training on large enough bodies of text yields problem-solving capabilities
1:01:53 Demo: autocomplete with a base LLM
1:04:21 Few-shot learning: asking about Alice in Wonderland
1:07:21 Memorized text (and copyright)
1:08:48 Few-shot learning as a general-purpose problem solver
1:10:50 Chain of reasoning: word problems
1:13:05 Where it fails: counting letters
1:15:07 An LLM is like a book you can query
1:16:35 9. Modern chatbots refine this capability and reshape it into Q&A format
1:18:42 A chatbot is an LLM plus a transcript
1:21:03 Tools: web search vs. hallucination
1:22:39 Demo: A Tale of Two Cities, with and without web search
1:24:49 Reasoning: notes to its future self
1:26:19 Demo: a 26-word alphabetical Snow White story
1:29:08 10. Agents are conventional systems built around this free-text problem-solving unit
1:30:37 Two fronts: refining LLMs and building around them
1:32:17 Conclusion
```

REFERENCES AND DATA SOURCES
* Ocean temperature data: Argo Global Data Assembly Centre (SEANOE).
* J. Pennington, R. Socher, C. D. Manning, "GloVe: Global Vectors for Word Representation" (2014).
* T. Mikolov, W. Yih, G. Zweig, "Linguistic Regularities in Continuous Space Word Representations" (2013).
* Folding and spiral demos adapted from C. Olah, "Neural Networks, Manifolds, and Topology" (2014).
* A. Vaswani et al., "Attention Is All You Need" (2017).
* D. Bahdanau, K. Cho, Y. Bengio, "Neural Machine Translation by Jointly Learning to Align and Translate" (2014).
* Translation training sentences: Tatoeba.org, CC-BY 2.0 FR.
* J. Gropen, S. Pinker, M. Hollander, R. Goldberg, R. Wilson, "The learnability and acquisition of the dative alternation in English," Language 65 (1989).
* B. Levin, "English Verb Classes and Alternations" (1993); VerbNet classes touch-20, hit-18.1, cut-21.1, break-45.1.
* T. B. Brown et al., "Language Models are Few-Shot Learners" (2020).

## Credits for the few-shot demo

The few-shot demo runs Llama-3.2-3B base in the browser with [WebLLM](https://github.com/mlc-ai/web-llm) (Apache 2.0), from [jpivarski/Llama-3.2-3B-base-q4f16_1-MLC](https://huggingface.co/jpivarski/Llama-3.2-3B-base-q4f16_1-MLC) (or [its 32-bit version](https://huggingface.co/jpivarski/Llama-3.2-3B-base-q4f32_1-MLC) on GPUs without 16-bit WebGPU).

**Built with Llama.** Llama 3.2 is licensed under the Llama 3.2 Community License, Copyright © Meta Platforms, Inc. All Rights Reserved.

## Credits for the translation demo

Since the recording, the translation demo runs [OPUS-MT tc-big en-fr](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-fr) (J. Tiedemann & S. Thottingal, "OPUS-MT — Building open translation services for the World," EAMT 2020; licensed CC-BY 4.0), converted to ONNX at [jpivarski/opus-mt-tc-big-en-fr-attention-onnx](https://huggingface.co/jpivarski/opus-mt-tc-big-en-fr-attention-onnx), in the browser with [ONNX Runtime Web](https://github.com/microsoft/onnxruntime) (MIT).
