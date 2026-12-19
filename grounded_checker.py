"""Small deterministic lexical checker for policy groundedness."""

import argparse
import json
import re
from pathlib import Path

STOPWORDS = {
    "the", "a", "an", "is", "are", "be", "of", "to", "for", "and",
    "or", "you", "your", "we", "our", "can", "may", "will",
}
NEGATIONS = {"not", "no", "never", "cannot", "none", "nor", "without"}
CONDITIONS = {"only", "except", "unless", "business", "calendar"}


def _stem(word):
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us")):
        return word[:-1]
    return word


NEGATIONS = {_stem(word) for word in NEGATIONS}
CONDITIONS = {_stem(word) for word in CONDITIONS}


def split_sentences(text):
    """Split at sentence punctuation, semicolons, and line breaks."""
    parts = re.split(r"[\r\n]+|;|(?<!\d)[.!?](?=\s+[A-Z]|\s*$)", text)
    return [part.strip() for part in parts if part.strip()]


def split_claims(text):
    """Split answer sentences further at the requested conjunctions."""
    claims = []
    for sentence in split_sentences(text):
        for part in re.split(r",\s+and\s+|\s+but\s+", sentence, flags=re.I):
            claim = re.sub(r"^\s*(?:(?:[-*•])\s+|\d+[.)]\s*)+", "", part).strip()
            if claim:
                claims.append(claim)
    return claims


def normalize(text):
    text = re.sub(r"\bcan['’]t\b", "can not", text, flags=re.I)
    text = re.sub(r"n['’]t\b", " not", text, flags=re.I)
    text = re.sub(r"\bnon-(?=\w)", "not ", text, flags=re.I)
    words = re.findall(r"\w+", text.lower())
    result = []
    for word in words:
        if word in STOPWORDS:
            continue
        word = _stem(word)
        result.append(word)
    return result


def check_claim(reference, claim):
    """Return verdict, best evidence sentence, and a concise reason."""
    ref_sentences = split_sentences(reference)
    claim_tokens = normalize(claim)
    if not claim_tokens:
        return {"claim": claim, "verdict": "not_supported", "evidence": None,
                "reason": "The claim has no content tokens to compare."}

    best_sentence, best_tokens, coverage = None, [], 0.0
    for sentence in ref_sentences:
        tokens = normalize(sentence)
        matched = sum(token in tokens for token in claim_tokens)
        score = matched / len(claim_tokens)
        if score > coverage or best_sentence is None:
            best_sentence, best_tokens, coverage = sentence, tokens, score

    evidence = best_sentence if coverage >= 0.25 else None
    matched_count = sum(token in best_tokens for token in claim_tokens)
    if coverage < 0.5 or matched_count < 2:
        reason = f"Only {coverage:.0%} of claim content tokens match the best evidence."
        return {"claim": claim, "verdict": "not_supported", "evidence": evidence, "reason": reason}

    claim_negation = bool(set(claim_tokens) & NEGATIONS)
    evidence_negation = bool(set(best_tokens) & NEGATIONS)
    if claim_negation != evidence_negation:
        return {"claim": claim, "verdict": "not_supported", "evidence": best_sentence,
                "reason": "Negation differs between the claim and evidence."}

    claim_numbers = set(re.findall(r"\d+", claim.lower()))
    evidence_numbers = set(re.findall(r"\d+", best_sentence.lower()))
    if claim_numbers - evidence_numbers:
        return {"claim": claim, "verdict": "not_supported", "evidence": best_sentence,
                "reason": "The claim includes a number absent from the evidence."}

    evidence_tokens = set(best_tokens)
    if ((evidence_tokens & CONDITIONS) - set(claim_tokens)) or (evidence_numbers - claim_numbers):
        return {"claim": claim, "verdict": "partially_supported", "evidence": best_sentence,
                "reason": "The evidence includes a condition or number omitted by the claim."}

    if coverage >= 0.8:
        return {"claim": claim, "verdict": "supported", "evidence": best_sentence,
                "reason": f"{coverage:.0%} of claim content tokens match the evidence; no conflict found."}
    return {"claim": claim, "verdict": "partially_supported", "evidence": best_sentence,
            "reason": f"{coverage:.0%} of claim content tokens match the evidence."}


def check_answer(reference, answer):
    """Check each answer claim against the reference text."""
    return [check_claim(reference, claim) for claim in split_claims(answer)]


def overall_verdict(results):
    """Summarize claim verdicts and return counts for each category."""
    counts = {verdict: sum(item["verdict"] == verdict for item in results)
              for verdict in ("supported", "partially_supported", "not_supported")}
    if not results:
        verdict = "no_claims"
    elif counts["not_supported"]:
        verdict = "not_grounded"
    elif counts["partially_supported"]:
        verdict = "partially_grounded"
    else:
        verdict = "grounded"
    return {"verdict": verdict, **counts, "total": len(results)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", help="Path to the reference policy text")
    parser.add_argument("--answer", help="Path to the answer text")
    parser.add_argument("--demo", action="store_true", help="Run built-in examples")
    args = parser.parse_args()

    if args.demo:
        from examples import CASES, REFERENCE
        output = {name: {"overall": overall_verdict(results), "claims": results}
                  for name, case in CASES.items()
                  for results in [check_answer(REFERENCE, case["answer"])]}
    elif args.reference and args.answer:
        results = check_answer(Path(args.reference).read_text(encoding="utf-8"),
                               Path(args.answer).read_text(encoding="utf-8"))
        output = {"overall": overall_verdict(results), "claims": results}
    else:
        parser.error("provide --demo or both --reference and --answer")
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
