"""
Convert Llama-3.2-3B (the base model, not Instruct) to WebLLM's 4-bit format, as a folder ready to
upload to Hugging Face, for Demo 5 (demo5-few-shot/1-complete.html).

WebLLM has no prebuilt Llama-3.2 base model, but its prebuilt GPU library for Llama-3.2-3B-Instruct
runs any weights of the same architecture (lib/web-llm/Llama-3.2-3B-Instruct-*.wasm). This script
produces those weights in plain numpy, following MLC LLM's group quantization
(mlc_llm/quantization/group_quantization.py: int4 in groups of 32, eight to a uint32, NK layout);
the TVM-based `mlc_llm convert_weight` crashed on this machine. Checked against MLC's own build of
Llama-3.2-1B-Instruct: the scales are identical and the 4-bit weights differ by one step in about
0.05% (q4f16_1) and 0.15% (q4f32_1) of cases, at rounding boundaries.

    python3 convert_to_webllm.py SRC_DIR OUT_DIR q4f16_1|q4f32_1 LICENSE_DIR

SRC_DIR      a Hugging Face checkpoint (safetensors + config.json + tokenizer files), e.g. a
             download of unsloth/Llama-3.2-3B (an ungated copy of meta-llama/Llama-3.2-3B)
OUT_DIR      becomes the Hugging Face repository's contents
LICENSE_DIR  holds LICENSE and USE_POLICY.md from github.com/meta-llama/llama-models
             (models/llama3_2/), which the Llama 3.2 Community License requires to go along

Only numpy is needed (no torch, no safetensors package).
"""

import hashlib
import json
import os
import shutil
import sys

import numpy as np

SHARD_BYTES = 32 << 20   # WebLLM downloads and caches one shard at a time


# ------------------------------------------------------------------------- reading the checkpoint
def index(src):
    """tensor name -> (file, header entry) for every .safetensors file in src"""
    idx = {}
    for f in sorted(os.listdir(src)):
        if f.endswith(".safetensors"):
            with open(os.path.join(src, f), "rb") as fh:
                n = int.from_bytes(fh.read(8), "little")
                hdr = json.loads(fh.read(n))
            for k, v in hdr.items():
                if k != "__metadata__":
                    idx[k] = (f, n, v)
    return idx


def get(src, idx, name):
    """one tensor as float32 (numpy has no bfloat16, so read the raw bytes)"""
    f, n, info = idx[name]
    with open(os.path.join(src, f), "rb") as fh:
        fh.seek(8 + n + info["data_offsets"][0])
        raw = fh.read(info["data_offsets"][1] - info["data_offsets"][0])
    if info["dtype"] == "BF16":
        a = (np.frombuffer(raw, dtype=np.uint16).astype(np.uint32) << 16).view(np.float32)
    elif info["dtype"] == "F16":
        a = np.frombuffer(raw, dtype=np.float16).astype(np.float32)
    elif info["dtype"] == "F32":
        a = np.frombuffer(raw, dtype=np.float32).copy()
    else:
        raise ValueError(info["dtype"])
    return a.reshape(info["shape"])


