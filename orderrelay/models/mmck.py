"""
FILE OWNER: CODER 2
PURPOSE: M/M/c/K finite-capacity queue with c servers and total capacity K.
IMPLEMENTATION CHECKLIST:
- Validate 1 <= c <= K.
- Allow service at once when a server is idle; otherwise admit to waiting only while total jobs < K.
- Reject arrivals when jobs in service plus waiting reach K.
- Test K boundary, server utilization, and queue length accounting.
"""

from .queue_model import QueueModel


class MMcK(QueueModel):
    """M/M/c/K where K is total capacity, including jobs in service."""

    def __init__(self, servers: int, capacity: int) -> None:
        if capacity < servers:
            raise ValueError("Total capacity K must be >= server count c.")
        self.servers = servers
        self.capacity = capacity

    def can_start_service(self, busy_servers: int) -> bool:
        return busy_servers < self.servers

    def can_wait(self, busy_servers: int, waiting_count: int) -> bool:
        return busy_servers + waiting_count < self.capacity

    def can_admit(self, busy_servers: int, waiting_count: int) -> bool:
        return busy_servers + waiting_count < self.capacity
