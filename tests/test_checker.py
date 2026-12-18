import unittest

from grounded_checker.checker import check_answer, check_claim, split_sentences


REFERENCE = (
    "Customers may request a refund within 30 days of purchase. "
    "Refunds are returned to the original payment method. "
    "Digital gift cards are non-refundable."
)


class CheckerTests(unittest.TestCase):
    def test_splits_answer_into_claims(self):
        self.assertEqual(
            split_sentences("First claim. Second claim!"),
            ["First claim.", "Second claim!"],
        )

    def test_supported_claim(self):
        result = check_claim(
            "Customers may request a refund within 30 days of purchase.", REFERENCE
        )
        self.assertEqual(result.verdict, "SUPPORTED")
        self.assertTrue(result.evidence)

    def test_unsupported_claim(self):
        result = check_claim("Refunds are approved instantly within 90 days.", REFERENCE)
        self.assertEqual(result.verdict, "NOT_SUPPORTED")

    def test_numeric_detail_is_partial(self):
        result = check_claim(
            "Refunds are returned within 2 business days to the original payment method.",
            REFERENCE,
        )
        self.assertEqual(result.verdict, "PARTIALLY_SUPPORTED")

    def test_missing_required_fact(self):
        result = check_answer(
            REFERENCE,
            "Customers may request a refund within 30 days of purchase.",
            required_facts=["Digital gift cards are non-refundable."],
        )
        self.assertEqual(len(result["missing_required_facts"]), 1)


if __name__ == "__main__":
    unittest.main()
