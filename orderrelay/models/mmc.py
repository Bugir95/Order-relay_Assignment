"""
FILE OWNER: CODER 2
PURPOSE: M/M/c queue: c exponential servers and unbounded FIFO waiting room.
IMPLEMENTATION CHECKLIST:
- Validate c >= 1.
- Allow arrivals into an unbounded queue even when all c servers are busy.
- Expose server count for utilization accounting.
- Test immediate service while a server is idle and waiting when all servers are busy.
"""

from .queue_model import QueueModel


class MMc(QueueModel):
    def __init__(self, servers: int) -> None:
        self.servers = servers

    def can_start_service(self, busy_servers: int) -> bool:
        return busy_servers < self.servers

    def can_wait(self, busy_servers: int, waiting_count: int) -> bool:
        return True

    def can_admit(self, busy_servers: int, waiting_count: int) -> bool:
        return True
