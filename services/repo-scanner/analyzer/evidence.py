"""
evidence.py
-----------
Core data structures for evidence-based repository classification.

A DetectionEvidence records a single observed signal — a dependency name,
a config file, a directory pattern — along with how much weight it carries
and where it was found. Detectors accumulate lists of these to both score
and explain their decisions.
"""

from dataclasses import dataclass, asdict


@dataclass
class DetectionEvidence:
    """
    A single piece of evidence collected during repository analysis.

    Attributes
    ----------
    signal : str
        Category of evidence.
        One of: "dependency", "config_file", "directory_pattern",
        "source_extension", "script", "source_pattern".
    value : str
        The specific value observed (e.g. "react", "vite.config.ts").
    weight : float
        How strongly this evidence contributes to a component score.
    source : str
        The file or directory path (relative to repo root) where this
        evidence was found (e.g. "package.json", "frontend/").
    """

    signal: str
    value: str
    weight: float
    source: str

    def to_dict(self) -> dict:
        return asdict(self)
