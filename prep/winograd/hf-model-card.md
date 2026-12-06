---
license: cc-by-4.0
language:
- en
- fr
base_model: Helsinki-NLP/opus-mt-tc-big-en-fr
pipeline_tag: translation
tags:
- onnx
- attention
- marian
---

# OPUS-MT tc-big en→fr, ONNX with attention outputs

This is [Helsinki-NLP/opus-mt-tc-big-en-fr](https://huggingface.co/Helsinki-NLP/opus-mt-tc-big-en-fr) (Jörg Tiedemann and the Language Technology Research Group at the University of Helsinki, CC-BY 4.0), exported to two ONNX graphs whose outputs include every attention weight. It runs in a web browser with ONNX Runtime Web for the English→French attention demo (Demo 4.2) in [ai-in-5-demos](https://github.com/jpivarski-talks/ai-in-5-demos). The weights are the original model's, quantized to 8-bit integers (ONNX Runtime's dynamic quantization of MatMul and Gather). They have not been fine-tuned or otherwise changed.

| file | contents |
|---|---|
| `encoder_int8.onnx` (144 MB) | `input_ids` [1, S] → `cross_k`, `cross_v` [6, 16, S, 64]: the encoder, and each decoder layer's cross-attention keys and values |
| `decoder_int8.onnx` (198 MB) | one decoding step with a key/value cache: `token` [1], `position` [1], `past_k`, `past_v` [6, 16, t, 64], `cross_k`, `cross_v` → `logits` [53017], `new_k`, `new_v` [6, 16, t+1, 64], `cross_att` [6, 16, S] (the step's cross-attention, every layer and head), `self_att` [6, 16, t+1] (its decoder self-attention) |
| `tokenizer.json` | the source SentencePiece model's pieces and scores (unigram), and the shared vocabulary |

Decoding starts with token 53016 (`<pad>`) at position 0. Each step feeds the previous output token at the next position, and greedy decoding stops at `</s>` (43311), with `<pad>` never chosen. `prep/winograd/export_onnx.py` in the repository made these files. `prep/winograd/verify_onnx.py` checks them: the float32 export gives the same greedy translations as Hugging Face Transformers on 200 of 200 test sentences, with identical attention weights. The int8 version gives the same translations on 161 of 200; most of the differences are tense (*traversa* vs *traversait*).

## Citation

J. Tiedemann and S. Thottingal, "OPUS-MT — Building open translation services for the World," EAMT 2020. J. Tiedemann, "The Tatoeba Translation Challenge — Realistic Data Sets for Low Resource and Multilingual MT," WMT 2020.
