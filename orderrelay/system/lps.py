"""OrderRelay source, six station LPs, and sink using the lecturer's BkSys LP base."""
from __future__ import annotations
import random
from collections import deque
from dataclasses import dataclass
from typing import Any

from bkitevsim.core import Event, BkSysCoLogicalProcess, BkSysLogicalProcessState
from orderrelay.metrics.collector import MetricsCollector, StationStats
from orderrelay.system.config import OrderRelayConfig, StationConfig

SOURCE, SINK = 0, 7
STATION_IDS = {f"S{i}": i for i in range(1, 7)}


def _remove_consumed_event(lp: BkSysCoLogicalProcess, event: Event) -> None:
    """Remove the copy buffered by BkSys handle_event after its Future resolves."""
    for index, pending in enumerate(lp._pending_events):
        if pending is event:
            lp._pending_events.pop(index)
            return

@dataclass
class WaitingOrder:
    payload: dict[str, Any]
    entered_at: float

class SourceLP(BkSysCoLogicalProcess):
    def __init__(self, lp_id: int, config: OrderRelayConfig, rng: random.Random, metrics: MetricsCollector):
        super().__init__(lp_id, BkSysLogicalProcessState())
        self.config, self.rng, self.metrics = config, rng, metrics
        self.next_order_id = 1
        self._coroutine_mode = False

    def initialize(self) -> None:
        first_time = self.rng.expovariate(self.config.arrival_rate)
        if first_time <= self.config.end_time:
            self.send_event(Event(first_time, self.lp_id, STATION_IDS["S1"],
                                  "ARRIVAL", self._new_order(first_time)))
            next_time = first_time + self.rng.expovariate(self.config.arrival_rate)
            if next_time <= self.config.end_time:
                self.send_event(Event(next_time, self.lp_id, self.lp_id, "GENERATE", None))

    def _new_order(self, created: float) -> dict:
        order = {"order_id": self.next_order_id, "created_at": created,
                 "payment_retries": 0, "shipper_retries": 0}
        self.next_order_id += 1
        self.metrics.orders_created += 1
        return order

    def handle_event(self, event: Event) -> None:
        if self._coroutine_mode:
            super().handle_event(event)
        else:
            self._process_event(event)

    async def coroutine_run(self) -> None:
        self._coroutine_mode = True
        first_time = self.rng.expovariate(self.config.arrival_rate)
        if first_time <= self.config.end_time:
            self.send_event(Event(first_time, self.lp_id, STATION_IDS["S1"],
                                  "ARRIVAL", self._new_order(first_time)))
            next_time = first_time + self.rng.expovariate(self.config.arrival_rate)
            if next_time <= self.config.end_time:
                self.send_event(Event(next_time, self.lp_id, self.lp_id, "GENERATE", None))

        while True:
            event = await self.wait_for("GENERATE")
            _remove_consumed_event(self, event)
            self._process_event(event)

    def _process_event(self, event: Event) -> None:
        if event.event_type == "GENERATE":
            order = self._new_order(event.timestamp)
            self.send_event(Event(event.timestamp, self.lp_id, STATION_IDS["S1"], "ARRIVAL", order))
        else:
            raise ValueError(f"Unexpected source event {event.event_type}")
        next_time = event.timestamp + self.rng.expovariate(self.config.arrival_rate)
        if next_time <= self.config.end_time:
            self.send_event(Event(next_time, self.lp_id, self.lp_id, "GENERATE", None))


