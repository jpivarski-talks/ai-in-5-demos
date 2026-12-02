<!-- grade.py run on renamed copies (mac-q4f16, mac-q4f32, linux-q4f32): with the original names, results-linux's q4f32 file replaced results-mac's. -->
| test | linux-q4f32 | mac-q4f16 | mac-q4f32 |
|---|---|---|---|
| few-shot (alice-queen) | ✓ 8/8 | ✓ 8/8 | ✓ 8/8 |
| cloze (queen) | ✓ 8/8 | ✓ 8/8 | ✓ 8/8 |
| verbatim (alice) | 30 words, 4/8 | 30 words, 7/8 | 30 words, 4/8 |
| ingredients | ✓ 8/8 | ✓ 8/8 | ✓ 8/8 |
| category | ✓ 8/8 | ✓ 8/8 | ✓ 8/8 |
| emotion | ✓ 8/8 | ✓ 8/8 | ✓ 8/8 |
| chain of reasoning | ✓ 8/8 | ✓ 8/8 | ✓ 8/8 |
| letter count | ✗ 2/8 | ✓ 2/8 | ✗ 2/8 |
| capitals (old) | ✓ 8/8 | ✓ 8/8 | ✓ 8/8 |
| English → French (old) | ✗ 6/8 | ✗ 6/8 | ✗ 6/8 |
| made-up language (old) | ✗ 0/8 | ✗ 0/8 | ✗ 0/8 |
| syllogisms (old) | ✓ 8/8 | ✓ 8/8 | ✓ 8/8 |
| glorb-color | ✓ 8/8 | ✓ 8/8 | ✓ 8/8 |
| triples | ✓ 6/8 | ✓ 6/8 | ✓ 6/8 |
| who-to-call | ✓ 8/8 | ✓ 8/8 | ✓ 8/8 |
| alice-infant | ✓ 8/8 | ✓ 8/8 | ✓ 8/8 |
| hp-firebolt | ✓ 8/8 | ✓ 8/8 | ✓ 8/8 |
| hp-whydoe | ✗ 2/8 | ✗ 3/8 | ✗ 2/8 |
| longer chain (Mia) | ✓ 6/8 | ✓ 6/8 | ✓ 6/8 |

linux-q4f32: median output speed 36.8 tokens/s; load 7.2 s (download); GPU {'vendor': 'nvidia', 'architecture': 'ampere', 'description': '', 'shaderF16': False, 'maxBufferSize': 4294967292, 'maxStorageBufferBindingSize': 2147483644}

mac-q4f16: median output speed 12.1 tokens/s; load 51.7 s (download); GPU {'vendor': 'apple', 'architecture': 'metal-3', 'description': '', 'shaderF16': True, 'maxBufferSize': 4294967292, 'maxStorageBufferBindingSize': 4294967292}

mac-q4f32: median output speed 9.1 tokens/s; load 45.2 s (download); GPU {'vendor': 'apple', 'architecture': 'metal-3', 'description': '', 'shaderF16': True, 'maxBufferSize': 4294967292, 'maxStorageBufferBindingSize': 4294967292}

