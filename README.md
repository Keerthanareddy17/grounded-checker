# Grounded Checker

Checks each claim in an AI support answer against the source policy and says which claims the policy supports and which it doesn't. This is the verification step of a RAG pipeline: it runs after the model answers and before the customer sees the answer.

- **Live demo:** https://keerthanareddy17.github.io/grounded-checker/ (no install needed)
- **Repository:** https://github.com/Keerthanareddy17/grounded-checker

## Quick start

One command sets up the environment and runs the tests:

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt && .venv/bin/python -m pytest -q
```

Run the built-in examples:

```bash
.venv/bin/python grounded_checker.py --demo
```

Check your own files:

```bash
.venv/bin/python grounded_checker.py --reference policy.txt --answer answer.txt
```

From Python:

```python
from grounded_checker import check_answer, overall_verdict

results = check_answer(policy_text, answer_text)  # one verdict per claim
summary = overall_verdict(results)                # grounded / partially_grounded / not_grounded / no_claims
```

## Example output

Policy: *"Customers may request a refund within 30 days of purchase. Refunds are available only for unused items in their original packaging. Refunds are processed to the original payment method. Sale items are not eligible for a refund."*

Answer: *"Refunds are processed to the original payment method. You also get a free gift card."*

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

1. **Split** the answer into claims (sentences, semicolons, line breaks and bullets, ", and" / "but") and the policy into sentences.
2. **Normalize** the text: lowercase, expand negations ("aren't" → "are not", "non-refundable" → "not refundable"), drop stopwords, and trim plural "s".
3. **Find evidence:** pick the policy sentence that covers the most of the claim's content words.
4. **Decide the verdict, in this order.** Conflicts are checked before the score, so a contradiction can't pass on word overlap alone:
   - fewer than 50% of the claim's words (or fewer than 2) found → **not supported**
   - negation differs from the evidence → **not supported** (contradiction)
   - the claim has a number the evidence doesn't → **not supported**
   - the evidence has a condition (`only`, `except`, `unless`, `business`, `calendar`) or number the claim dropped → **partially supported**
   - at least 80% of the words found → **supported**, otherwise **partially supported**
5. **Summarize:** `overall_verdict` reports `grounded`, `partially_grounded`, `not_grounded` or `no_claims`.

It is deterministic, uses only the standard library, and needs no API or keys.

## Example cases and tests

All cases are in `examples.py` and run in `test_grounded_checker.py` (26 tests, also run in GitHub Actions on every push).

| Case | Answer | Expected |
| --- | --- | --- |
| Supported | Refunds are processed to the original payment method. | supported |
| Not supported | Customers receive a complimentary gift card. | not supported |
| In between | Refunds are available for unused items… (drops "only") | partially supported |
| Mixed | One true sentence + "You also get a free gift card." | supported, not supported |
| Contradiction | Sale items are eligible for a refund. | not supported |
| Wrong number | …within 60 days of purchase. (policy says 30) | not supported |

The tests also include regression tests for bugs found in review (see below) and tests for the known limits, which assert what the checker *actually* returns. That way the limitations are documented and won't change silently.

## Why the demo runs Python in the browser

The live page uses Pyodide to load and run the same `grounded_checker.py` that the tests cover. A separate JavaScript copy could drift from the tested code. Keeping one implementation means the demo and the tests can't disagree, with no server and no API keys.

## How I checked the work

Codex wrote the code; I reviewed it and probed it with my own edge cases. Problems I found and fixed, each with a regression test:

- The first plan counted any shared two-word phrase as partial support, so a direct contradiction would come out "partially supported". I replaced it with explicit negation and number conflict checks.
- Plural stripping turned "business" into "busines" and "unless" into "unles", so those condition checks could never fire.
- "cannot", "aren't" and "non-refundable" were not treated as negation, so contradictions were marked **supported**.
- Decimals ("30.5") and "e.g." split sentences in the wrong place.
- Bullet-point answers became a single claim, which hid an invented fact.
- An empty answer was reported as "grounded".
- Two test comments marked wrong verdicts as correct. I fixed the comments and the expectations.

## Known limitations

The checker compares words; it does not understand meaning. These cases are in the test suite with their actual results:

| Case | Example | Actual | Correct |
| --- | --- | --- | --- |
| Synonym | "may cancel" vs "can cancel" | supported | supported ✅ |
| Stopword hides overstatement | policy "may request a refund", answer "will get a refund" | supported | not supported ❌ |
| Number words | policy "30 days", answer "thirty days" | partially supported | supported ❌ |
| Different condition | "5 business days" vs "5 calendar days" | partially supported | not supported ❌ |
| "and" without a comma | "…within 30 days and include a free gift" | partially supported | not supported ❌ |
| Paraphrased negation | "not available for opened items" vs "only for unopened items" | not supported | supported ❌ |

Other limits: each claim is matched against a single policy sentence, so a claim that needs two sentences scores low. It also doesn't list policy facts the answer left out, apart from dropped conditions.

## What I'd change next

Add an NLI (entailment) model, such as a small cross-encoder, to judge meaning rather than words. It would handle paraphrases, synonyms and number words. I'd keep this lexical checker as a fast, explainable first pass, and use the limitation cases above as an evaluation set to measure whether the model actually does better before trusting it.

## Where I stopped

The core and two stretches are done (contradiction cases and a note on where the checker is wrong). "Flag required facts the answer left out" is only partly covered: dropped conditions are caught, but missing facts are not listed.
