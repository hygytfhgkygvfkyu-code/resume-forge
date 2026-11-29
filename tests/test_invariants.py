"""Regression tests for the four failures this project actually hit."""
from __future__ import annotations

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from resumeforge.metrics import Measurer  # noqa: E402
from resumeforge.textboxes import TextBox, find_textbox, sync_branches  # noqa: E402
from resumeforge.verify import (  # noqa: E402
    check_branch_parity,
    check_fit,
    check_shapes_in_runs,
    check_style_collapse,
)
from tests.builders import alternate, body_with, paragraph, two_tone_paragraph  # noqa: E402


class ShapePlacementTest(unittest.TestCase):
    """A shape appended to a paragraph instead of a run vanishes in Word."""

    def test_valid_placement_passes(self):
        root = body_with(alternate([paragraph("校园经历")]), in_run=True)
        self.assertEqual(check_shapes_in_runs(root), [])

    def test_paragraph_level_shape_is_flagged(self):
        root = body_with(alternate([paragraph("校园经历")]), in_run=False)
        problems = check_shapes_in_runs(root)
        self.assertEqual(len(problems), 1)
        self.assertEqual(problems[0].kind, "shape-not-in-run")


class BranchParityTest(unittest.TestCase):
    """Editing only the DrawingML branch leaves stale text in WPS."""

    def test_mismatch_is_reported(self):
        root = body_with(alternate(
            [paragraph("新内容")], fallback_paras=[paragraph("旧内容")]
        ))
        problems = check_branch_parity(root)
        self.assertEqual(len(problems), 1)
        self.assertEqual(problems[0].kind, "branch-mismatch")

    def test_sync_repairs_the_fallback(self):
        root = body_with(alternate(
            [paragraph("新内容")], fallback_paras=[paragraph("旧内容")]
        ))
        sync_branches(root)
        self.assertEqual(check_branch_parity(root), [])


class FitTest(unittest.TestCase):
    """Text that needs more lines than the box has spills over the next section."""

    def setUp(self):
        self.measurer = Measurer()

    def test_overflow_is_flagged(self):
        root = body_with(alternate([paragraph("国" * 180)], height=71.4))
        problems = check_fit(root, self.measurer)
        self.assertEqual(len(problems), 1)
        self.assertEqual(problems[0].kind, "overflow")

    def test_fitting_text_passes(self):
        root = body_with(alternate([paragraph("国" * 100)], height=71.4))
        self.assertEqual(check_fit(root, self.measurer), [])


class StyleCollapseTest(unittest.TestCase):
    """A two-tone line (blue role + dark note) must not go flat after an edit."""

    def test_collapsed_style_is_reported(self):
        before = body_with(alternate(
            [two_tone_paragraph("2025.06–至今　红韵西柏坡负责人", "：主导招新，负责公众号运营")]
        ))
        after = body_with(alternate(
            [paragraph("2025.06–至今　红韵西柏坡负责人：主导招新，负责公众号运营")]
        ))
        problems = check_style_collapse(before, after)
        self.assertEqual(len(problems), 1)
        self.assertEqual(problems[0].kind, "style-collapsed")


class EditTest(unittest.TestCase):
    """set_text keeps the first run's formatting and drops the rest."""

    def test_set_text_preserves_first_run(self):
        root = body_with(alternate([two_tone_paragraph("头", "尾")]))
        box = find_textbox(root, "头")
        self.assertIsInstance(box, TextBox)
        self.assertTrue(box.set_text(0, "整行替换"))
        p = box.paragraph(0)
        runs = p.findall("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}r")
        self.assertEqual(len(runs), 1)
        colour = runs[0].find(
            "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}rPr/"
            "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}color"
        )
        self.assertEqual(
            colour.get("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}val"),
            "64779A",
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)

