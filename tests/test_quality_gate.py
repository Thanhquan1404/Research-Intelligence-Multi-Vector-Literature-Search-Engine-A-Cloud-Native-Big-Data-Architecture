"""Unit tests for domain quality gate, post-filters, and audit checks."""

from __future__ import annotations

import unittest

from src.domain.entities.hierarchical_paper_section import Section
from src.domain.services.arxiv_document_quality_auditor import audit_fresh_document
from src.domain.services.arxiv_quality_gate_evaluator import (
    apply_post_filters,
    evaluate_quality,
    is_definitely_garbage_heading,
)
from src.domain.services.arxiv_section_tree_builder import build_arxiv_json
from src.domain.services.imrad_section_role_classifier import (
    SectionRoleMapper,
    resolve_tree,
)


def _make_imrad_doc() -> tuple[dict, list[Section], str]:
    sections = [
        Section(level=1, heading="1 Introduction", content="Intro " * 100),
        Section(level=1, heading="2 Method", content="Method " * 100),
        Section(level=1, heading="3 Results", content="Results " * 100),
        Section(level=1, heading="4 Conclusion", content="Conclusion " * 100),
    ]
    full_text = "\n".join(f"{s.heading}\n{s.content}" for s in sections)
    doc = build_arxiv_json(
        doc_id="arxiv_2611.10001v1",
        title="Well-Structured Paper",
        authors=["Jane Doe"],
        abstract="This paper investigates structured arXiv extraction cleanly. " * 4,
        primary_category="cs.AI",
        sections=sections,
    )
    resolve_tree(doc["body"], SectionRoleMapper())
    return doc, sections, full_text


class QualityGateTests(unittest.TestCase):
    def test_post_filter_keeps_appendix_and_drops_garbage(self) -> None:
        self.assertFalse(is_definitely_garbage_heading("A. Proof of Theorem 1"))
        self.assertFalse(is_definitely_garbage_heading("II. Extended Evaluation"))
        self.assertTrue(is_definitely_garbage_heading("Department of Computer Science"))
        self.assertTrue(is_definitely_garbage_heading("ETHICSSTATEMENT"))
        self.assertTrue(is_definitely_garbage_heading("5 H9 (transfer, 2"))

    def test_evaluate_quality_accepts_complete_imrad_paper(self) -> None:
        doc, sections, full_text = _make_imrad_doc()
        gate = evaluate_quality(doc, sections, full_text)
        self.assertEqual(gate.status, "accepted")
        self.assertEqual(gate.validation_reasons, [])
        self.assertTrue(gate.metrics["imrad_compliant"])

    def test_evaluate_quality_quarantines_short_or_empty_papers(self) -> None:
        doc, sections, _ = _make_imrad_doc()
        short_gate = evaluate_quality(doc, sections, "too short")
        self.assertEqual(short_gate.status, "quarantined")
        self.assertIn("EXTRACTED_TEXT_TOO_SHORT", short_gate.validation_reasons)

        empty_gate = evaluate_quality(doc, [], "x" * 2000)
        self.assertEqual(empty_gate.status, "quarantined")
        self.assertIn("NO_SECTIONS_DETECTED", empty_gate.validation_reasons)

    def test_apply_post_filters_and_audit_fresh_document(self) -> None:
        doc, _, _ = _make_imrad_doc()
        doc["body"]["University of Somewhere"] = {
            "id": "sec_99",
            "heading": "University of Somewhere",
            "level": 1,
            "knowledge": "Author affiliation text",
            "assets": [],
            "subsections": {},
            "section_role": {"canonical_role": "other", "role_group": "other"},
        }
        pre_audit = audit_fresh_document("2611.10001v1", doc)
        self.assertIn("GARBAGE_HEADING_TOP_LEVEL", pre_audit["issue_types"])

        n_abs, n_garb = apply_post_filters(doc)
        self.assertEqual((n_abs, n_garb), (0, 1))
        post_audit = audit_fresh_document("2611.10001v1", doc)
        self.assertEqual(post_audit["issue_types"], [])

    def test_audit_detects_truncated_heading(self) -> None:
        doc, _, _ = _make_imrad_doc()
        doc["body"]["5. Analysis of"] = {
            "id": "sec_5",
            "heading": "5. Analysis of",
            "level": 1,
            "knowledge": "Some content",
            "assets": [],
            "subsections": {},
            "section_role": {"canonical_role": "other", "role_group": "other"},
        }
        finding = audit_fresh_document("2611.10001v1", doc)
        self.assertIn("TRUNCATED_HEADING", finding["issue_types"])


if __name__ == "__main__":
    unittest.main()
