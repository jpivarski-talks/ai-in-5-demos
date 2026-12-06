Helsinki-NLP/opus-mt-tc-big-en-fr, schema cross, split all: pronoun step, d = logit(il) - logit(elle), signed so + = right
| blocked at the pronoun step (all layers) | right | mean signed d |
|---|---|---|
| none | 62/64 | +2.20 |
| cross: block both English nouns | 61/64 | +2.20 |
| cross: block English 'it' | 55/64 | +2.15 |
| cross: block the cue word | 57/64 | +1.55 |
| cross: block all English but </s> | 35/64 | +0.55 |
| dec: block French nouns + articles | 37/64 | +0.21 |
| dec: block all earlier French | 40/64 | +0.05 |
| dec layer 0: block French nouns + articles | 62/64 | +2.20 |
| dec layer 1: block French nouns + articles | 62/64 | +2.21 |
| dec layer 2: block French nouns + articles | 61/64 | +2.21 |
| dec layer 3: block French nouns + articles | 62/64 | +2.26 |
| dec layer 4: block French nouns + articles | 58/64 | +1.72 |
| dec layer 5: block French nouns + articles | 53/64 | +0.85 |
| dec head (5,13) only: block French nouns + articles | 57/64 | +1.39 |
| dec head (4,4) only: block French nouns + articles | 61/64 | +1.91 |
| dec heads (4,4)+(5,13): block French nouns + articles | 52/64 | +1.03 |
| dec heads (4,4)+(5,13): block the referent noun only | 38/64 | +0.18 |
| dec heads (4,4)+(5,13): block the other noun only | 64/64 | +2.74 |
| both: English nouns + French nouns/articles | 37/64 | +0.17 |

decoder self-attention from the pronoun step (mean over heads) to the French noun it refers to vs the other
| layer | to referent | to other | referent larger |
|---|---|---|---|
| 0 | 0.011 | 0.008 | 32/64 |
| 1 | 0.014 | 0.014 | 32/64 |
| 2 | 0.019 | 0.019 | 31/64 |
| 3 | 0.041 | 0.037 | 34/64 |
| 4 | 0.088 | 0.038 | 62/64 |
| 5 | 0.101 | 0.049 | 60/64 |
