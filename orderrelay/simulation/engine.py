"""OrderRelay async DES adapter built on the supplied BkSys coroutine event loop.

The lecturer's BkSysCoEventLoop, PriorityQueue/LadderQueue, Event, and
BkSysCoLogicalProcess are reused. This adapter batches events at equal virtual
time and dispatches their async handlers cooperatively with asyncio.gather.
Virtual time advances only from event timestamps; service durations are future
completion events, never wall-clock sleeps.
"""
from __future__ import annotations
import asyncio
import time
from bkitevsim.core import Event, BkSysCoEventLoop, BkSysCoLogicalProcess


class AsyncDES(BkSysCoEventLoop):
    def __init__(self, end_time: float, bucket_width: float = 1.0):
        super().__init__(end_time=end_time, bucket_width=bucket_width)
        self.lps: dict[int, BkSysCoLogicalProcess] = {}
        self.events_processed = 0
        self.wall_time = 0.0

    @property
    def now(self) -> float:
        return self.current_time

    def register(self, lp: BkSysCoLogicalProcess) -> None:
        if lp.lp_id in self.lps:
            raise ValueError(f"Duplicate LP id {lp.lp_id}")
        self.lps[lp.lp_id] = lp
        lp.set_event_loop(self)

    async def run(self) -> dict[str, float | int]:
        started = time.perf_counter()
        for lp in self.lps.values():
            lp.initialize()

        while not self._event_queue.is_empty():
            next_time = self._event_queue.peek_priority()
            if next_time is None or next_time > self.end_time:
                break
            self._current_time = next_time
            batch: list[Event] = []
            while not self._event_queue.is_empty():
                priority = self._event_queue.peek_priority()
                if priority is None or priority > self._current_time:
                    break
                event = self._event_queue.pop()
                if event is not None:
                    batch.append(event)

            async def deliver(event: Event) -> None:
                lp = self.lps.get(event.receiver_id)
                if lp is None:
                    raise KeyError(f"No LP registered for receiver {event.receiver_id}")
                lp.set_local_virt_time(event.timestamp)
                handler = getattr(lp, "handle_event_async", None)
                if handler is None:
                    lp.handle_event(event)
                else:
                    await handler(event)

            await asyncio.gather(*(deliver(event) for event in batch))
            self.events_processed += len(batch)
            self.stats["events_processed"] = self.events_processed

        for lp in self.lps.values():
            lp.finalize()
        self.wall_time = time.perf_counter() - started
        self.stats["wall_time"] = self.wall_time
        return {
            "events_processed": self.events_processed,
            "virtual_time": self.current_time,
            "wall_time": self.wall_time,
            "logical_processes": len(self.lps),
        }
