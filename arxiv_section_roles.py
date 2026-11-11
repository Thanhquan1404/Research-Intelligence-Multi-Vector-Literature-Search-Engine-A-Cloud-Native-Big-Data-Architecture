#!/usr/bin/env python3
"""Section-role mapping for arXiv papers. v1.6 — abstract + appendix coverage."""
from __future__ import annotations

import re
from typing import Any


SECTION_ROLES: dict[str, Any] = {
    "version": "1.6.0-arxiv",

    "role_group": {
        "abstract": "other", "introduction": "background",
        "related_work": "background", "background": "background",
        "methods": "method", "experiment": "method",
        "results": "result", "discussion": "conclusion",
        "conclusion": "conclusion", "limitations": "conclusion",
        "future_work": "conclusion", "appendix": "other",
        "acknowledgments": "other", "references": "other",
        "metadata": "other", "other": "other",
    },

    "aliases": {
        "abstract": {
            "abstract", "abstract and keywords",
        },
        "introduction": {
            "introduction", "intro", "motivation", "motivations", "objectives",
            "aim", "aims", "goal", "goals", "problem statement", "problem definition",
            "overview", "paper overview", "contributions", "introduction and motivation",
            "background and motivation", "motivation and background",
            "preamble", "opening",
        },
        "related_work": {
            "related work", "related works", "related research", "prior work",
            "previous work", "literature review", "literature",
            "state of the art", "state-of-the-art",
            "background and related work", "related work and background",
            "survey of related work", "related literature",
            "prior research", "existing work",
        },
        "background": {
            "background", "preliminaries", "preliminary", "preliminary background",
            "background and preliminaries", "theoretical background",
            "problem setting", "problem setup", "notation",
            "notation and preliminaries", "mathematical background",
        },
        "methods": {
            "method", "methods", "methodology", "methodologies",
            "approach", "approaches", "proposed method", "proposed approach",
            "proposed framework", "proposed model", "proposed system",
            "our approach", "our method", "our framework", "our model",
            "the proposed method", "the proposed approach",
            "the proposed framework", "the proposed model", "the proposed system",
            "framework", "model", "models", "architecture",
            "model architecture", "network architecture",
            "system", "system design", "implementation", "implementation details",
            "materials and methods", "materials", "procedure", "procedures",
            "algorithm", "algorithms", "technique", "techniques",
            "training", "training details", "training procedure",
            "hyperparameters", "problem formulation", "formulation",
            "theory", "theoretical framework", "theoretical analysis",
            "theoretical results", "mathematical formulation",
            "cache", "caching",
            "construction", "invocation", "compilation",
            "semantic functions", "reasoning caching",
            "design", "model design", "architecture design",
            "framework overview", "system overview",
            "the method", "the model", "the system", "the framework",
            "solution", "our solution", "technical approach",
            "solution overview", "proposed solution",
            "data collection", "data collection and processing",
            "data processing", "data preprocessing",
        },
        "experiment": {
            "experiment", "experiments", "experimental setup",
            "experimental settings", "experimental evaluation",
            "experimental design", "experimental protocol", "experimental methodology",
            "evaluation setup", "evaluation protocol", "evaluation metrics",
            "benchmark", "benchmarks", "benchmark setup",
            "datasets", "dataset", "data", "data collection", "data preprocessing",
            "setup", "metrics", "implementation and setup",
        },
        "results": {
            "results", "result", "findings", "experimental results",
            "empirical results", "empirical evaluation", "empirical analysis",
            "empirical study", "empirical investigation",
            "main results", "main findings", "key results", "key findings",
            "main theorem", "main theorems",
            "numerical results", "numerical experiments", "numerical evaluation",
            "evaluation", "evaluations", "performance", "performance evaluation",
            "analysis", "analyses", "quantitative results", "qualitative results",
            "ablation", "ablations", "ablation study", "ablation studies",
            "case study", "case studies", "comparison", "comparisons",
            "experiments and results", "results and analysis",
            "evaluation results", "experimental analysis", "experimental study",
            "observations", "empirical observations", "key observations",
            "experimental findings", "empirical findings",
            "adoption analysis", "entity-level analysis", "server-level analysis",
            "results and discussion", "discussion of results",
        },
        "discussion": {
            "discussion", "discussions", "general discussion",
            "results and discussion", "discussion and analysis",
            "discussion of results", "interpretation", "implications",
            "analysis and discussion",
            "broader impact", "societal impact", "ethical considerations",
            "broader implications", "societal implications",
            "reflections", "reflections and discussion",
        },
        "conclusion": {
            "conclusion", "conclusions", "concluding remarks",
            "concluding discussion", "closing remarks", "final remarks",
            "summary", "summary and conclusions", "summary and outlook",
            "summary and future work", "summary of contributions",
            "conclusions and future work", "conclusion and future work",
            "conclusions and outlook", "conclusion and outlook",
            "lessons learned", "final thoughts", "closing thoughts",
            "conclusions and lessons",
            "takeaways", "key takeaways", "main takeaways",
            "key lessons", "concluding thoughts",
            "discussion and conclusion", "discussion and conclusions",
            "conclusions and discussion", "conclusions and discussions",
            "discussion, conclusion, and future work",
            "discussion and conclusion and future work",
            "discussion, conclusions, and future work",
            "discussion and limitations", "discussion and future work",
            "discussion, limitations, and future work",
            "conclusion and limitations",
            "limitations and conclusion",
        },
        "limitations": {
            "limitations", "limitation", "limitations and future work",
            "threats to validity", "weaknesses", "constraints and limitations",
        },
        "future_work": {
            "future work", "future research", "future directions",
            "outlook", "open problems", "open questions", "future perspectives",
        },
        "appendix": {
            "appendix", "appendices", "supplementary material",
            "supplementary materials", "supplementary", "supplemental material",
            "additional details", "technical appendix", "technical details",
            "extended analysis", "extra material",
            "proofs", "technical proofs", "supplementary proofs",
            "additional experiments", "additional results", "additional analysis",
            "extra experiments", "extra results",
            "proof of theorem", "proof of proposition", "proof of lemma",
            "supporting information", "supplementary information",
            "extended results",
        },
        "acknowledgments": {
            "acknowledgments", "acknowledgements",
            "acknowledgment", "acknowledgement",
            "acknowledgments and disclosures", "acknowledgements and disclosures",
        },
        "references": {
            "references", "bibliography", "literature cited",
            "works cited", "citations",
        },
        "metadata": {
            "funding", "funding statement", "conflict of interest",
            "conflicts of interest", "competing interests",
            "data availability", "data availability statement",
            "code availability", "author contributions", "author contribution",
            "ethics statement", "ethics approval", "consent",
            "license", "copyright", "disclosure", "disclosures",
            "declaration of competing interest",
            "reproducibility", "reproducibility statement",
            "data statement", "checklist",
        },
    },

    "patterns": [
        # ── abstract (checked early; high priority) ───────────────
        {"re": r"^abstract\b",                              "role": "abstract", "priority": 85},

        # ── related_work ──────────────────────────────────────────
        {"re": r"\brelated\s+work",                         "role": "related_work", "priority": 70},
        {"re": r"\bstate[\s-]+of[\s-]+the[\s-]+art",        "role": "related_work", "priority": 70},
        {"re": r"\bprior\s+work",                           "role": "related_work", "priority": 70},
        {"re": r"\bliterature\s+review",                    "role": "related_work", "priority": 70},

        # ── methods ───────────────────────────────────────────────
        {"re": r"\bproblem\s+formulation",                              "role": "methods", "priority": 60},
        {"re": r"\bproposed\s+(method|approach|framework|model|system|solution)", "role": "methods", "priority": 60},
        {"re": r"\b(theoretical|theory)\s+(analysis|result|framework|background)", "role": "methods", "priority": 55},
        {"re": r"\bdata\s+(collection|processing)",                     "role": "methods", "priority": 55},
        {"re": r"\bimplementation",                                     "role": "methods", "priority": 50},
        {"re": r"\barchitect",                                          "role": "methods", "priority": 50},
        {"re": r"\b(reasoning|prompt|semantic|response|llm)\s+caching\b", "role": "methods", "priority": 45},
        {"re": r"\b(overview|design)\b",                                "role": "methods", "priority": 40},
        {"re": r"\bframework\b",                                        "role": "methods", "priority": 35},

        # ── results ───────────────────────────────────────────────
        {"re": r"\bexperiments?\b.*\bresults?",             "role": "results", "priority": 80},
        {"re": r"\bresults?\b.*\bexperiments?",             "role": "results", "priority": 80},
        {"re": r"\bmain\s+(results?|theorems?|findings)",   "role": "results", "priority": 75},
        {"re": r"\bkey\s+(results?|findings)",              "role": "results", "priority": 70},
        {"re": r"\bnumerical\s+(results?|experiments?|evaluation)", "role": "results", "priority": 70},
        {"re": r"\bempirical\s+(study|analysis|evaluation|investigation|findings)", "role": "results", "priority": 70},
        {"re": r"\bablation",                               "role": "results", "priority": 60},
        {"re": r"\bcase\s+stud",                            "role": "results", "priority": 60},
        {"re": r"\badoption\s+analysis",                    "role": "results", "priority": 45},
        {"re": r"\bobservations?\b",                        "role": "results", "priority": 45},
        {"re": r"\bfindings?\b",                            "role": "results", "priority": 45},
        {"re": r"\bworked\s+example",                       "role": "results", "priority": 40},
        {"re": r"\bcost\s+breakdown",                       "role": "results", "priority": 40},
        {"re": r"\banalysis\b",                             "role": "results", "priority": 35},

        # ── discussion ────────────────────────────────────────────
        {"re": r"\bresults?\b.*\bdiscussion",               "role": "discussion", "priority": 90},
        {"re": r"\bdiscussion\b.*\bresults?",               "role": "discussion", "priority": 90},
        {"re": r"\b(societal|broader|ethical)\b.*\b(impact|implications?|considerations?)\b", "role": "discussion", "priority": 50},
        {"re": r"\bimplications?\b",                        "role": "discussion", "priority": 30},

        # ── conclusion ────────────────────────────────────────────
        {"re": r"\bdiscussion\b.*\bconclusion",             "role": "conclusion", "priority": 92},
        {"re": r"\bconclusion\b.*\bdiscussion",             "role": "conclusion", "priority": 92},
        {"re": r"\bconclusions?\b.*\bfuture",               "role": "conclusion", "priority": 95},
        {"re": r"\bsummary\s+and\s+(outlook|conclusions?|future)", "role": "conclusion", "priority": 90},
        {"re": r"\bconcluding\s+(remarks?|discussion|thoughts)", "role": "conclusion", "priority": 85},
        {"re": r"\blessons?\s+learned",                     "role": "conclusion", "priority": 45},
        {"re": r"\btakeaways?\b",                           "role": "conclusion", "priority": 45},

        # ── limitations ───────────────────────────────────────────
        {"re": r"\bthreats?\s+to\s+validity",               "role": "limitations", "priority": 85},

        # ── appendix ──────────────────────────────────────────────
        # Single-letter: "A. THEORETICAL GROUNDING", "B. Foo"
        {"re": r"^[A-Z]\.\s+\w",                            "role": "appendix", "priority": 25},
        # Roman numeral: "II. Datacollection", "IV. Foo"
        {"re": r"^(I|II|III|IV|V|VI|VII|VIII|IX|X)\.\s+\w", "role": "appendix", "priority": 22},
        {"re": r"\badditional\s+(experiments?|results?|analysis|details)", "role": "appendix", "priority": 35},
        {"re": r"\bsupplementary\b",                        "role": "appendix", "priority": 30},
        {"re": r"\bproofs?\b",                              "role": "appendix", "priority": 30},
        {"re": r"^[a-z]\.\s+\w",                            "role": "appendix", "priority": 20},

        # ── experiment ────────────────────────────────────────────
        {"re": r"\bbenchmark",                              "role": "experiment", "priority": 40},
        {"re": r"\bdataset",                                "role": "experiment", "priority": 40},

        # ── metadata ──────────────────────────────────────────────
        {"re": r"\breproducibility\b",                      "role": "metadata", "priority": 40},
        {"re": r"\bdata\s+statement",                       "role": "metadata", "priority": 40},
    ],
}


