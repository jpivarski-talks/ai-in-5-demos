Winograd-style EN->FR pronoun test (two nouns of different French gender, then "it").
testset.py   main set: 47 minimal pairs, 12 patterns.   testset2.py  follow-up: 36 pairs, 4 animal patterns.
score.py     python3 score.py out.json [-v]   (TESTSET=testset2 for the follow-up set)
             out.json maps each item id to the model's French translation.
             verdicts: right / wrong / dodge (no il/elle after the nouns) / nouns (a noun dropped, mistranslated, or both same gender)
run_m2m.py   M2M-100 in CTranslate2 format.   run_nllb.py  NLLB-200 600M, split ONNX export from the RTranslator app (8-bit, greedy).
To test another model, write {id: french} for items() to a JSON file and run score.py on it.

Added for PR #3 (see prep/translation-candidates.md):
testset3.py      pass / flee / cross patterns, >= 14 noun pairs each, dev/test split
run_hf.py        generic Hugging Face runner (seq2seq models and few-shot causal LMs); run_all.sh runs the sweep; summarize.py tabulates
attn_lib.py      every attention tensor of a seq2seq model, merged to display words; attention blocking for causal tests
causal.py        where the pronoun's gender comes from (results/causal-tcbig.md)
cache_attn.py, align.py, explore.py   choosing the drawing rule
export_onnx.py   OPUS-MT tc-big -> encoder.onnx + one-step decoder.onnx with attention outputs, int8
verify_onnx.py   ONNX vs Hugging Face, P/L/R on the ONNX outputs, reference for the browser test
score_browser.py P/L/R on what the browser produced (prep/webllm-test/translation-test.mjs)
upload_hf.py, hf-model-card.md   the Hugging Face repository jpivarski/opus-mt-tc-big-en-fr-attention-onnx
gru_reference.js the GRU's outputs on the regression sentences (regression-gru.json)
