"""OrderRelay's FIFO coroutine adapter for the supplied BkSys scheduler."""
from __future__ import annotations

import asyncio
from collections import deque

from bkitevsim.core import BkSysCoLogicalProcess, BkSysCoLPStatus, Event


class CoroutineLP(BkSysCoLogicalProcess):
    def __init__(self, lp_id, initial_state=None):
        super().__init__(lp_id, initial_state)
        self._inbox: deque[Event] = deque()
        self._ready: asyncio.Future[None] | None = None

    def handle_event(self, event: Event) -> None:
        loop = self._event_loop
        if loop is None:
            self._process_event(event)
            return
        self._inbox.append(event)
        if self._ready is not None and not self._ready.done():
            self._ready.set_result(None)
            loop._lp_status[self.lp_id] = BkSysCoLPStatus.READY

    async def coroutine_run(self) -> None:
        self.initialize()
        loop = self._event_loop
        if loop is None:
            raise RuntimeError("OrderRelay LP has no event loop")
        while True:
            if not self._inbox:
                self._ready = loop.create_future()
                loop._lp_status[self.lp_id] = BkSysCoLPStatus.WAITING_EVENT
                try:
                    await self._ready
                finally:
                    self._ready = None
            self._process_event(self._inbox.popleft())

    def _process_event(self, event: Event) -> None:
        raise NotImplementedError