_NUMBERING = re.compile(
    r"""^\s*
        (?:
            (?:section|chapter)\s+\d+  |
            \d+(?:\.\d+)*\.?           |
            [IVXLC]+\.?
        )
        [\s.:)\-]+
    """,
    re.IGNORECASE | re.VERBOSE,
)

def _unmerge_heading(heading: str) -> str:
    """Insert spaces in merged words produced by pypdf.

    Handles:
      - CamelCase: "AttentionMechanism" → "Attention Mechanism"
      - All-caps fused with known IMRaD words:
        "EXPERIMENTALSETUP" → "EXPERIMENTAL SETUP"
        "DATACOLLECTION" → "DATA COLLECTION"
    """
    if not heading:
        return heading
    if heading.count(" ") >= 3:
        return heading

    h = heading

    # 1. CamelCase splits
    h = re.sub(r"([a-z])([A-Z])", r"\1 \2", h)
    h = re.sub(r"([A-Z]{2,})([A-Z][a-z])", r"\1 \2", h)

    # 2. All-caps: insert spaces at known word boundaries
    KNOWN_WORDS = sorted({
        "EXPERIMENTAL", "EXPERIMENTS", "EXPERIMENT",
        "EXPERIMENTAL SETUP", "SETUP",
        "ANALYSIS", "ADOPTION", "COLLECTION",
        "PROCESSING", "PROCESS", "RESULTS", "RESULT",
        "DISCUSSION", "CONCLUSION", "METHOD", "METHODS",
        "BACKGROUND", "INTRODUCTION", "RELATED", "WORK",
        "GROUNDING", "THEORETICAL", "SPECTRAL", "ROUTING",
        "QUERY", "ADAPTIVE", "SPARSE", "ATTENTION",
        "DATACOLLECTION", "DATASETUP",
    }, key=len, reverse=True)

    for word in KNOWN_WORDS:
        if word in h and len(h) > len(word) + 2:
            h = h.replace(word, f" {word} ", 1)

    return " ".join(h.split())


