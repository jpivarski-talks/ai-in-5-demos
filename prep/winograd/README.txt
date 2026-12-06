Winograd-style EN->FR pronoun test (two nouns of different French gender, then "it").
testset.py   main set: 47 minimal pairs, 12 patterns.   testset2.py  follow-up: 36 pairs, 4 animal patterns.
score.py     python3 score.py out.json [-v]   (TESTSET=testset2 for the follow-up set)
             out.json maps each item id to the model's French translation.
             verdicts: right / wrong / dodge (no il/elle after the nouns) / nouns (a noun dropped, mistranslated, or both same gender)
run_m2m.py   M2M-100 in CTranslate2 format.   run_nllb.py  NLLB-200 600M, split ONNX export from the RTranslator app (8-bit, greedy).
To test another model, write {id: french} for items() to a JSON file and run score.py on it.
