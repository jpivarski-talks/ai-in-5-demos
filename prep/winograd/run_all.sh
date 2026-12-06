#!/bin/bash
# Phase 1 sweep: every candidate, greedy and beam 5, on testset3 and the original main set.
PY=../../training/.venv/bin/python
cd "$(dirname "$0")"
for spec in "Helsinki-NLP/opus-mt-en-fr float32" "Helsinki-NLP/opus-mt-tc-big-en-fr float32" \
            "google-t5/t5-small float32" "google-t5/t5-base float32" "google-t5/t5-large float32" \
            "google/flan-t5-base float32" "google/flan-t5-large float32" \
            "facebook/m2m100_418M float32" "facebook/nllb-200-distilled-600M float32" "facebook/nllb-200-distilled-1.3B float32" \
            "facebook/nllb-200-3.3B float16" "google/madlad400-3b-mt bfloat16" \
            "unsloth/Llama-3.2-1B bfloat16" "unsloth/Llama-3.2-3B bfloat16"; do
  set -- $spec
  for set in testset3 testset; do for b in 1 5; do
    o=out/$(basename $1)_${set}_b${b}_$2.json
    n=$(python3 -c "import importlib,sys; sys.path.insert(0,'.'); print(len(importlib.import_module('$set').items()))"); [ -s "$o" ] && [ "$(python3 -c "import json; print(len(json.load(open('$o'))))")" = "$n" ] || $PY run_hf.py $1 --set $set --beam $b --dtype $2 --out $o 2>&1 | grep -v -i -E "warn|Loading weights|^\s*$"
  done; done
done
echo SWEEP DONE
