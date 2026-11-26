"""
FILE OWNER: CODER 3
PURPOSE: Run baseline and sensitivity experiments across independent replications.
IMPLEMENTATION CHECKLIST:
- Run at least the agreed number of independent replications with deterministic seed management.
- Use paired seeds when comparing parameter scenarios, with independent per-component streams derived from each seed.
- Support baseline, n4 variations, and (c5, K5) variations from configuration rather than code edits.
- Apply warm-up removal (fixed cutoff or Welch-based method) consistently.
- Calculate replication-level means and 95% confidence intervals; document the statistical method and sample count.
- Export results to CSV/JSON and provide data suitable for plots and report tables.
- Keep run-level random state isolated so one scenario cannot affect another.
"""

from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class ReplicationResult:
    seed: int
    metrics: dict[str, float]


def run_replications(run_once: Callable[[int], dict[str, float]],
                     seeds: list[int]) -> list[ReplicationResult]:
    """Run independent replications; caller supplies a fresh simulation per seed."""
    return [ReplicationResult(seed, run_once(seed)) for seed in seeds]


def confidence_interval_95(values: list[float]) -> tuple[float, float, float]:
    """Return (mean, lower, upper); TODO implement Student-t CI."""
    raise NotImplementedError
