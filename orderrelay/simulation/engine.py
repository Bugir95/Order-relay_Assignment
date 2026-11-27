"""OrderRelay adapter for the supplied BkSys coroutine event loop."""
from __future__ import annotations

import time
from typing import Any

from bkitevsim.core import BkSysCoEventLoop, BkSysCoLogicalProcess


class AsyncDES(BkSysCoEventLoop):
    """Use BkSysCoEventLoop's native LP task and event-waiting scheduler.

    This class deliberately does not override run() or _run_async(). The
    professor-provided scheduler owns event ordering, virtual-time advancement,
    coroutine scheduling, and task cancellation.
    """

    def __init__(self, end_time: float, bucket_width: float = 1.0):
        super().__init__(end_time=end_time, bucket_width=bucket_width)
        self.lps: dict[int, BkSysCoLogicalProcess] = {}
        self._started_at: float | None = None

    @property
    def now(self) -> float:
        return self.current_time

    def register(self, lp: BkSysCoLogicalProcess) -> None:
        """Register an LP with both the BkSys scheduler and its event loop."""
        if lp.lp_id in self.lps:
            raise ValueError(f"Duplicate LP id {lp.lp_id}")
        lp.set_event_loop(self)
        self.register_lp(lp)
        self.lps[lp.lp_id] = lp

    async def run_async(self) -> dict[str, Any]:
        """Run the native BkSys coroutine scheduler inside the caller's loop."""
        self._started_at = time.perf_counter()
        stats = await self._run_async()
        wall_time = time.perf_counter() - self._started_at
        stats = dict(stats)
        stats["events_processed"] = self.stats["events_processed"]
        stats["virtual_time"] = self.current_time
        stats["wall_time"] = wall_time
        stats["logical_processes"] = len(self.lps)
        return stats
