<!-- grade.py crashes on K=0 runs (no samples for a median); this table uses grade.right/verbatim_words on the temperature-0 completions. -->
| test | cached q4f16 | cached q4f32 | same as first run (q4f16 / q4f32) |
|---|---|---|---|
| few-shot (alice-queen) | ✓ | ✓ | yes / yes |
| cloze (queen) | ✓ | ✓ | yes / yes |
| verbatim (alice) | 30 words | 30 words | yes / yes |
| ingredients | ✓ | ✓ | yes / yes |
| category | ✓ | ✓ | yes / yes |
| emotion | ✓ | ✓ | yes / yes |
| chain of reasoning | ✓ | ✓ | yes / yes |
| letter count | ✓ | ✗ | yes / yes |
| capitals (old) | ✓ | ✓ | yes / yes |
| English → French (old) | ✗ | ✗ | yes / yes |
| made-up language (old) | ✗ | ✗ | yes / yes |
| syllogisms (old) | ✓ | ✓ | yes / yes |
| glorb-color | ✓ | ✓ | yes / yes |
| triples | ✓ | ✓ | yes / yes |
| who-to-call | ✓ | ✓ | yes / yes |
| alice-infant | ✓ | ✓ | yes / yes |
| hp-firebolt | ✓ | ✓ | yes / yes |
| hp-whydoe | ✗ | ✗ | yes / yes |
| longer chain (Mia) | ✓ | ✓ | yes / yes |

q4f16: load 3.4 s (from cache); median output speed (T=0 runs) 11.4 tokens/s

q4f32: load 5.9 s (from cache); median output speed (T=0 runs) 9.2 tokens/s
