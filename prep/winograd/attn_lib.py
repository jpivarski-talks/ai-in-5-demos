"""Shared tools for phase 2: get every attention tensor of a Hugging Face encoder-decoder translation
model for one sentence and its translation, and merge subword pieces into the display words that
Demo 4.2 shows (the same rules as training/train_translator.py's tokenize_en / tokenize_fr).

    m = Model("facebook/nllb-200-distilled-600M")
    r = m.run("The fox ran away from the hen because it was afraid.")
    r.en_words, r.fr_words        display words
    r.enc[l]  [H, S, S]           encoder self-attention, layer l (pieces)
    r.dec[l]  [H, T, T]           decoder self-attention
    r.cross[l][H, T, S]           cross-attention; row t is the step that WRITES output piece t
    r.en_map  [S] word index or -1 (special token), r.fr_map [T] likewise
"""
import re
import unicodedata

import numpy as np
import torch
from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

EN_RE = re.compile(r"n't|'s|'m|'re|'ve|'ll|'d|[a-z0-9]+(?:[.-][a-z0-9]+)*|[^\sa-z0-9]")
FR_RE = re.compile(r"[a-zà-öø-ÿœæ0-9]+'|[a-zà-öø-ÿœæ0-9]+(?:[-.][a-zà-öø-ÿœæ0-9]+)*|[^\s]")


def normalize(s):
    s = unicodedata.normalize("NFC", s)
    s = s.replace("’", "'").replace("‘", "'").replace(" ", " ").replace(" ", " ").replace("“", '"').replace("”", '"')
    return s.replace("…", "...")  # same length except for "…", which the test sentences don't have


def word_spans(text, lang):
    """[(start, end, word)] for the display words, with character positions in `text` (not lowercased)."""
    low = normalize(text).lower()
    assert len(low) == len(text), "normalization changed the length"
    out = []
    for m in re.finditer(r"\S+", low):
        w, base = m.group(0), m.start()
        if lang == "en":
            c = re.match(r"^(.*[a-z])(n't)$", w)
            parts = [(base + x.start(), base + x.end()) for x in EN_RE.finditer(c.group(1))] + [(base + len(c.group(1)), base + len(w))] if c \
                else [(base + x.start(), base + x.end()) for x in EN_RE.finditer(w)]
        else:
            parts = [(base + x.start(), base + x.end()) for x in FR_RE.finditer(w)]
        out += [(s, e, text[s:e]) for s, e in parts]
    return out


def assign(piece_spans, words):
    """word index for each piece (by largest character overlap), -1 for pieces with no characters."""
    out = []
    for (s, e) in piece_spans:
        best, bo = -1, 0
        for k, (ws, we, _) in enumerate(words):
            o = min(e, we) - max(s, ws)
            if o > bo: best, bo = k, o
        out.append(best)
    return out


def sp_spans(pieces, specials):
    """Character spans of SentencePiece pieces in the text made by joining them ("▁" = space, leading one dropped)."""
    text, spans = "", []
    for p in pieces:
        if p in specials:
            spans.append((len(text), len(text))); continue
        p = p.replace("▁", " ")
        if not text: p = p.lstrip(" ")
        s = len(text); text += p
        lead = len(p) - len(p.lstrip(" "))
        spans.append((s + lead, len(text)))
    return text, spans


class Result:
    pass


class Model:
    def __init__(self, name, dtype=torch.float32, device="cuda"):
        self.name, self.device = name, device
        n = name.lower()
        self.fam = "nllb" if "nllb" in n else "m2m" if "m2m" in n else "t5" if "t5" in n else "madlad" if "madlad" in n else "marian"
        kw = {"src_lang": "eng_Latn"} if self.fam == "nllb" else {"src_lang": "en"} if self.fam == "m2m" else {}
        self.tok = AutoTokenizer.from_pretrained(name, **kw)
        self.model = AutoModelForSeq2SeqLM.from_pretrained(name, dtype=dtype, attn_implementation="eager").to(device).eval()
        self.specials = set(self.tok.all_special_tokens)

    def prefix(self, en):
        return {"t5": "translate English to French: ", "madlad": "<2fr> "}.get(self.fam, "") + en

    def gen_kwargs(self):
        if self.fam == "nllb": return {"forced_bos_token_id": self.tok.convert_tokens_to_ids("fra_Latn")}
        if self.fam == "m2m": return {"forced_bos_token_id": self.tok.get_lang_id("fr")}
        return {}

    @torch.no_grad()
    def translate_ids(self, en, beam=1):
        enc = self.tok(self.prefix(en), return_tensors="pt").to(self.device)
        g = self.model.generate(**enc, num_beams=beam, do_sample=False, max_new_tokens=80, max_length=None, **self.gen_kwargs())
        return enc["input_ids"][0], g[0]

    @torch.no_grad()
    def run(self, en, fr_ids=None, beam=1, encoder_hook=None):
        """Translate (unless fr_ids is given), then one teacher-forced pass with every attention tensor."""
        src_ids, gen = self.translate_ids(en, beam) if fr_ids is None else (self.tok(self.prefix(en), return_tensors="pt")["input_ids"][0].to(self.device), fr_ids)
        gen = gen.to(self.device)
        # gen = [decoder_start, (lang tag), pieces..., eos]; decoder inputs are gen[:-1], and the output
        # at position t is the prediction of gen[t+1]: so cross[t] is the step that writes gen[t+1]
        dec_in, labels = gen[:-1], gen[1:]
        out = self.model(input_ids=src_ids[None], decoder_input_ids=dec_in[None], output_attentions=True)
        r = Result()
        r.en = en
        r.src_ids, r.tgt_ids = src_ids.tolist(), labels.tolist()
        r.src_pieces = self.tok.convert_ids_to_tokens(r.src_ids)
        r.tgt_pieces = self.tok.convert_ids_to_tokens(r.tgt_ids)
        r.fr = self.tok.decode(labels, skip_special_tokens=True).strip()
        r.enc = [a[0].float().cpu().numpy() for a in out.encoder_attentions]
        r.dec = [a[0].float().cpu().numpy() for a in out.decoder_attentions]
        r.cross = [a[0].float().cpu().numpy() for a in out.cross_attentions]
        r.logits = out.logits[0].float().cpu()
        # display words and the piece -> word maps
        en_text, en_sp = sp_spans(r.src_pieces, self.specials)
        pre = len(self.prefix(""))
        if pre:   # T5/MADLAD: the task prefix is not a display word
            en_sp = [(max(s - pre, 0), max(e - pre, 0)) if e > pre else (0, 0) for s, e in en_sp]
            en_text = en_text[pre:]
        fr_text, fr_sp = sp_spans(r.tgt_pieces, self.specials)
        r.en_words, r.fr_words = word_spans(en_text, "en"), word_spans(fr_text, "fr")
        r.en_map, r.fr_map = assign(en_sp, r.en_words), assign(fr_sp, r.fr_words)
        r.fr_text = fr_text
        return r


