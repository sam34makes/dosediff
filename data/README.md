# Test pairs

`round1.jsonl` and `round2.jsonl` each hold 120 invented English instructions with a Persian or Italian translation: 60 per language, half correct and half with one planted error.

| Field | Meaning |
| --- | --- |
| `label` | `ok` or `error` |
| `error_type` | `tenfold`, `value`, `unit`, `separator`, `missing`, `added` or null |
| `note` | What was changed, or why the pair is equivalent |

An AI agent wrote and rechecked them without access to the DoseDiff code. No independent native speaker has reviewed them. The sentences are synthetic and must not be used as medical advice.

Both files have been used to improve the tool, so they now guard against regressions. A new claim about accuracy needs new pairs.
