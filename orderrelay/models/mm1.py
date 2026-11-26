"""
FILE OWNER: CODER 2
PURPOSE: M/M/1 queue: one exponential server and unbounded FIFO waiting room.
IMPLEMENTATION CHECKLIST:
- Implement one-server capacity and unbounded admission/waiting semantics.
- Ensure an idle server starts service immediately; otherwise the job joins FIFO waiting.
- Test empty, busy, and long-queue states.
"""

from .mmc import MMc


class MM1(MMc):
    def __init__(self) -> None:
        super().__init__(servers=1)