class QueueStationLP(BkSysCoLogicalProcess):
    def __init__(self, lp_id: int, name: str, station: StationConfig, next_lp: int,
                 config: OrderRelayConfig, rng: random.Random, metrics: MetricsCollector):
        super().__init__(lp_id, BkSysLogicalProcessState())
        self.name, self.station, self.next_lp = name, station, next_lp
        self.config, self.rng, self.metrics = config, rng, metrics
        self.stats = metrics.stations.setdefault(name, StationStats())
        self.waiting: deque[WaitingOrder] = deque()
        self.busy = 0
        self._in_system = 0
        self._coroutine_mode = False

    @property
    def server_limit(self) -> int | None:
        return None if self.station.model == "M/M/inf" else self.station.servers

    def initialize(self) -> None:
        pass

    def _capacity_full(self) -> bool:
        return self.station.capacity is not None and self._in_system >= self.station.capacity

    def _start_service(self, payload: dict, now: float, queued_at: float | None = None) -> None:
        self.stats.update_area(now)
        self.busy += 1
        self.stats.busy_servers = self.busy
        if queued_at is not None:
            self.stats.wait_sum += now - queued_at
        duration = self.rng.expovariate(self.station.service_rate)
        entered_at = queued_at if queued_at is not None else now
        self.send_event(Event(now + duration, self.lp_id, self.lp_id, "SERVICE_COMPLETE",
                              {"order": payload, "entered_at": entered_at,
                               "started_at": now, "service_time": duration}))

    def _forward(self, payload: dict, now: float) -> None:
        if self.name == "S3":
            self.send_event(Event(now, self.lp_id, SINK, "HTTP_ACK", payload))
            self.send_event(Event(now, self.lp_id, STATION_IDS["S4"], "ARRIVAL", payload))
        elif self.name == "S4":
            self.send_event(Event(now, self.lp_id, STATION_IDS["S5"], "ARRIVAL", payload))
        elif self.name == "S5":
            self.send_event(Event(now, self.lp_id, STATION_IDS["S6"], "ARRIVAL", payload))
        elif self.name == "S6":
            self.send_event(Event(now, self.lp_id, SINK, "ORDER_FINISHED", payload))
        else:
            self.send_event(Event(now, self.lp_id, self.next_lp, "ARRIVAL", payload))

    def _drop(self, payload: dict, now: float) -> None:
        self.stats.update_area(now)
        self.stats.dropped += 1
        if self.name == "S4":
            if payload["payment_retries"] < self.config.payment_max_retries:
                payload["payment_retries"] += 1
                self.send_event(Event(now + self.config.retry_backoff, self.lp_id, self.lp_id,
                                      "RETRY_ARRIVAL", payload))
            else:
                self.metrics.orders_payment_rejected += 1
                self.metrics.orders_cancelled += 1
                self.send_event(Event(now, self.lp_id, STATION_IDS["S6"], "ARRIVAL",
                                      {**payload, "cancelled": True}))
        elif self.name == "S5":
            self.metrics.orders_shipper_rejected += 1
            if payload["shipper_retries"] < self.config.shipper_max_retries:
                payload["shipper_retries"] += 1
                self.send_event(Event(now + self.config.retry_backoff, self.lp_id, self.lp_id,
                                      "RETRY_ARRIVAL", payload))
            else:
                self.metrics.orders_cancelled += 1
                self.send_event(Event(now, self.lp_id, STATION_IDS["S6"], "ARRIVAL",
                                      {**payload, "cancelled": True}))
        elif self.name == "S6":
            self.metrics.notifications_dropped += 1

    def handle_event(self, event: Event) -> None:
        if self._coroutine_mode:
            super().handle_event(event)
        else:
            self._process_event(event)

    async def coroutine_run(self) -> None:
        self._coroutine_mode = True
        event_types = ["ARRIVAL", "RETRY_ARRIVAL", "SERVICE_COMPLETE"]
        while True:
            event = await self.wait_for_multiple(event_types)
            _remove_consumed_event(self, event)
            self._process_event(event)

    def _process_event(self, event: Event) -> None:
        now = event.timestamp
        if event.event_type in {"ARRIVAL", "RETRY_ARRIVAL"}:
            payload = event.payload
            self.stats.update_area(now)
            self.stats.arrivals += 1
            if self._capacity_full():
                if self.name == "S5":
                    self.stats.dropped += 1
                    self.metrics.orders_cancelled += 1
                    self.send_event(Event(now, self.lp_id, STATION_IDS["S6"], "ARRIVAL",
                                          {**payload, "cancelled": True}))
                elif self.name == "S6":
                    self.stats.dropped += 1
                    self.metrics.notifications_dropped += 1
                else:
                    self._drop(payload, now)
                return
            self.stats.admitted += 1
            self._in_system += 1
            if self.server_limit is None or self.busy < self.server_limit:
                self._start_service(payload, now)
            else:
                self.waiting.append(WaitingOrder(payload, now))
                self.stats.queue_length = len(self.waiting)
        elif event.event_type == "SERVICE_COMPLETE":
            self.stats.update_area(now)
            payload = event.payload["order"]
            self.stats.completed += 1
            self.stats.sojourn_sum += now - event.payload["entered_at"]
            self.busy -= 1
            self._in_system -= 1
            self.stats.busy_servers = self.busy
            if self.name == "S5" and self.rng.random() < self.config.shipper_reject_probability:
                self.metrics.orders_shipper_rejected += 1
                if payload["shipper_retries"] < self.config.shipper_max_retries:
                    payload["shipper_retries"] += 1
                    self.send_event(Event(now + self.config.retry_backoff, self.lp_id, self.lp_id,
                                          "RETRY_ARRIVAL", payload))
                else:
                    self.metrics.orders_cancelled += 1
                    self.send_event(Event(now, self.lp_id, STATION_IDS["S6"], "ARRIVAL",
                                          {**payload, "cancelled": True}))
            else:
                self._forward(payload, now)
            if self.waiting:
                waiting = self.waiting.popleft()
                self.stats.queue_length = len(self.waiting)
                self._in_system += 1
                self._start_service(waiting.payload, now, waiting.entered_at)
        else:
            raise ValueError(f"{self.name}: unexpected event {event.event_type}")

    def finalize(self) -> None:
        self.stats.update_area(self.config.end_time)


class SinkLP(BkSysCoLogicalProcess):
    def __init__(self, lp_id: int, metrics: MetricsCollector):
        super().__init__(lp_id, BkSysLogicalProcessState())
        self.metrics = metrics
        self._coroutine_mode = False

    def initialize(self) -> None:
        pass

    def handle_event(self, event: Event) -> None:
        if self._coroutine_mode:
            super().handle_event(event)
        else:
            self._process_event(event)

    async def coroutine_run(self) -> None:
        self._coroutine_mode = True
        event_types = ["HTTP_ACK", "ORDER_FINISHED"]
        while True:
            event = await self.wait_for_multiple(event_types)
            _remove_consumed_event(self, event)
            self._process_event(event)

    def _process_event(self, event: Event) -> None:
        if event.event_type == "HTTP_ACK":
            self.metrics.http_response_sum += event.timestamp - event.payload["created_at"]
            self.metrics.http_responses += 1
        elif event.event_type == "ORDER_FINISHED":
            self.metrics.notification_delivery_sum += event.timestamp - event.payload["created_at"]
            self.metrics.notifications_delivered += 1
