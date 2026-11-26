"""Sequential, distributed and asyncio dispatchers.

Owner: Coder 1.
All three dispatchers process events in exactly the same (time, sequence) order, so they give
IDENTICAL simulation results; they differ only in HOW events are stored and executed. That is
what lets the team compare them (wall-clock cost, overhead) without changing the model.

- SequentialDispatcher: one central timestamp-ordered queue (assignment: "centralized priority queue").
- DistributedDispatcher: partitioned queues, one local event queue per LP; each step it selects
  the LP whose next event is earliest and runs it (assignment: "selects LPs for sequential processing").
- AsyncDispatcher: central queue, but every LP is an asyncio task with a mailbox. The dispatcher
  hands ONE event to an LP and awaits a Future for its completion before taking the next one,
  so timestamp progression stays under DES control (assignment rule) while asyncio provides the
  task scheduling, completion notification (Future), lifecycle/cancellation (TaskGroup) and timeouts.

Behaviour agreed in docs/INTERFACE_CONTRACT.md:
- Events with time <= end_time are processed (end_time is inclusive); later events stay queued.
  After run(), `now == end_time`.
- Equal timestamps run in scheduling order (sequence number assigned here, never by LPs).
- Scheduling an event earlier than `now` raises ValueError.
TODO (Coder 1): more tests; optional LadderQueue as a drop-in for EventQueue.
"""

import asyncio
import inspect
import itertools
from dataclasses import replace

from .event_queue import EventQueue


class BaseDispatcher:
    def __init__(self, end_time, trace=None):
        self.end_time = end_time
        self.now = 0.0
        self.events_processed = 0
        self.trace = trace              # optional callable(event), called before each event
        self.logical_processes = {}
        self._sequence = itertools.count()

    # --- storage hooks, implemented by subclasses -------------------------------------
    def _push(self, event):
        raise NotImplementedError

    def _peek(self):
        """Earliest pending event, or None."""
        raise NotImplementedError

    def _pop(self):
        raise NotImplementedError

    # --- shared behaviour -----------------------------------------------------------------
    def schedule_event(self, event):
        if event.time < self.now:
            raise ValueError(
                f"Event for {event.target_lp!r} at t={event.time} is before now={self.now}")
        self._push(replace(event, sequence=next(self._sequence)))

    def _register(self, logical_processes):
        for lp in logical_processes:
            if lp.lp_id in self.logical_processes:
                raise ValueError(f"Duplicate LP id {lp.lp_id!r}")
            self.logical_processes[lp.lp_id] = lp
            lp.bind_scheduler(self.schedule_event)
        for lp in logical_processes:
            lp.initialize()

    def _next_due_event(self):
        event = self._peek()
        if event is None or event.time > self.end_time:
            return None
        return self._pop()

    def _lp_for(self, event):
        lp = self.logical_processes.get(event.target_lp)
        if lp is None:
            raise KeyError(f"Event targets unknown LP {event.target_lp!r}")
        return lp

    def _finish(self):
        self.now = self.end_time
        return {"events_processed": self.events_processed, "final_time": self.now}

    def run(self, logical_processes):
        self._register(logical_processes)
        while (event := self._next_due_event()) is not None:
            lp = self._lp_for(event)
            self.now = event.time
            lp.local_virtual_time = event.time
            if self.trace is not None:
                self.trace(event)
            result = lp.handle_event(event)
            if inspect.isawaitable(result):
                if inspect.iscoroutine(result):
                    result.close()
                raise TypeError(
                    f"{lp.lp_id}.handle_event is async; use AsyncDispatcher (dispatcher_type='async')")
            self.events_processed += 1
        return self._finish()


class SequentialDispatcher(BaseDispatcher):
    def __init__(self, event_queue, end_time, trace=None):
        super().__init__(end_time, trace)
        self.event_queue = event_queue

    def _push(self, event):
        self.event_queue.push(event)

    def _peek(self):
        return None if self.event_queue.is_empty() else self.event_queue.peek()

    def _pop(self):
        return self.event_queue.pop()


class DistributedDispatcher(BaseDispatcher):
    """Partitioned design: a local event queue per LP; always run the LP with the earliest event."""

    def __init__(self, end_time, trace=None, queue_factory=EventQueue):
        super().__init__(end_time, trace)
        self._queue_factory = queue_factory
        self.local_queues = {}          # lp_id -> its own event queue

    def _push(self, event):
        queue = self.local_queues.setdefault(event.target_lp, self._queue_factory())
        queue.push(event)

    def _earliest_queue(self):
        non_empty = [q for q in self.local_queues.values() if not q.is_empty()]
        return min(non_empty, key=lambda q: q.peek()) if non_empty else None

    def _peek(self):
        queue = self._earliest_queue()
        return None if queue is None else queue.peek()

    def _pop(self):
        return self._earliest_queue().pop()


class AsyncDispatcher(SequentialDispatcher):
    """Each LP is an asyncio task; the dispatcher stays in charge of virtual time.

    One event is in flight at a time, so results equal the sequential dispatcher's. Handlers
    may be plain functions or coroutines. `handler_timeout` (wall-clock seconds, optional)
    stops a handler that never finishes. A failing handler stops the whole run and its original
    exception is re-raised. Never use asyncio.sleep to represent SERVICE time.
    """

    def __init__(self, event_queue, end_time, trace=None, handler_timeout=None):
        super().__init__(event_queue, end_time, trace)
        self.handler_timeout = handler_timeout

    def run(self, logical_processes):
        with asyncio.Runner() as runner:
            return runner.run(self.run_async(logical_processes))

    async def run_async(self, logical_processes):
        self._register(logical_processes)
        loop = asyncio.get_running_loop()
        mailboxes = {lp.lp_id: asyncio.Queue() for lp in logical_processes}
        try:
            async with asyncio.TaskGroup() as group:
                for lp in logical_processes:
                    group.create_task(self._worker(lp, mailboxes[lp.lp_id]))
                try:
                    while (event := self._next_due_event()) is not None:
                        lp = self._lp_for(event)
                        self.now = event.time
                        if self.trace is not None:
                            self.trace(event)
                        done = loop.create_future()          # completion notification
                        mailboxes[lp.lp_id].put_nowait((event, done))
                        await asyncio.wait_for(done, self.handler_timeout)
                        self.events_processed += 1
                finally:
                    for mailbox in mailboxes.values():       # ask every worker to stop
                        mailbox.put_nowait(None)
        except ExceptionGroup as group:
            raise group.exceptions[0] from None
        return self._finish()

    async def _worker(self, lp, mailbox):
        while True:
            item = await mailbox.get()
            if item is None:
                return
            event, done = item
            try:
                lp.local_virtual_time = event.time
                result = lp.handle_event(event)
                if inspect.isawaitable(result):
                    await result
            except Exception as error:
                if not done.done():
                    done.set_exception(error)
            else:
                if not done.done():
                    done.set_result(None)
