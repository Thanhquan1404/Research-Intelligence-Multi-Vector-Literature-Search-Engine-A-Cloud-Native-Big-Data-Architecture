"""Unit tests for IMRaD section-role mapping and tree propagation."""

from __future__ import annotations

import unittest

from src.domain.entities.hierarchical_paper_section import Section
from src.domain.services.imrad_section_role_classifier import (
    SectionRoleMapper,
    normalize_header,
    partition_sections,
    resolve_tree,
    unmerge_heading,
)


class SectionRolesTests(unittest.TestCase):
    def test_unmerge_heading_and_normalize_header(self) -> None:
        self.assertEqual(unmerge_heading("AttentionMechanism"), "Attention Mechanism")
        self.assertEqual(unmerge_heading("RELATEDWORK"), "RELATED WORK")
        self.assertEqual(normalize_header("3.2. Proposed Framework"), "proposed framework")

    def test_classify_exact_and_pattern_roles(self) -> None:
        mapper = SectionRoleMapper()
        intro = mapper.classify("1. Introduction")
        self.assertEqual(intro["canonical_role"], "introduction")
        self.assertEqual(intro["role_group"], "background")
        self.assertEqual(intro["matched_by"], "exact")

        abl = mapper.classify("5.3 Ablation over Cache Size")
        self.assertEqual(abl["canonical_role"], "results")
        self.assertEqual(abl["matched_by"], "pattern")

    def test_resolve_tree_inherits_bottom_up_and_top_down(self) -> None:
        mapper = SectionRoleMapper()
        body = {
            "4 System Internals": {
                "heading": "4 System Internals",
                "knowledge": "Overview",
                "subsections": {
                    "4.1 Implementation Details": {
                        "heading": "4.1 Implementation Details",
                        "knowledge": "Code details",
                        "subsections": {},
                    },
                    "4.2 Helper Buffer": {
                        "heading": "4.2 Helper Buffer",
                        "knowledge": "Buffer details",
                        "subsections": {},
                    },
                },
            }
        }
        resolve_tree(body, mapper)
        parent_role = body["4 System Internals"]["section_role"]
        child2_role = body["4 System Internals"]["subsections"]["4.2 Helper Buffer"]["section_role"]
        self.assertEqual(parent_role["canonical_role"], "methods")
        self.assertEqual(parent_role["matched_by"], "inherited")
        self.assertEqual(child2_role["canonical_role"], "methods")
        self.assertEqual(child2_role["matched_by"], "inherited")

    def test_partition_sections_separates_references(self) -> None:
        mapper = SectionRoleMapper()
        sections = [
            Section(level=1, heading="1 Introduction", content="Intro"),
            Section(level=1, heading="References", content="[1] A. Author"),
        ]
        body, refs = partition_sections(sections, mapper)
        self.assertEqual([s.heading for s in body], ["1 Introduction"])
        self.assertEqual(refs, "[1] A. Author")


if __name__ == "__main__":
    unittest.main()
