"""
FILE OWNER: CODER 1
PURPOSE: Base class/interface for Source, station, and Sink logical processes.
IMPLEMENTATION CHECKLIST:
- Keep initialize() and handle_event() contracts clear and type-annotated.
- Bind each LP to one dispatcher; reject sending before binding.
- Provide a safe helper for scheduling events and checking local virtual-time causality.
- Document that LP handlers must not block on wall-clock service durations.
- Coordinate event and payload contracts with Coders 2 and 3.
"""

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING
from .events import Event

if TYPE_CHECKING:
    from .dispatcher import Dispatcher


class LogicalProcess(ABC):
    def __init__(self, lp_id: str) -> None:
        self.lp_id = lp_id
        self.local_virtual_time = 0.0
        self.dispatcher: Dispatcher | None = None

    def bind(self, dispatcher: "Dispatcher") -> None:
        self.dispatcher = dispatcher

    def send(self, event: Event) -> None:
        if self.dispatcher is None:
            raise RuntimeError(f"{self.lp_id} is not bound to a dispatcher")
        self.dispatcher.schedule(event)

    @abstractmethod
    def initialize(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def handle_event(self, event: Event) -> None:
        raise NotImplementedError