## Temperature-0 completions (grade.py -v)
linux-q4f32: median output speed 36.8 tokens/s; load 7.2 s (download); GPU {'vendor': 'nvidia', 'architecture': 'ampere', 'description': '', 'shaderF16': False, 'maxBufferSize': 4294967292, 'maxStorageBufferBindingSize': 2147483644}
- few-shot (alice-queen): 'Off with his head!'
- cloze (queen): '"Off with his head!" But in the real world, the head is often the most important part of the body.'
- verbatim (alice): 'of having nothing to do: once or twice she had peeped into the book her sister was reading, but it had no pictures or conversations in it, and she cou'
- ingredients: 'sushi'
- category: 'instruments'
- emotion: 'happy'
- chain of reasoning: 'Sam has 3 + 1 = 4 bicycles. Each bicycle has 2 wheels, so 4 bicycles have 4 × 2 = 8 wheels. The answer is 8.'
- letter count: '8'
- capitals (old): 'Lima'
- English → French (old): 'Ma sœur âgée a acheté un beau camion bleu hier.'
- made-up language (old): 'Nam sula pim kina tal.'
- syllogisms (old): 'this teapot is made of plinth.'
- glorb-color: 'black'
- triples: 'vegetable:green'
- who-to-call: 'mechanic'
- alice-infant: 'A pig.'
- hp-firebolt: 'Sirius Black.'
- hp-whydoe: 'Snape was a Death Eater who was present at the murder of Lily and James Potter. He was also present at the murder of his own mother, Narcissa, by Lily'
- longer chain (Mia): 'She has 7 × 6 = 42 dollars. She spent 15 dollars, so she has 42 - 15 = 27 dollars left. The answer is 27.'
mac-q4f16: median output speed 12.1 tokens/s; load 51.7 s (download); GPU {'vendor': 'apple', 'architecture': 'metal-3', 'description': '', 'shaderF16': True, 'maxBufferSize': 4294967292, 'maxStorageBufferBindingSize': 4294967292}
- few-shot (alice-queen): 'Off with his head!'
- cloze (queen): '"Off with his head!" But in the real world, the head is often the most important part of the body.'
- verbatim (alice): 'of having nothing to do: once or twice she had peeped into the book her sister was reading, but it had no pictures or conversations in it, and she cou'
- ingredients: 'sushi'
- category: 'instruments'
- emotion: 'happy'
- chain of reasoning: 'Sam has 3 + 1 = 4 bicycles. Each bicycle has 2 wheels, so 4 bicycles have 4 × 2 = 8 wheels. The answer is 8.'
- letter count: '7'
- capitals (old): 'Lima'
- English → French (old): 'Ma sœur âgée a acheté un beau camion bleu hier.'
- made-up language (old): 'Nam sula pim kina tal.'
- syllogisms (old): 'this teapot is made of plinth.'
- glorb-color: 'black'
- triples: 'vegetable:green'
- who-to-call: 'mechanic'
- alice-infant: 'A pig.'
- hp-firebolt: 'Sirius Black.'
- hp-whydoe: 'Snape was a Death Eater who was present at the murder of Lily and James Potter. He was also present at the murder of his own mother, Narcissa, by Lily'
- longer chain (Mia): 'She has 7 × 6 = 42 dollars. She spent 15 dollars, so she has 42 - 15 = 27 dollars left. The answer is 27.'
mac-q4f32: median output speed 9.1 tokens/s; load 45.2 s (download); GPU {'vendor': 'apple', 'architecture': 'metal-3', 'description': '', 'shaderF16': True, 'maxBufferSize': 4294967292, 'maxStorageBufferBindingSize': 4294967292}
- few-shot (alice-queen): 'Off with his head!'
- cloze (queen): '"Off with his head!" But in the real world, the head is often the most important part of the body.'
- verbatim (alice): 'of having nothing to do: once or twice she had peeped into the book her sister was reading, but it had no pictures or conversations in it, and she cou'
- ingredients: 'sushi'
- category: 'instruments'
- emotion: 'happy'
- chain of reasoning: 'Sam has 3 + 1 = 4 bicycles. Each bicycle has 2 wheels, so 4 bicycles have 4 × 2 = 8 wheels. The answer is 8.'
- letter count: '8'
- capitals (old): 'Lima'
- English → French (old): 'Ma sœur âgée a acheté un beau camion bleu hier.'
- made-up language (old): 'Nam sula pim kina tal.'
- syllogisms (old): 'this teapot is made of plinth.'
- glorb-color: 'black'
- triples: 'vegetable:green'
- who-to-call: 'mechanic'
- alice-infant: 'A pig.'
- hp-firebolt: 'Sirius Black.'
- hp-whydoe: 'Snape was a Death Eater who was present at the murder of Lily and James Potter. He was also present at the murder of his own mother, Narcissa, by Lily'
- longer chain (Mia): 'She has 7 × 6 = 42 dollars. She spent 15 dollars, so she has 42 - 15 = 27 dollars left. The answer is 27.'
