import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import text_util


class SplitCriteriaTests(unittest.TestCase):
    def test_header_in_another_case_is_found(self):
        for header in ("Exclusion Criteria:", "EXCLUSION CRITERIA:", "Exclusion criteria:"):
            with self.subTest(header=header):
                inclusion, exclusion = text_util.split_criteria(
                    f"INCLUSION CRITERIA:\n\n* Age >= 2 years\n\n{header}\n\n* Pregnant females"
                )
                self.assertEqual(inclusion, "INCLUSION CRITERIA:\n\n* Age >= 2 years")
                self.assertEqual(exclusion, "Exclusion Criteria:* Pregnant females")

    def test_title_case_header_is_used_before_a_mention_in_the_text(self):
        inclusion, exclusion = text_util.split_criteria(
            "Inclusion Criteria:\n\n* Meets none of the exclusion criteria: see below\n\n"
            "Exclusion Criteria:\n\n* Pregnant females"
        )
        self.assertIn("see below", inclusion)
        self.assertEqual(exclusion, "Exclusion Criteria:* Pregnant females")

    def test_missing_section_is_still_an_error(self):
        with self.assertRaisesRegex(ValueError, "Exclusion Criteria section not found"):
            text_util.split_criteria("Inclusion Criteria:\n\n* Age >= 2 years")


if __name__ == "__main__":
    unittest.main()
