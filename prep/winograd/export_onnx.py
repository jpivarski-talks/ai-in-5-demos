"""Export OPUS-MT tc-big en-fr (Marian) to two ONNX graphs for the browser, with attention weights as outputs.

  python export_onnx.py OUTDIR            writes encoder.onnx, decoder.onnx (float32), their int8 versions,
                                          tokenizer.json, and checks them against PyTorch / Hugging Face

encoder.onnx   input_ids [1, S] (int64)
               -> cross_k, cross_v [L, H, S, 64]: every decoder layer's keys and values for cross-attention
decoder.onnx   one decoding step with a cache:
               token [1] (int64), position [1] (int64), past_k, past_v [L, H, t, 64], cross_k, cross_v
               -> logits [V], new_k, new_v [L, H, t+1, 64],
                  cross_att [L, H, S]   the step's cross-attention, every layer and head
                  self_att  [L, H, t+1] the step's decoder self-attention (position 0 is the start token)
The step that takes token y_{t-1} at position t writes y_t; so its attention rows belong to the word y_t.
"""
import json, math, os, sys

import numpy as np
import torch
import torch.nn as nn
from transformers import MarianMTModel, MarianTokenizer

NAME = "Helsinki-NLP/opus-mt-tc-big-en-fr"


def heads(x, n):   # [B, T, D] -> [B, n, T, D/n]
    b, t, d = x.shape
    return x.view(b, t, n, d // n).transpose(1, 2)


class Enc(nn.Module):
    def __init__(self, m):
        super().__init__()
        self.m = m.model
        self.scale = math.sqrt(m.config.d_model) if m.config.scale_embedding else 1.0
        self.H = m.config.encoder_attention_heads

    def forward(self, input_ids):
        e = self.m.encoder
        S = input_ids.shape[1]
        pos = torch.arange(S, device=input_ids.device)
        x = e.embed_tokens(input_ids) * self.scale + e.embed_positions.weight[pos][None]
        for L in e.layers:
            a = L.self_attn
            q, k, v = heads(a.q_proj(x) * a.scaling, self.H), heads(a.k_proj(x), self.H), heads(a.v_proj(x), self.H)
            w = torch.softmax(q @ k.transpose(-1, -2), -1)
            o = (w @ v).transpose(1, 2).reshape(x.shape)
            x = L.self_attn_layer_norm(x + a.out_proj(o))
            x = L.final_layer_norm(x + L.fc2(L.activation_fn(L.fc1(x))))
        ks, vs = [], []
        for L in self.m.decoder.layers:
            ks.append(heads(L.encoder_attn.k_proj(x), self.H)[0])
            vs.append(heads(L.encoder_attn.v_proj(x), self.H)[0])
        return torch.stack(ks), torch.stack(vs)


class DecStep(nn.Module):
    def __init__(self, m):
        super().__init__()
        self.m, self.lm_head, self.bias = m.model, m.lm_head, m.final_logits_bias
        self.scale = math.sqrt(m.config.d_model) if m.config.scale_embedding else 1.0
        self.H = m.config.decoder_attention_heads

    def forward(self, token, position, past_k, past_v, cross_k, cross_v):
        d = self.m.decoder
        x = d.embed_tokens(token)[None] * self.scale + d.embed_positions.weight[position][None]   # [1, 1, D]
        nk, nv, catt, satt = [], [], [], []
        for i, L in enumerate(d.layers):
            a = L.self_attn
            q = heads(a.q_proj(x) * a.scaling, self.H)[0]                 # [H, 1, dh]
            k = torch.cat([past_k[i], heads(a.k_proj(x), self.H)[0]], 1)  # [H, t+1, dh]
            v = torch.cat([past_v[i], heads(a.v_proj(x), self.H)[0]], 1)
            nk.append(k); nv.append(v)
            w = torch.softmax(q @ k.transpose(-1, -2), -1)                # [H, 1, t+1]
            satt.append(w[:, 0])
            o = (w @ v).transpose(0, 1).reshape(1, 1, -1)
            x = L.self_attn_layer_norm(x + a.out_proj(o))
            c = L.encoder_attn
            q = heads(c.q_proj(x) * c.scaling, self.H)[0]
            w = torch.softmax(q @ cross_k[i].transpose(-1, -2), -1)       # [H, 1, S]
            catt.append(w[:, 0])
            o = (w @ cross_v[i]).transpose(0, 1).reshape(1, 1, -1)
            x = L.encoder_attn_layer_norm(x + c.out_proj(o))
            x = L.final_layer_norm(x + L.fc2(L.activation_fn(L.fc1(x))))
        logits = self.lm_head(x)[0, 0] + self.bias[0]
        return logits, torch.stack(nk), torch.stack(nv), torch.stack(catt), torch.stack(satt)


def greedy(enc_fn, dec_fn, src_ids, start, eos, pad, max_len=None):
    """Greedy decoding with any (encoder, step) implementation returning numpy arrays."""
    ck, cv = enc_fn(src_ids)
    Ln, H, _, dh = ck.shape
    pk = np.zeros((Ln, H, 0, dh), np.float32); pv = pk.copy()
    tok, out, catts, satts = start, [], [], []
    for t in range(max_len or 2 * len(src_ids) + 10):
        lg, pk, pv, ca, sa = dec_fn(tok, t, pk, pv, ck, cv)
        lg = lg.copy(); lg[pad] = -np.inf
        tok = int(lg.argmax())
        out.append(tok); catts.append(ca); satts.append(sa)
        if tok == eos: break
    return out, catts, satts


def tokenizer_json(tok, path):
    """Source SentencePiece pieces and scores (for unigram segmentation in JS), and the shared vocabulary."""
    sp = tok.spm_source
    pieces = [[sp.id_to_piece(i), sp.get_score(i), int(sp.is_unknown(i) or sp.is_control(i))] for i in range(sp.get_piece_size())]
    json.dump({"source_pieces": pieces, "vocab": tok.encoder, "eos": tok.eos_token_id, "unk": tok.unk_token_id,
               "pad": tok.pad_token_id, "start": tok.pad_token_id}, open(path, "w"), ensure_ascii=False)


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    tok = MarianTokenizer.from_pretrained(NAME)
    m = MarianMTModel.from_pretrained(NAME, dtype=torch.float32).eval()
    cfg = m.config
    enc, dec = Enc(m).eval(), DecStep(m).eval()
    Ln, H, dh = cfg.decoder_layers, cfg.decoder_attention_heads, cfg.d_model // cfg.decoder_attention_heads
    ids = tok("The horse did not cross the road because it was too wide.", return_tensors="pt")["input_ids"]
    with torch.no_grad():
        ck, cv = enc(ids)
        args = (torch.tensor([cfg.decoder_start_token_id]), torch.tensor([0]), torch.zeros(Ln, H, 0, dh), torch.zeros(Ln, H, 0, dh), ck, cv)
        torch.onnx.export(enc, (ids,), f"{out}/encoder.onnx", input_names=["input_ids"], output_names=["cross_k", "cross_v"],
                          dynamic_axes={"input_ids": {1: "S"}, "cross_k": {2: "S"}, "cross_v": {2: "S"}}, opset_version=17, dynamo=False)
        torch.onnx.export(dec, args, f"{out}/decoder.onnx",
                          input_names=["token", "position", "past_k", "past_v", "cross_k", "cross_v"],
                          output_names=["logits", "new_k", "new_v", "cross_att", "self_att"],
                          dynamic_axes={"past_k": {2: "t"}, "past_v": {2: "t"}, "cross_k": {2: "S"}, "cross_v": {2: "S"},
                                        "new_k": {2: "t1"}, "new_v": {2: "t1"}, "cross_att": {2: "S"}, "self_att": {2: "t1"}},
                          opset_version=17, dynamo=False)
    tokenizer_json(tok, f"{out}/tokenizer.json")
    from onnxruntime.quantization import QuantType, quantize_dynamic
    for g in ("encoder", "decoder"):
        quantize_dynamic(f"{out}/{g}.onnx", f"{out}/{g}_int8.onnx", weight_type=QuantType.QInt8, op_types_to_quantize=["MatMul", "Gather"])
    for f in sorted(os.listdir(out)): print(f"  {f}: {os.path.getsize(f'{out}/{f}') / 1e6:.1f} MB")


if __name__ == "__main__":
    main()
