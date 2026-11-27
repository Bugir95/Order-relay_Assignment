"""Raw per-run counters and time-integrated queue/server statistics."""
from dataclasses import dataclass, field

@dataclass
class StationStats:
    arrivals: int = 0
    admitted: int = 0
    dropped: int = 0
    completed: int = 0
    busy_servers: int = 0
    queue_length: int = 0
    busy_area: float = 0.0
    queue_area: float = 0.0
    last_time: float = 0.0
    wait_sum: float = 0.0
    sojourn_sum: float = 0.0

    def update_area(self, now: float) -> None:
        dt = max(0.0, now - self.last_time)
        self.busy_area += self.busy_servers * dt
        self.queue_area += self.queue_length * dt
        self.last_time = now

    def snapshot(self, duration: float, servers: int | None) -> dict:
        return {
            "arrivals": self.arrivals, "admitted": self.admitted,
            "dropped": self.dropped, "completed": self.completed,
            "attempt_drop_rate": self.dropped / self.arrivals if self.arrivals else 0.0,
            "drop_rate_basis": "dropped admission attempts / all admission attempts (retries included)",
            "utilization": self.busy_area / (duration * servers) if duration > 0 and servers else None,
            "mean_queue_length": self.queue_area / duration if duration > 0 else 0.0,
            "mean_wait": self.wait_sum / self.completed if self.completed else 0.0,
            "mean_sojourn": self.sojourn_sum / self.completed if self.completed else 0.0,
            "at_end_in_service": self.busy_servers,
            "at_end_waiting": self.queue_length,
        }

@dataclass
class MetricsCollector:
    stations: dict[str, StationStats] = field(default_factory=dict)
    orders_created: int = 0
    orders_payment_rejected: int = 0
    orders_shipper_rejected: int = 0
    orders_shipper_capacity_cancelled: int = 0
    orders_shipper_retries_exhausted: int = 0
    orders_assigned: int = 0
    orders_cancelled: int = 0
    notifications_dropped: int = 0
    http_response_sum: float = 0.0
    http_responses: int = 0
    notification_delivery_sum: float = 0.0
    notifications_delivered: int = 0

    def result(self, duration: float, server_counts: dict[str, int]) -> dict:
        return {
            "duration": duration,
            "orders_created": self.orders_created,
            "orders_cancelled": self.orders_cancelled,
            "orders_assigned": self.orders_assigned,
            "orders_pending_at_end": self.orders_created - self.orders_assigned - self.orders_cancelled,
            "order_cancellation_rate": self.orders_cancelled / self.orders_created if self.orders_created else 0.0,
            "payment_final_rejection_rate": self.orders_payment_rejected / self.orders_created if self.orders_created else 0.0,
            "orders_payment_rejected": self.orders_payment_rejected,
            "orders_shipper_rejected": self.orders_shipper_rejected,
            "orders_shipper_capacity_cancelled": self.orders_shipper_capacity_cancelled,
            "orders_shipper_retries_exhausted": self.orders_shipper_retries_exhausted,
            "notifications_dropped": self.notifications_dropped,
            "http_responses": self.http_responses,
            "mean_http_response_time": self.http_response_sum / self.http_responses if self.http_responses else 0.0,
            "mean_notification_delivery_time": self.notification_delivery_sum / self.notifications_delivered if self.notifications_delivered else 0.0,
            "notifications_delivered": self.notifications_delivered,
            "stations": {name: stats.snapshot(duration, server_counts[name]) for name, stats in self.stations.items()},
        }
