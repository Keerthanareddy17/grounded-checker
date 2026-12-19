import pytest

from examples import CASES, LIMIT_CASES, REFERENCE
from grounded_checker import check_answer, normalize, overall_verdict, split_claims


@pytest.mark.parametrize("name,case", CASES.items())
def test_example_verdicts(name, case):
    result = check_answer(REFERENCE, case["answer"])
    assert [item["verdict"] for item in result] == case["expected"], name


@pytest.mark.parametrize("name,case", LIMIT_CASES.items())
def test_known_limit_actual_results(name, case):
    reference, answer, actual_verdict, is_correct = case
    result = check_answer(reference, answer)[0]
    assert result["verdict"] == actual_verdict, name
    if name == "synonym_may_can":
        assert is_correct  # Supported is correct: this is a valid equivalent phrasing.
    if name == "stopword_overstatement":
        assert not is_correct  # Dropping may/will makes this overstatement appear supported.
    if name == "business_calendar":
        assert not is_correct  # Correct verdict is not_supported; partial is a known limitation.


REGRESSION_REFERENCE = (
    "Opened items cannot be returned. Shipping fees are non-refundable. "
    "Refunds are issued within 30 days."
)


@pytest.mark.parametrize("answer", [
    "Opened items can be returned.",
    "Shipping fees are refundable.",
    "Refunds aren't issued within 30 days.",
    "Shipping is free.",
    "Refunds are issued within 30.5 days.",
])
def test_regression_claims_not_supported(answer):
    result = check_answer(REGRESSION_REFERENCE, answer)
    assert len(result) == 1
    assert result[0]["verdict"] == "not_supported"


def test_decimal_does_not_split_claim():
    assert split_claims("Refunds are issued within 30.5 days.") == [
        "Refunds are issued within 30.5 days"
    ]


def test_business_survives_normalization():
    assert normalize("business") == ["business"]


def test_empty_results_have_no_claims_verdict():
    assert overall_verdict([]) == {
        "verdict": "no_claims",
        "supported": 0,
        "partially_supported": 0,
        "not_supported": 0,
        "total": 0,
    }


def test_bullet_lines_split_and_strip_markers():
    answer = (
        "- Refunds are processed to the original payment method\n"
        "- You also get a free gift card"
    )
    results = check_answer(REFERENCE, answer)
    assert [item["verdict"] for item in results] == ["supported", "not_supported"]
    assert [item["claim"] for item in results] == [
        "Refunds are processed to the original payment method",
        "You also get a free gift card",
    ]


@pytest.mark.parametrize(("results", "expected"), [
    ([{"verdict": "supported"}], "grounded"),
    ([{"verdict": "supported"}, {"verdict": "partially_supported"}], "partially_grounded"),
    ([{"verdict": "not_supported"}], "not_grounded"),
])
def test_overall_verdict_outcomes(results, expected):
    assert overall_verdict(results)["verdict"] == expected


@pytest.mark.parametrize("claim", [
    "Opened items can't be returned.",
    "Opened items aren't returned.",
    "Opened items won't be returned.",
    "Non-refundable items cannot be returned.",
])
def test_negation_forms_are_recognized(claim):
    assert check_answer("Opened items can be returned.", claim)[0]["verdict"] == "not_supported"
