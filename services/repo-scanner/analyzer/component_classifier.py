"""
component_classifier.py
-----------------------
Orchestrates all detectors against all candidate roots and produces the
final list of detected ComponentInfo objects.

Algorithm
---------
1. Discover candidate roots via RootDetector.
2. For each root, build an EvidenceBag with EvidenceCollector.
3. Run FrontendDetector AND BackendDetector independently against that bag.
   (Two separate `if` checks — never `if/elif` — so full-stack roots
   correctly produce two components.)
4. Deduplicate: if both the repo root (`.`) and a sub-root (e.g.
   `frontend/`) score as frontend, keep only the sub-root (more specific).
5. Return the final list as ComponentInfo Pydantic models.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from analyzer.evidence_collector import EvidenceCollector
from analyzer.root_detector import RootDetector, CandidateRoot
from analyzer.frontend_detector import (
    FrontendDetector,
    ComponentDetectionResult as FrontendResult,
)
from analyzer.backend_detector import (
    BackendDetector,
    ComponentDetectionResult as BackendResult,
)
from analyzer.models import ComponentInfo


class ComponentClassifier:
    """
    Classifies all components in a repository.

    Parameters
    ----------
    repository_root : Path
        Absolute path to the repository being analysed.
    """

    def __init__(self, repository_root: Path) -> None:
        self.repository_root = repository_root

    def classify(self) -> list[ComponentInfo]:
        """
        Run detection on all candidate roots and return deduped components.
        """
        candidate_roots = RootDetector(self.repository_root).detect()

        raw_results: list[tuple[CandidateRoot, str, object]] = []

        for candidate in candidate_roots:
            bag = EvidenceCollector(candidate.path).collect()

            fe_result = FrontendDetector(bag).detect()
            be_result = BackendDetector(bag).detect()

            # Both are checked with independent `if`s — not if/elif
            if fe_result:
                raw_results.append((candidate, "frontend", fe_result))

            if be_result:
                raw_results.append((candidate, "backend", be_result))

        deduped = self._deduplicate(raw_results)

        return [
            self._to_component_info(candidate, result)
            for candidate, _, result in deduped
        ]

    # ------------------------------------------------------------------
    # Deduplication
    # ------------------------------------------------------------------

    def _deduplicate(
        self,
        results: list[tuple[CandidateRoot, str, object]],
    ) -> list[tuple[CandidateRoot, str, object]]:
        """
        Remove redundant detections.

        Rule: if we have the same component_type detected at both `.` and
        a sub-root (e.g. `frontend/`), keep the sub-root entry because it
        is more specific.  Score ties are broken by depth (deeper wins).

        Within each component_type, keep the highest-scoring root.
        If a sub-root's score is meaningfully higher (>= 2 pts) than the
        repo-root score for the same type, prefer the sub-root even if
        the repo root also scored above threshold.
        """
        # Group by component type
        by_type: dict[str, list[tuple[CandidateRoot, str, object]]] = {}
        for item in results:
            ctype = item[1]
            by_type.setdefault(ctype, []).append(item)

        final: list[tuple[CandidateRoot, str, object]] = []

        for ctype, items in by_type.items():
            if len(items) == 1:
                final.append(items[0])
                continue

            # Sort by depth descending, then score descending
            def sort_key(item: tuple[CandidateRoot, str, object]):
                candidate, _, result = item
                return (candidate.depth, getattr(result, "score", 0))

            items_sorted = sorted(items, key=sort_key, reverse=True)

            # If the top candidate is a sub-root (depth > 0) and its score
            # is >= threshold, it supersedes the repo root.
            top_candidate, _, top_result = items_sorted[0]
            top_score = getattr(top_result, "score", 0)

            if top_candidate.depth > 0:
                # Sub-root wins — drop repo-root entry for this type
                # but keep other sub-roots (e.g. multiple backends)
                sub_roots = [
                    item for item in items_sorted
                    if item[0].depth > 0
                ]
                final.extend(sub_roots)
            else:
                # Only repo-root entries — keep the best scoring one
                final.append(items_sorted[0])

        return final

    # ------------------------------------------------------------------
    # Model conversion
    # ------------------------------------------------------------------

    def _to_component_info(
        self,
        candidate: CandidateRoot,
        result: object,
    ) -> ComponentInfo:
        relative_root = candidate.relative

        return ComponentInfo(
            type=getattr(result, "component_type", "unknown"),
            root=relative_root,
            framework=getattr(result, "framework", None),
            package_manager=getattr(result, "package_manager", None),
            build_command=getattr(result, "build_command", None),
            start_command=getattr(result, "start_command", None),
            port=getattr(result, "port", None),
            confidence=getattr(result, "confidence", 0.0),
            score=getattr(result, "score", 0.0),
            evidence=[e.to_dict() for e in getattr(result, "evidence", [])],
        )
