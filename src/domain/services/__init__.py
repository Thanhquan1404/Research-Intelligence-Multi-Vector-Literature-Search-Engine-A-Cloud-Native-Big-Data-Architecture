"""Pure domain services for IMRaD classification, tree assembly, and quality verification."""

from __future__ import annotations

from src.domain.services.arxiv_document_quality_auditor import (
    audit_fresh_document,
    is_audit_garbage_heading,
    norm_audit_heading,
)
from src.domain.services.arxiv_quality_gate_evaluator import (
    apply_post_filters,
    evaluate_quality,
    is_definitely_garbage_heading,
    make_gate_result,
    post_filter_abstract,
    post_filter_garbage,
)
from src.domain.services.arxiv_section_tree_builder import (
    SCHEMA_VERSION,
    build_arxiv_json,
    extract_abstract_from_pdf_text,
    extract_references_raw,
    is_abstract_heading,
    is_text_heading,
    strip_numbering,
    walk_sections,
)
from src.domain.services.imrad_section_role_classifier import (
    SECTION_ROLES,
    SectionRoleMapper,
    normalize_header,
    partition_sections,
    resolve_tree,
    unmerge_heading,
)
from src.domain.services.paper_embedding_aggregator import (
    PaperEmbeddingAggregator,
)
from src.domain.services.paper_nlp_text_preprocessor import (
    PaperNlpTextPreprocessor,
)
from src.domain.services.paper_text_quality_gate_evaluator import (
    PaperTextQualityGateEvaluator,
    TextQualityGateResult,
)
from src.domain.services.semantic_similarity_chunker import (
    SemanticSimilarityChunker,
)
from src.domain.services.vector_mathematical_integrity_gate import (
    VectorIntegrityGateResult,
    VectorMathematicalIntegrityGate,
)

__all__ = [
    "PaperEmbeddingAggregator",
    "PaperNlpTextPreprocessor",
    "PaperTextQualityGateEvaluator",
    "SCHEMA_VERSION",
    "SECTION_ROLES",
    "SectionRoleMapper",
    "SemanticSimilarityChunker",
    "TextQualityGateResult",
    "VectorIntegrityGateResult",
    "VectorMathematicalIntegrityGate",
    "apply_post_filters",
    "audit_fresh_document",
    "build_arxiv_json",
    "evaluate_quality",
    "extract_abstract_from_pdf_text",
    "extract_references_raw",
    "is_abstract_heading",
    "is_audit_garbage_heading",
    "is_definitely_garbage_heading",
    "is_text_heading",
    "make_gate_result",
    "norm_audit_heading",
    "normalize_header",
    "partition_sections",
    "post_filter_abstract",
    "post_filter_garbage",
    "resolve_tree",
    "strip_numbering",
    "unmerge_heading",
    "walk_sections",
]
