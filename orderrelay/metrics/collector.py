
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
    warmup_time: float = 0.0
    measured_arrivals: int = 0
    measured_admitted: int = 0
    measured_dropped: int = 0
    measured_completed: int = 0
    measured_busy_area: float = 0.0
    measured_queue_area: float = 0.0
    measured_wait_sum: float = 0.0
    measured_sojourn_sum: float = 0.0
    arrived_ids: set[int] = field(default_factory=set)
    dropped_ids: set[int] = field(default_factory=set)
    measured_arrived_ids: set[int] = field(default_factory=set)
    measured_dropped_ids: set[int] = field(default_factory=set)

    def update_area(self, now: float) -> None:
        dt = max(0.0, now - self.last_time)
        measured_start = max(self.last_time, self.warmup_time)
        measured_dt = max(0.0, now - measured_start)

        self.busy_area += self.busy_servers * dt
        self.queue_area += self.queue_length * dt
        self.measured_busy_area += self.busy_servers * measured_dt
        self.measured_queue_area += self.queue_length * measured_dt
        self.last_time = now

    def snapshot(self, duration: float, servers: int | None) -> dict:
        measurement_duration = max(0.0, duration - self.warmup_time)

        return {
            "arrivals": self.arrivals,
            "admitted": self.admitted,
            "dropped": self.dropped,
            "completed": self.completed,
            "attempt_drop_rate": (
                self.dropped / self.arrivals if self.arrivals else 0.0
            ),
            "drop_rate_basis": (
                "dropped admission attempts / all admission attempts (retries included)"
            ),
            "unique_arrivals": len(self.arrived_ids),
            "unique_dropped": len(self.dropped_ids),
            "unique_drop_rate": (
                len(self.dropped_ids) / len(self.arrived_ids)
                if self.arrived_ids else 0.0
            ),
            "unique_drop_rate_basis": (
                "unique dropped IDs / unique arriving IDs"
            ),
            "utilization": (
                self.busy_area / (duration * servers)
                if duration > 0 and servers else None
            ),
            "mean_queue_length": (
                self.queue_area / duration if duration > 0 else 0.0
            ),
            "mean_wait": (
                self.wait_sum / self.completed if self.completed else 0.0
            ),
            "mean_sojourn": (
                self.sojourn_sum / self.completed if self.completed else 0.0
            ),
            "at_end_in_service": self.busy_servers,
            "at_end_waiting": self.queue_length,
            "at_end_in_system": self.busy_servers + self.queue_length,
            "measurement": {
                "warmup_time": self.warmup_time,
                "measurement_duration": measurement_duration,
                "arrivals": self.measured_arrivals,
                "admitted": self.measured_admitted,
                "dropped": self.measured_dropped,
                "completed": self.measured_completed,
                "attempt_drop_rate": (
                    self.measured_dropped / self.measured_arrivals
                    if self.measured_arrivals else 0.0
                ),
                "unique_arrivals": len(self.measured_arrived_ids),
                "unique_dropped": len(self.measured_dropped_ids),
                "unique_drop_rate": (
                    len(self.measured_dropped_ids)
                    / len(self.measured_arrived_ids)
                    if self.measured_arrived_ids else 0.0
                ),
                "utilization": (
                    self.measured_busy_area / (measurement_duration * servers)
                    if measurement_duration > 0 and servers else None
                ),
                "mean_queue_length": (
                    self.measured_queue_area / measurement_duration
                    if measurement_duration > 0 else 0.0
                ),
                "mean_wait": (
                    self.measured_wait_sum / self.measured_completed
                    if self.measured_completed else 0.0
                ),
                "mean_sojourn": (
                    self.measured_sojourn_sum / self.measured_completed
                    if self.measured_completed else 0.0
                ),
            },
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
        station_results = {
            name: stats.snapshot(duration, server_counts[name])
            for name, stats in self.stations.items()
        }

        s5_stats = self.stations.get("S5")
        shipper_service_attempts = s5_stats.completed if s5_stats else 0

        total_in_service = sum(
            stats["at_end_in_service"] for stats in station_results.values()
        )
        total_waiting = sum(
            stats["at_end_waiting"] for stats in station_results.values()
        )

        s6_stats = station_results.get("S6", {})
        notifications_pending = (
            s6_stats.get("at_end_in_system", 0)
        )

        return {
            "duration": duration,
            "orders_created": self.orders_created,
            "orders_cancelled": self.orders_cancelled,
            "orders_assigned": self.orders_assigned,
            "orders_pending_at_end": (
                self.orders_created - self.orders_assigned - self.orders_cancelled
            ),
            "http_requests_pending_at_end": (
                self.orders_created - self.http_responses
            ),
            "notifications_pending_at_end": notifications_pending,
            "station_work_items_in_service_at_end": total_in_service,
            "station_work_items_waiting_at_end": total_waiting,
            "station_work_items_at_end": total_in_service + total_waiting,
            "order_cancellation_rate": (
                self.orders_cancelled / self.orders_created
                if self.orders_created else 0.0
            ),
            "payment_final_rejection_rate": (
                self.orders_payment_rejected / self.orders_created
                if self.orders_created else 0.0
            ),
            "orders_payment_rejected": self.orders_payment_rejected,
            "orders_shipper_rejected": self.orders_shipper_rejected,
            "orders_shipper_service_attempts": shipper_service_attempts,
            "orders_shipper_successful_assignments": self.orders_assigned,
            "orders_shipper_rejected_offers": self.orders_shipper_rejected,
            "shipper_offer_rejection_rate": (
                self.orders_shipper_rejected / shipper_service_attempts
                if shipper_service_attempts else 0.0
            ),
            "orders_shipper_capacity_cancelled": self.orders_shipper_capacity_cancelled,
            "orders_shipper_retries_exhausted": self.orders_shipper_retries_exhausted,
            "notifications_dropped": self.notifications_dropped,
            "http_responses": self.http_responses,
            "mean_http_response_time": (
                self.http_response_sum / self.http_responses
                if self.http_responses else 0.0
            ),
            "mean_notification_delivery_time": (
                self.notification_delivery_sum / self.notifications_delivered
                if self.notifications_delivered else 0.0
            ),
            "notifications_delivered": self.notifications_delivered,
            "stations": station_results,
        }
