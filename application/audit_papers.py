"""Use case: audit processed ``v0.3.x`` paper JSON trees against v5 quality checks."""

from __future__ import annotations

from collections import Counter
from typing import Any

from domain.ports import DocumentRepositoryPort
from domain.quality_gate import audit_fresh_document, is_audit_garbage_heading
from shared.config import Settings, get_settings


class AuditPapersUseCase:
    """Inspect processed ``v0.3.2-arxiv`` documents for structural and encoding regressions."""

    def __init__(
        self,
        repo: DocumentRepositoryPort,
        settings: Settings | None = None,
    ) -> None:
        self._repo = repo
        self._settings = settings or get_settings()

    def audit_single_paper(self, arxiv_id: str) -> dict[str, Any] | None:
        """Build a detailed body-heading audit view for a single ``arxiv_id``."""
        doc = self._repo.load_v03_document(arxiv_id)
        if not doc:
            return None
        rows: list[dict[str, Any]] = []
        for key, node in doc.get("body", {}).items():
            sr = node.get("section_role") or {}
            content = node.get("knowledge", "")
            heading = node.get("heading", "")
            is_garbage = sr.get("canonical_role") == "other" and is_audit_garbage_heading(
                heading, content
            )
            rows.append(
                {
                    "key": key,
                    "heading": heading,
                    "role": sr.get("canonical_role", "-"),
                    "chars": len(content),
                    "is_garbage": is_garbage,
                }
            )
        return {
            "arxiv_id": arxiv_id,
            "schema_version": doc.get("schema_version"),
            "abstract_chars": len(doc["front_matter"]["abstract"].get("knowledge", "")),
            "body_rows": rows,
        }

    def execute(
        self,
        *,
        include_stale: bool = False,
        max_garbage_examples: int = 20,
    ) -> dict[str, Any]:
        """Run the Audit v5 pass across processed paper directories."""
        schema_prefix = self._settings.current_schema_prefix
        fresh_docs: list[tuple[str, dict[str, Any]]] = []
        stale_docs: list[tuple[str, str]] = []

        for paper_dir in self._repo.list_processed_paper_dirs():
            aid = paper_dir.name
            v03_path = paper_dir / "v0.3.json"
            if not v03_path.exists():
                continue
            doc = self._repo.load_v03_document(aid)
            if doc is None:
                stale_docs.append((aid, "invalid-json"))
                continue
            schema = str(doc.get("schema_version", "missing"))
            if schema.startswith(schema_prefix):
                fresh_docs.append((aid, doc))
            else:
                stale_docs.append((aid, schema))
                if include_stale:
                    fresh_docs.append((aid, doc))

        issues: Counter[str] = Counter()
        paper_issues: dict[str, list[str]] = {}
        garbage_examples: list[tuple[str, str, int]] = []
        real_other_examples: list[tuple[str, str, int]] = []

        for aid, doc in fresh_docs:
            finding = audit_fresh_document(aid, doc)
            for issue_type in finding["issue_types"]:
                issues[issue_type] += 1
            if finding["issue_details"]:
                paper_issues[aid] = finding["issue_details"]
            for ex in finding["garbage_examples"]:
                if len(garbage_examples) < max_garbage_examples:
                    garbage_examples.append(ex)
            real_other_examples.extend(finding["real_other_examples"])

        total_fresh = len(fresh_docs)
        error_pct = round(100 * len(paper_issues) / max(total_fresh, 1), 1)
        return {
            "schema_prefix": schema_prefix,
            "total_fresh": total_fresh,
            "stale_docs": stale_docs,
            "issues": dict(issues.most_common()),
            "paper_issues": paper_issues,
            "garbage_examples": garbage_examples,
            "real_other_examples": real_other_examples,
            "error_pct": error_pct,
            "passed": total_fresh == 0 or error_pct < 10.0,
        }
