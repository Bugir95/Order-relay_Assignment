"""Simulation: the user-facing entry point (assignment Figure 4).

Owner: Coder 1.
Flow, matching the assignment's sequence diagram:
  Simulation(options) -> register_model() -> create_logical_process() -> run()
  run() -> _create_dispatcher() (sequential | distributed | async) -> register LPs ->
  initialize -> event loop -> stats.

Virtual time and wall-clock time are reported under different names and never mixed:
  stats["final_time"]            virtual simulation seconds
  stats["wall_clock_seconds"]    real elapsed seconds (time.perf_counter) -- the thing to
                                 compare when evaluating sequential vs distributed vs asyncio.
"""

import time
from collections.abc import Callable
from dataclasses import dataclass

from .dispatcher import AsyncDispatcher, DistributedDispatcher, SequentialDispatcher
from .event_queue import EventQueue

DISPATCHER_TYPES = ("sequential", "distributed", "async")


@dataclass
class SimulationOptions:
    end_time: float = 10_000.0
    dispatcher_type: str = "sequential"      # "sequential" | "distributed" | "async"
    trace: Callable | None = None            # optional callable(event)
    handler_timeout: float | None = None     # async only: wall-clock seconds per event


class Simulation:
    def __init__(self, options=None):
        self.options = options or SimulationOptions()
        if self.options.dispatcher_type not in DISPATCHER_TYPES:
            raise ValueError(f"dispatcher_type must be one of {DISPATCHER_TYPES}")
        self._model_factories = {}
        self.logical_processes = []
        self.dispatcher = None

    def register_model(self, name, factory):
        """factory(lp_id, **params) -> LogicalProcess"""
        self._model_factories[name] = factory

    def create_logical_process(self, model_name, lp_id, **params):
        lp = self._model_factories[model_name](lp_id, **params)
        return self.add_logical_process(lp)

    def add_logical_process(self, lp):
        if any(existing.lp_id == lp.lp_id for existing in self.logical_processes):
            raise ValueError(f"Duplicate LP id {lp.lp_id!r}")
        self.logical_processes.append(lp)
        return lp

    def _create_dispatcher(self):
        o = self.options
        if o.dispatcher_type == "sequential":
            return SequentialDispatcher(EventQueue(), o.end_time, o.trace)
        if o.dispatcher_type == "distributed":
            return DistributedDispatcher(o.end_time, o.trace)
        return AsyncDispatcher(EventQueue(), o.end_time, o.trace, o.handler_timeout)

    def run(self):
        self.dispatcher = self._create_dispatcher()
        start = time.perf_counter()
        stats = self.dispatcher.run(self.logical_processes)
        return self._finish(stats, time.perf_counter() - start)

    async def run_async(self):
        """Same as run(), for callers that already have a running event loop."""
        self.dispatcher = self._create_dispatcher()
        start = time.perf_counter()
        if isinstance(self.dispatcher, AsyncDispatcher):
            stats = await self.dispatcher.run_async(self.logical_processes)
        else:
            stats = self.dispatcher.run(self.logical_processes)
        return self._finish(stats, time.perf_counter() - start)

    def _finish(self, stats, wall_seconds):
        stats = dict(stats)
        stats["dispatcher_type"] = self.options.dispatcher_type
        stats["wall_clock_seconds"] = wall_seconds
        stats["events_per_wall_second"] = (
            stats["events_processed"] / wall_seconds if wall_seconds > 0 else float("inf"))
        return stats
