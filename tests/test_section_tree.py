"""Unit tests for domain section-tree building, table extraction, and v0.3.2 output."""

from __future__ import annotations

import unittest

from src.domain.entities.hierarchical_paper_section import Section
from src.domain.services.arxiv_section_tree_builder import (
    SCHEMA_VERSION,
    build_arxiv_json,
    build_tree,
    extract_abstract_from_pdf_text,
    extract_references_raw,
    extract_tables_from_text,
    is_abstract_heading,
    strip_numbering,
)


class SectionTreeTests(unittest.TestCase):
    def test_strip_numbering_and_abstract_heading_detection(self) -> None:
        self.assertEqual(strip_numbering("1.2. Method Overview"), "Method Overview")
        self.assertEqual(strip_numbering("IV. Experiments"), "Experiments")
        self.assertTrue(is_abstract_heading("ABSTRACT"))
        self.assertTrue(is_abstract_heading("1. Abstract\u200b"))
        self.assertTrue(is_abstract_heading("Abstract and Keywords"))
        self.assertTrue(is_abstract_heading("Abstract (Extended)"))
        self.assertFalse(is_abstract_heading("1. Introduction"))

    def test_build_tree_nests_levels(self) -> None:
        flat = [
            Section(level=1, heading="1 Introduction", content="Intro"),
            Section(level=2, heading="1.1 Motivation", content="Why"),
            Section(level=1, heading="2 Methods", content="How"),
        ]
        roots = build_tree(flat)
        self.assertEqual(len(roots), 2)
        self.assertEqual(len(roots[0].subsections), 1)
        self.assertEqual(roots[0].subsections[0].heading, "1.1 Motivation")

    def test_extract_tables_from_text_replaces_dense_table_blocks(self) -> None:
        text = "\n".join([
            "Prose before.",
            "ModelA      91.2      88.4      77.5      12.3 ms",
            "ModelB      92.5      89.1      78.0      11.8 ms",
            "ModelC      94.0      90.2      80.1      10.4 ms",
            "Prose after.",
        ])
        clean, tables = extract_tables_from_text(text)
        self.assertEqual(len(tables), 1)
        self.assertIn("[TABLE_1]", clean)
        self.assertEqual(tables[0]["row_count"], 3)

    def test_build_arxiv_json_suppresses_duplicate_abstract_subtrees(self) -> None:
        abstract_text = "A" * 120
        sections = [
            Section(level=1, heading="1 Abstract", content="Duplicate abstract text"),
            Section(level=1, heading="2 Introduction", content="Intro text"),
            Section(level=2, heading="2.1 Abstract Summary", content="Nested abstract"),
        ]
        doc = build_arxiv_json(
            doc_id="arxiv_2611.00001v1",
            title="Test Paper",
            authors=["Alice", "Bob"],
            abstract=abstract_text,
            primary_category="cs.AI",
            sections=sections,
            references_raw="[1] Someone 2026.",
        )
        self.assertEqual(doc["schema_version"], SCHEMA_VERSION)
        self.assertNotIn("1 Abstract", doc["body"])
        self.assertIn("2 Introduction", doc["body"])
        self.assertNotIn("2.1 Abstract Summary", doc["body"]["2 Introduction"]["subsections"])
        self.assertIn("References", doc["back_matter"])

    def test_extract_abstract_and_references_fallbacks(self) -> None:
        txt = "Title\nAbstract\nFirst sentence of abstract.\nSecond line.\n1. Introduction\nBody text.\nReferences\n[1] Doe."
        self.assertEqual(extract_abstract_from_pdf_text(txt), "First sentence of abstract. Second line.")
        self.assertEqual(extract_references_raw(txt), "[1] Doe.")


if __name__ == "__main__":
    unittest.main()
