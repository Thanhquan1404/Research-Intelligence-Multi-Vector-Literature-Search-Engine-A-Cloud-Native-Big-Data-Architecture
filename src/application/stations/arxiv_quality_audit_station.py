"""Pipeline Station 4: Inspects processed papers against Audit v5 quality checks."""

from __future__ import annotations

from collections import Counter
from typing import Any

from src.application.stations.pipeline_station_protocol import StationResult
from src.domain.repositories.arxiv_paper_repository_port import DocumentRepositoryPort
from src.domain.services.arxiv_document_quality_auditor import (
    audit_fresh_document,
    is_audit_garbage_heading,
)


class ArxivQualityAuditStation:
    """Station auditing processed v0.3.2-arxiv documents for regressions."""

    def __init__(
        self,
        repo: DocumentRepositoryPort,
        schema_prefix: str = "0.3.2",
        target_error_rate_pct: float = 10.0,
        max_garbage_examples: int = 20,
        include_stale: bool = False,
    ) -> None:
        self._repo = repo
        self._schema_prefix = schema_prefix
        self._target_error_rate_pct = target_error_rate_pct
        self._max_garbage_examples = max_garbage_examples
        self._include_stale = include_stale

    @property
    def station_name(self) -> str:
        return "quality_audit"

    def audit_single_paper(self, arxiv_id: str) -> dict[str, Any] | None:
        """Build a detailed body-heading audit view for a single arxiv_id."""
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

    def execute(self) -> StationResult:
        """Run the Audit v5 pass across processed paper directories."""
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
            if schema.startswith(self._schema_prefix):
                fresh_docs.append((aid, doc))
            else:
                stale_docs.append((aid, schema))
                if self._include_stale:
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
                if len(garbage_examples) < self._max_garbage_examples:
                    garbage_examples.append(ex)
            real_other_examples.extend(finding["real_other_examples"])

        total_fresh = len(fresh_docs)
        error_pct = round(100 * len(paper_issues) / max(total_fresh, 1), 1)
        passed = error_pct < self._target_error_rate_pct

        details = {
            "schema_prefix": self._schema_prefix,
            "total_fresh": total_fresh,
            "total_stale": len(stale_docs),
            "clean_count": total_fresh - len(paper_issues),
            "error_pct": error_pct,
            "target_pct": self._target_error_rate_pct,
            "passed": passed,
            "issues": dict(issues),
            "paper_issues": paper_issues,
            "garbage_examples": garbage_examples,
            "real_other_count": len(real_other_examples),
        }

        return StationResult(
            station_name=self.station_name,
            status="OK" if passed else "WARNING",
            details=details,
        )