def to_words(M, row_map, col_map, nrow, ncol, rows="first", drop_special=True):
    """Merge a piece-level matrix M [T, S] (rows: output pieces, columns: input pieces) into words.
    Columns: sum over a word's pieces; special-token columns are dropped and each row renormalized.
    Rows: the first piece of each word ("first") or the mean over its pieces ("mean")."""
    W = np.zeros((M.shape[0], ncol))
    for j, w in enumerate(col_map):
        if w >= 0: W[:, w] += M[:, j]
    special = 1 - W.sum(1) / np.maximum(M.sum(1), 1e-9)
    if drop_special: W = W / np.maximum(W.sum(1, keepdims=True), 1e-9)
    out, spec = np.zeros((nrow, ncol)), np.zeros(nrow)
    for i in range(nrow):
        idx = [t for t, w in enumerate(row_map) if w == i]
        if not idx: continue
        sel = idx[:1] if rows == "first" else idx
        out[i] = W[sel].mean(0); spec[i] = special[sel].mean()
    return out, spec


def rollout(mats, residual=0.5):
    """Attention rollout (Abnar & Zuidema 2020): product over layers of (residual*I + (1-residual)*A), A averaged over heads."""
    R = None
    for A in mats:
        A = A.mean(0) if A.ndim == 3 else A
        A = residual * np.eye(A.shape[0]) + (1 - residual) * A
        A = A / A.sum(1, keepdims=True)
        R = A if R is None else A @ R
    return R


# ------------------------------------------------------------------ ablation: block chosen attention links
# ABLATE is a list of (kind, layers, queries, keys): in attention `kind` ("enc", "dec", "cross") of the
# given layers (None = all), the given query positions (None = all) can't see the given key positions.
ABLATE = []
_KIND = {}


def install_ablation(model):
    """Patch the eager attention of a Marian/BART-style model so that ABLATE applies."""
    import importlib
    base = model.model if hasattr(model, "model") else model
    for i, L in enumerate(base.encoder.layers): _KIND[id(L.self_attn)] = ("enc", i)
    for i, L in enumerate(base.decoder.layers):
        _KIND[id(L.self_attn)] = ("dec", i); _KIND[id(L.encoder_attn)] = ("cross", i)
    mod = importlib.import_module(type(model).__module__)
    orig = mod.eager_attention_forward

    def patched(module, query, key, value, attention_mask, scaling=None, dropout=0.0, **kw):
        kind = _KIND.get(id(module))
        rules = [r for r in ABLATE if kind and r[0] == kind[0] and (r[1] is None or kind[1] in r[1])]
        if not rules:
            return orig(module, query, key, value, attention_mask, scaling=scaling, dropout=dropout, **kw)
        H, T, S = query.shape[1], query.shape[2], key.shape[2]
        extra = torch.zeros(H, T, S, device=query.device, dtype=query.dtype)
        for rule in rules:
            qs, ks = rule[2], rule[3]
            heads = rule[4] if len(rule) > 4 else None     # optional: only these heads
            qi = torch.arange(T) if qs is None else torch.tensor([q for q in qs if q < T], dtype=torch.long)
            ki = torch.tensor([k for k in ks if k < S], dtype=torch.long)
            for h in (range(H) if heads is None else heads):
                if len(qi) and len(ki): extra[h, qi[:, None], ki[None, :]] = -1e4
        m = extra[None] if attention_mask is None else attention_mask + extra[None]
        return orig(module, query, key, value, m, scaling=scaling, dropout=dropout, **kw)

    mod.eager_attention_forward = patched
