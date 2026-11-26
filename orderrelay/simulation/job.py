"""The unit of work that flows through stations.

Owner: Coder 1 (definition) -- Coder 3 decides which fields the application fills in.
AGREED: events carry a Job as `event.payload["job"]`. Retries re-use the SAME Job object
with `attempt` incremented. Jobs compare/hash by identity (eq=False), so stations can use a
Job as a dict key.
"""

from dataclasses import dataclass, field
from typing import Any


@dataclass(eq=False)
class Job:
    job_id: str                      # unique per message/job, e.g. "req-17"
    created_at: float                # virtual time the job entered the system
    order_id: str | None = None      # business order this job belongs to (OrderRelay layer)
    message_type: str = "request"    # business message name (OrderRelay layer)
    attempt: int = 0                 # 0 = first try; incremented on each retry
    source_station: str | None = None
    meta: dict[str, Any] = field(default_factory=dict)  # anything else; generic code ignores it
