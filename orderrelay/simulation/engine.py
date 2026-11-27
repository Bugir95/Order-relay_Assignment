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
        started_at = time.perf_counter()
        stats = await self._run_async()
        for lp in self.lps.values():
            lp.finalize()
        return {
            "events_processed": stats["events_processed"],
            "virtual_time": self.current_time,
            "wall_time": time.perf_counter() - started_at,
            "logical_processes": len(self.lps),
        }
