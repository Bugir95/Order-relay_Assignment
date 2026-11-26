"""
FILE OWNER: CODER 2
PURPOSE: Common interface and shared semantics for all queueing models.
IMPLEMENTATION CHECKLIST:
- Define server count, total capacity, ability to start service, and ability to admit an arrival consistently.
- Separate admission to the system from immediate service availability; avoid conflating waiting capacity with server availability.
- Document K as total system capacity (in-service + waiting) for finite-capacity models, unless the team confirms a different assignment interpretation.
- Ensure M/M/∞ has unlimited parallel service, M/M/n/n has no waiting room, and M/M/c has unbounded FIFO waiting.
- Add contract tests that every concrete model must satisfy.
"""

from abc import ABC, abstractmethod


class QueueModel(ABC):
    """Admission policy and capacity semantics for a station."""

    @abstractmethod
    def can_start_service(self, busy_servers: int) -> bool:
        raise NotImplementedError

    @abstractmethod
    def can_wait(self, busy_servers: int, waiting_count: int) -> bool:
        raise NotImplementedError

    @abstractmethod
    def can_admit(self, busy_servers: int, waiting_count: int) -> bool:
        raise NotImplementedError
