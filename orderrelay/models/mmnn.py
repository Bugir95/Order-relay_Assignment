"""
FILE OWNER: CODER 2
PURPOSE: M/M/n/n loss system: n servers, no waiting room.
IMPLEMENTATION CHECKLIST:
- Admit only when an idle server exists; otherwise block/reject immediately.
- Keep this generic queue rejection distinct from OrderRelay payment retry/backoff policy.
- Test n idle/busy boundary cases and no waiting behavior.
"""

from .queue_model import QueueModel


class MMnn(QueueModel):
    """Erlang loss model: n servers, no waiting room."""

    def __init__(self, servers: int) -> None:
        self.servers = servers

    def can_start_service(self, busy_servers: int) -> bool:
        return busy_servers < self.servers

    def can_wait(self, busy_servers: int, waiting_count: int) -> bool:
        return False

    def can_admit(self, busy_servers: int, waiting_count: int) -> bool:
        return busy_servers < self.servers
