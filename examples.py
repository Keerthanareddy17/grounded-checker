"""Small examples used by the demo and tests."""

REFERENCE = (
    "Customers may request a refund within 30 days of purchase. "
    "Refunds are available only for unused items in their original packaging. "
    "Refunds are processed to the original payment method. "
    "Sale items are not eligible for a refund."
)

CASES = {
    "supported": {
        "answer": "Refunds are processed to the original payment method.",
        "expected": ["supported"],
    },
    "unsupported": {
        "answer": "Customers receive a complimentary gift card.",
        "expected": ["not_supported"],
    },
    "drops_only": {
        "answer": "Refunds are available for unused items in their original packaging.",
        "expected": ["partially_supported"],
    },
    "contradiction": {
        "answer": "Sale items are eligible for a refund.",
        "expected": ["not_supported"],
    },
    "wrong_number": {
        "answer": "Customers may request a refund within 60 days of purchase.",
        "expected": ["not_supported"],
    },
    "mixed": {
        "answer": "Refunds are processed to the original payment method. "
                  "You also get a free gift card.",
        "expected": ["supported", "not_supported"],
    },
}

LIMIT_CASES = {
    "synonym_may_can": (
        "Customers may cancel an order.", "Customers can cancel an order.", "supported", True,
    ),
    "stopword_overstatement": (
        "Customers may request a refund within 30 days.",
        "Customers will get a refund within 30 days.", "supported", False,
    ),
    "digits_words": (
        "Returns are accepted within 30 days.", "Returns are accepted within thirty days.",
        "partially_supported", False,
    ),
    "business_calendar": (
        "We respond within 5 business days.", "We respond within 5 calendar days.",
        "partially_supported", False,
    ),
}