# ------------------------------------------------------------------------- quantization
def quantize(w, model_dtype):
    """w [N, K] -> (q_weight uint32 [N, K/8], q_scale [N, K/32]), as MLC's GroupQuantize on axis 1:
    scale = max|w| / 7 per group of 32, q = round(w / scale + 7) in 0..14, eight 4-bit q per uint32.
    TVM computes x / 7 as x * (1/7) and w / scale as w * (1/scale), so this does too."""
    N, K = w.shape
    if model_dtype == "float16":
        f16 = np.float16
        wg = w.astype(f16).reshape(N, K // 32, 32)
        scale = (np.abs(wg).max(axis=2) * f16(1 / 7)).astype(f16)
        with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
            x = ((wg * (f16(1) / scale)[:, :, None]).astype(f16) + f16(7)).astype(f16).astype(np.float32)
    else:
        wg = w.reshape(N, K // 32, 32)
        scale = (np.abs(wg).max(axis=2) / np.float32(7)).astype(np.float32)
        with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
            x = wg * (np.float32(1) / scale)[:, :, None] + np.float32(7)
    q = np.nan_to_num(np.clip(np.floor(x + np.float32(0.5)), 0, 14), nan=7).astype(np.uint32)
    q = q.reshape(N, K // 8, 8)
    packed = np.zeros((N, K // 8), dtype=np.uint32)
    for j in range(8):
        packed |= q[:, :, j] << np.uint32(4 * j)
    return packed, scale


def float_bytes(a, model_dtype):
    """unquantized tensors (and scales): float16 as is; float32 stored as bfloat16 (WebLLM's
    "f32-to-bf16" format), rounded to nearest even, as MLC does"""
    if model_dtype == "float16":
        return np.ascontiguousarray(a, dtype=np.float16).tobytes()
    u = np.ascontiguousarray(a, dtype=np.float32).view(np.uint32)
    return ((u + np.uint32(0x7FFF) + ((u >> 16) & 1)) >> 16).astype(np.uint16).tobytes()


# ------------------------------------------------------------------------- the model's tensors
def tensors(src, cfg):
    """(MLC name, float32 array, quantize?) in MLC's naming, with q/k/v and gate/up fused"""
    idx = index(src)
    g = lambda n: get(src, idx, n)
    yield "model.embed_tokens", g("model.embed_tokens.weight"), True
    for i in range(cfg["num_hidden_layers"]):
        p = f"model.layers.{i}."
        yield p + "input_layernorm.weight", g(p + "input_layernorm.weight"), False
        yield p + "post_attention_layernorm.weight", g(p + "post_attention_layernorm.weight"), False
        yield p + "self_attn.qkv_proj", np.concatenate([g(p + f"self_attn.{x}_proj.weight") for x in "qkv"]), True
        yield p + "self_attn.o_proj", g(p + "self_attn.o_proj.weight"), True
        yield p + "mlp.gate_up_proj", np.concatenate([g(p + "mlp.gate_proj.weight"), g(p + "mlp.up_proj.weight")]), True
        yield p + "mlp.down_proj", g(p + "mlp.down_proj.weight"), True
    yield "model.norm.weight", g("model.norm.weight"), False
    if not cfg.get("tie_word_embeddings", False):
        yield "lm_head", g("lm_head.weight"), True


def write_weights(src, out, cfg, model_dtype):
    dt = "float16" if model_dtype == "float16" else "float32"
    records, cur, buf, shard, total, logical, nparams = [], [], [], 0, 0, 0, 0

    def flush():
        nonlocal cur, buf, shard
        if cur:
            data = b"".join(buf)
            name = f"params_shard_{shard}.bin"
            with open(os.path.join(out, name), "wb") as fh:
                fh.write(data)
            records.append({"dataPath": name, "format": "raw-shard", "nbytes": len(data),
                            "records": cur, "md5sum": hashlib.md5(data).hexdigest()})
            cur, buf, shard = [], [], shard + 1

    def add(name, data, shape, dtype, nlogical):
        nonlocal total, logical
        if buf and sum(map(len, buf)) + len(data) > SHARD_BYTES:
            flush()
        # every tensor's format label is "f32-to-bf16", as in MLC's own builds; WebLLM converts
        # only float32 tensors from it (float16 and uint32 are copied as they are)
        cur.append({"name": name, "shape": list(shape), "dtype": dtype, "format": "f32-to-bf16",
                    "nbytes": len(data), "byteOffset": sum(map(len, buf))})
        buf.append(data)
        total += len(data)
        logical += nlogical

    for name, w, q in tensors(src, cfg):
        nparams += w.size
        if q:
            qw, qs = quantize(w, model_dtype)
            add(name + ".q_weight", qw.tobytes(), qw.shape, "uint32", qw.nbytes)
            add(name + ".q_scale", float_bytes(qs, model_dtype), qs.shape, dt, qs.size * (2 if dt == "float16" else 4))
        else:
            add(name, float_bytes(w, model_dtype), w.shape, dt, w.size * (2 if dt == "float16" else 4))
        print("  ", name, flush=True) if "layers" not in name else None
    flush()
    meta = {"ParamSize": sum(len(r["records"]) for r in records), "ParamBytes": float(logical),
            "BitsPerParam": logical * 8 / nparams}
    with open(os.path.join(out, "tensor-cache.json"), "w") as fh:
        json.dump({"metadata": meta, "records": records}, fh)
    return total


# ------------------------------------------------------------------------- configuration
def chat_config(cfg, quant):
    """mlc-chat-config.json, as `mlc_llm gen_config --conv-template LM --context-window-size 4096
    --prefill-chunk-size 1024` writes it, except that the end-of-text token stops generation
    (WebLLM's raw completions ignore the template's start and stop tokens otherwise) and the
    sampling defaults are neutral (the demo always sets its own)."""
    model_config = {k: cfg[k] for k in ("hidden_size", "intermediate_size", "num_attention_heads",
                                        "num_hidden_layers", "rms_norm_eps", "vocab_size",
                                        "tie_word_embeddings", "rope_scaling", "num_key_value_heads", "head_dim")}
    model_config.update({"position_embedding_base": cfg["rope_theta"], "context_window_size": 4096,
                         "prefill_chunk_size": 1024, "tensor_parallel_shards": 1,
                         "pipeline_parallel_stages": 1, "max_batch_size": 128, "disaggregation": False})
    return {
        "version": "0.1.0", "model_type": "llama", "quantization": quant, "model_config": model_config,
        "vocab_size": cfg["vocab_size"], "context_window_size": 4096, "sliding_window_size": -1,
        "prefill_chunk_size": 1024, "attention_sink_size": -1, "tensor_parallel_shards": 1,
        "pipeline_parallel_stages": 1, "active_vocab_size": cfg["vocab_size"],
        "temperature": 1.0, "presence_penalty": 0.0, "frequency_penalty": 0.0,
        "repetition_penalty": 1.0, "top_p": 1.0,
        "tokenizer_files": ["tokenizer.json", "tokenizer_config.json"],
        "tokenizer_info": {"token_postproc_method": "byte_level", "prepend_space_in_encode": False,
                           "strip_space_in_decode": False},
        "conv_template": {
            "name": "LM", "system_template": "{system_message}", "system_message": "",
            "system_prefix_token_ids": [cfg["bos_token_id"]], "add_role_after_system_message": True,
            "roles": {"user": "", "assistant": ""},
            "role_templates": {"user": "{user_message}", "assistant": "{assistant_message}", "tool": "{tool_message}"},
            "messages": [], "seps": [""], "role_content_sep": "", "role_empty_sep": "",
            "stop_str": [], "stop_token_ids": [cfg["eos_token_id"]], "strip_reasoning_in_history": False,
            "function_string": "", "use_function_calling": False,
        },
        "pad_token_id": cfg.get("pad_token_id", 0), "bos_token_id": cfg["bos_token_id"],
        "eos_token_id": cfg["eos_token_id"], "model_task": "chat", "embedding_metadata": None,
    }


NOTICE = "Llama 3.2 is licensed under the Llama 3.2 Community License, Copyright © Meta Platforms, Inc. All Rights Reserved.\n"

CARD = """---
license: llama3.2
license_name: llama3.2
license_link: LICENSE
base_model: meta-llama/Llama-3.2-3B
library_name: mlc-llm
tags:
  - mlc-llm
  - web-llm
  - llama
  - base-model
---

# {name}

**Built with Llama.**

[Llama-3.2-3B](https://huggingface.co/meta-llama/Llama-3.2-3B), the *base* model (pretrained only,
not instruction-tuned), converted to [MLC](https://llm.mlc.ai) format with {quant} quantization
(4-bit weights in groups of 32, {arith} arithmetic) so that it runs in a web browser with
[WebLLM](https://github.com/mlc-ai/web-llm). {which}

It was made for the few-shot demo of the talk *How Chatbots Work*
(<https://github.com/jpivarski-talks/ai-in-5-demos>), where a base model completes text:
it continues documents and follows patterns from examples, but it does not answer questions or
follow instructions the way a chatbot does.

## Use with WebLLM

There is no prebuilt WebLLM model library for the base model, but the one for Llama-3.2-3B-Instruct
has the same architecture and runs these weights:

```js
const appConfig = {{ model_list: [{{
  model: "https://huggingface.co/jpivarski/{name}",
  model_id: "{name}",
  model_lib: "https://raw.githubusercontent.com/mlc-ai/binary-mlc-llm-libs/main/web-llm-models/v0_2_87/base/Llama-3.2-3B-Instruct-{quant}_cs1k-webgpu.wasm",
  overrides: {{ context_window_size: 4096 }},
}}] }};
const engine = await webllm.CreateMLCEngine("{name}", {{ appConfig }});
// WebLLM's raw completions leave out the start-of-text token, so put it in the prompt:
const r = await engine.completions.create({{ prompt: "<|begin_of_text|>" + text, temperature: 0.5 }});
```

## How it was made

`training/convert_to_webllm.py` in the talk's repository, from the bfloat16 weights, in numpy,
following MLC LLM's group quantization. Compared with MLC's own conversion of
Llama-3.2-1B-Instruct, the scales are identical and the 4-bit weights differ by one step in
fewer than 0.2% of cases (at rounding boundaries).

## License

Llama 3.2 is licensed under the Llama 3.2 Community License, Copyright © Meta Platforms, Inc.
All Rights Reserved. See [LICENSE](LICENSE) and the [Acceptable Use Policy](USE_POLICY.md).
"""


def main(src, out, quant, license_dir):
    assert quant in ("q4f16_1", "q4f32_1")
    model_dtype = "float16" if quant == "q4f16_1" else "float32"
    cfg = json.load(open(os.path.join(src, "config.json")))
    os.makedirs(out, exist_ok=True)
    total = write_weights(src, out, cfg, model_dtype)
    with open(os.path.join(out, "mlc-chat-config.json"), "w") as fh:
        json.dump(chat_config(cfg, quant), fh, indent=2)
    for f in ("tokenizer.json", "tokenizer_config.json"):
        shutil.copy(os.path.join(src, f), out)
    for f in ("LICENSE", "USE_POLICY.md"):
        shutil.copy(os.path.join(license_dir, f), out)
    with open(os.path.join(out, "NOTICE"), "w") as fh:
        fh.write(NOTICE)
    name = os.path.basename(os.path.normpath(out))
    which = ("For browsers with 16-bit floating point in WebGPU (`shader-f16`: most Macs and "
             "Windows laptops); `Llama-3.2-3B-base-q4f32_1-MLC` is the fallback for the others."
             if quant == "q4f16_1" else
             "The fallback for browsers without 16-bit floating point in WebGPU (`shader-f16`); "
             "`Llama-3.2-3B-base-q4f16_1-MLC` is smaller and faster where that is available.")
    with open(os.path.join(out, "README.md"), "w") as fh:
        fh.write(CARD.format(name=name, quant=quant, which=which,
                             arith="16-bit floating-point" if quant == "q4f16_1" else "32-bit floating-point"))
    print(f"wrote {out}: {total / 2**20:.0f} MB of weights")


if __name__ == "__main__":
    main(*sys.argv[1:5])
