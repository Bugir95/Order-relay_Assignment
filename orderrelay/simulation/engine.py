"""OrderRelay adapter for the supplied BkSys coroutine event loop."""
from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any

from bkitevsim.core import BkSysCoEventLoop, BkSysCoLogicalProcess, Event
from bkitevsim.dispatchers import SequentialEventDispatcher
from bkitevsim.queues import LadderQueue


class OrderedLadderQueue(LadderQueue):
    """Use absolute bucket indices so events beyond 1024 cannot jump the queue."""

    def _get_bucket_index(self, timestamp: float) -> int:
        return int(timestamp / self.bucket_width)


class SequentialDES(SequentialEventDispatcher):
    def __init__(self, end_time: float, on_scheduled: Callable[[Event], None] | None = None):
        super().__init__(end_time=end_time)
        self.event_queue = OrderedLadderQueue(bucket_width=self.bucket_width)
        self.on_scheduled = on_scheduled

    def schedule_event(self, event: Event) -> None:
        super().schedule_event(event)
        if self.on_scheduled is not None:
            self.on_scheduled(event)


class AsyncDES(BkSysCoEventLoop):
    """Use BkSysCoEventLoop's native LP task and event-waiting scheduler.

    This class deliberately does not override run() or _run_async(). The
    professor-provided scheduler owns event ordering, virtual-time advancement,
    coroutine scheduling, and task cancellation.
    """

    def __init__(self, end_time: float, bucket_width: float = 1.0):
        super().__init__(end_time=end_time, bucket_width=bucket_width)
        self._event_queue._queue = OrderedLadderQueue(bucket_width=bucket_width)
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
        for lp_id, task in self._lp_coroutines.items():
            if not task.cancelled() and (error := task.exception()) is not None:
                raise RuntimeError(f"LP {lp_id} coroutine failed") from error
        for lp in self.lps.values():
            lp.finalize()
        return {
            "events_processed": stats["events_processed"],
            "virtual_time": self.current_time,
            "wall_time": time.perf_counter() - started_at,
            "logical_processes": len(self.lps),
        }
