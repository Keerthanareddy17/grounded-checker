# Grounded Checker

Checks each claim in an AI support answer against the source policy — the verification step of a RAG pipeline.

Live demo: [Open the GitHub Pages demo](https://OWNER.github.io/REPO/) (replace `OWNER/REPO` after publishing).

## Quick start

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python -m pytest -q
```

Run the examples with `.venv/bin/python grounded_checker.py --demo`. Check files with `.venv/bin/python grounded_checker.py --reference policy.txt --answer answer.txt`.

The mixed case from `--demo`:

```json
{
  "overall": {
    "verdict": "not_grounded",
    "supported": 1,
    "partially_supported": 0,
    "not_supported": 1,
    "total": 2
  },
  "claims": [
    {
      "claim": "Refunds are processed to the original payment method",
      "verdict": "supported",
      "evidence": "Refunds are processed to the original payment method.",
      "reason": "100% of claim content tokens match the evidence; no conflict found."
    },
    {
      "claim": "You also get a free gift card.",
      "verdict": "not_supported",
      "evidence": null,
      "reason": "Only 0% of claim content tokens match the best evidence."
    }
  ]
}
```

## How it works

- Split the answer into claims and the policy into sentences.
- Normalize tokens by lowercasing, removing punctuation and stopwords, and trimming a trailing `s` where applicable.
- Pick the best evidence sentence by claim-token coverage.
- Check for conflicts in negation and numbers, then omitted conditions or numbers.
- Apply the coverage thresholds to choose supported, partially supported, or not supported.

## Why the demo runs Python in the browser

The demo loads and runs the same Python files covered by the tests, keeping one source of truth. It uses no server-side checker and needs no API keys.

## Known limitations

The matching rules are lexical and can miss paraphrases or misread changes in modality. `is_correct` records whether the actual verdict matches the expected semantic verdict.

| Case | Actual verdict | Correct verdict | Correct? |
| --- | --- | --- | --- |
| `synonym_may_can` | supported | supported | yes |
| `stopword_overstatement` | supported | not_supported | no |
| `digits_words` | partially_supported | not_supported | no |
| `business_calendar` | partially_supported | not_supported | no |
| `and_without_comma` | partially_supported | not_supported | no |
| `paraphrased_negation` | not_supported | supported | no |

## What I'd change next

Placeholder.