# Add at top of file, near other helpers

def normalize_header(raw: str) -> str:
    h = raw.strip()
    h = _NUMBERING.sub("", h)
    h = h.lower()
    h = re.sub(r"[^\w\s&-]", " ", h)
    return re.sub(r"\s+", " ", h).strip()


class SectionRoleMapper:
    def __init__(self, spec: dict[str, Any] | None = None):
        spec = spec or SECTION_ROLES
        self.role_group: dict[str, str] = spec["role_group"]
        self.aliases: dict[str, set[str]] = {
            role: {normalize_header(a) for a in alts}
            for role, alts in spec["aliases"].items()
        }
        self.patterns = sorted(
            ((re.compile(p["re"], re.IGNORECASE), p["role"], p["priority"])
             for p in spec["patterns"]),
            key=lambda t: -t[2],
        )

    def classify(self, raw_header: str) -> dict[str, Any]:
        raw_header = _unmerge_heading(raw_header)         # NEW
        h = normalize_header(raw_header)
    
        if not h:
            return self._result("other", "fallback")
        for role, alias_set in self.aliases.items():
            if h in alias_set:
                return self._result(role, "exact")
        for regex, role, _ in self.patterns:
            if regex.search(raw_header.lower()):
                return self._result(role, "pattern")
        return self._result("other", "fallback")

    def _result(self, role: str, matched_by: str) -> dict[str, Any]:
        confidence = {"exact": 1.0, "pattern": 0.85,
                      "inherited": 0.75, "fallback": 0.0}[matched_by]
        return {"canonical_role": role,
                "role_group": self.role_group.get(role, "other"),
                "confidence": confidence,
                "matched_by": matched_by}


def resolve_tree(body: dict[str, Any], mapper: SectionRoleMapper) -> dict[str, Any]:
    def annotate_all(nodes: dict[str, Any]) -> None:
        for node in nodes.values():
            node["section_role"] = mapper.classify(node.get("heading", ""))
            annotate_all(node.get("subsections", {}))
    annotate_all(body)

    def bottom_up(node: dict[str, Any]) -> None:
        for child in node.get("subsections", {}).values():
            bottom_up(child)
        if node["section_role"]["canonical_role"] != "other":
            return
        child_roles = {c["section_role"]["canonical_role"]
                       for c in node.get("subsections", {}).values()
                       if c["section_role"]["canonical_role"] != "other"}
        if len(child_roles) == 1:
            node["section_role"] = mapper._result(child_roles.pop(), "inherited")
    for node in body.values():
        bottom_up(node)

    def top_down(node: dict[str, Any], inherited: str | None = None) -> None:
        role = node["section_role"]["canonical_role"]
        if role == "other" and inherited:
            node["section_role"] = mapper._result(inherited, "inherited")
            role = inherited
        for child in node.get("subsections", {}).values():
            top_down(child, role)
    for node in body.values():
        top_down(node)

    return body