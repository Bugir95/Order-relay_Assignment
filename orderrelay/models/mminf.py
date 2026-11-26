"""
FILE OWNER: CODER 2
PURPOSE: M/M/∞ model where every arrival immediately receives its own server.
IMPLEMENTATION CHECKLIST:
- Never reject due to server capacity and never wait for a server.
- Track concurrent jobs for mean number busy and aggregate service activity.
- Clarify utilization reporting because there is no fixed finite server count.
"""

from .queue_model import QueueModel


class MMInf(QueueModel):
    def can_start_service(self, busy_servers: int) -> bool:
        return True

    def can_wait(self, busy_servers: int, waiting_count: int) -> bool:
        return False

    def can_admit(self, busy_servers: int, waiting_count: int) -> bool:
        return True
