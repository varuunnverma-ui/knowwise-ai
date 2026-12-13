from django.test import SimpleTestCase

from .engine import DEMONSTRATED, MISCONCEPTION, NOT_DEMONSTRATED, ConceptSpec, analyze
from .scoring import coverage, priority

REDUNDANCY = ConceptSpec(
    id=1, name="Redundancy",
    explanation="Redundancy means the same piece of data is stored in several places. It wastes space and can leave inconsistent copies.",
    keywords=["redundancy", "duplicate data", "same information", "repeated data"],
    rules=[("makes queries faster", "Normalization mainly reduces redundancy.")],
)
UPDATE = ConceptSpec(
    id=2, name="Update anomaly",
    explanation="An update anomaly happens when repeated data must be changed in many rows. If one copy is missed the data becomes inconsistent.",
    keywords=["update anomaly", "inconsistent", "inconsistency"],
)


class EngineTests(SimpleTestCase):
    def status(self, text, spec):
        return analyze(text, [spec])[0].status

    def test_paraphrase_is_demonstrated(self):
        self.assertEqual(self.status("Normalization avoids storing the same information repeatedly.", REDUNDANCY), DEMONSTRATED)

    def test_missing_concept(self):
        self.assertEqual(self.status("Normalization avoids storing the same information repeatedly.", UPDATE), NOT_DEMONSTRATED)

    def test_irrelevant_and_empty(self):
        self.assertEqual(self.status("I like cricket and chai.", REDUNDANCY), NOT_DEMONSTRATED)
        self.assertEqual(self.status("", REDUNDANCY), NOT_DEMONSTRATED)

    def test_misconception_flagged(self):
        self.assertEqual(self.status("Normalization makes queries faster.", REDUNDANCY), MISCONCEPTION)

    def test_rejected_misconception_not_flagged(self):
        self.assertNotEqual(self.status("It is a myth that normalization makes queries faster.", REDUNDANCY), MISCONCEPTION)
        self.assertNotEqual(self.status("Normalization does not make queries faster.", REDUNDANCY), MISCONCEPTION)

    def test_coverage_formula_from_guide(self):
        self.assertEqual(coverage([(1, 1.0), (1, 0.5), (1, 0), (1, 0)]), 37.5)
        self.assertEqual(coverage([]), 0.0)

    def test_priority_bands(self):
        self.assertEqual([priority(x) for x in (10, 50, 75)], ["high", "medium", "low"])
