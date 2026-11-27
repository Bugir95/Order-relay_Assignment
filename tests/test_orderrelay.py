"""Checks that can be rerun before using OrderRelay output in a report."""
import random
import unittest

from bkitevsim.core import BkSysCoLogicalProcess, Event
from bkitevsim.dispatchers import SequentialEventDispatcher
from bkitevsim.queues import LadderQueue
from orderrelay.metrics.collector import MetricsCollector
from orderrelay.models.queueing import QueueSpec, steady_state
from orderrelay.simulation.engine import AsyncDES
from orderrelay.system.application import run_orderrelay, run_orderrelay_sequential
from orderrelay.system.config import OrderRelayConfig, StationConfig
from orderrelay.system.lps import QueueStationLP, SinkLP
from orderrelay.experiments.scenarios import baseline_scenarios, screening_scenarios, fine_tuning_scenarios


class FixedService:
    def expovariate(self, rate):
        return 1.0


class QueueChecks(unittest.TestCase):
    def test_event_order_across_old_bucket_boundary(self):
        queue = LadderQueue()
        queue.push(Event(1024.1, 0, 1, "LATE"))
        queue.push(Event(1.1, 0, 1, "EARLY"))
        self.assertEqual(queue.pop().event_type, "EARLY")
        self.assertEqual(queue.pop().event_type, "LATE")

    def test_waiting_order_does_not_consume_capacity_twice(self):
        config = OrderRelayConfig(end_time=10)
        station = QueueStationLP(6, "X", StationConfig("test", "M/M/1/K", 1, 1, 2),
                                 7, config, FixedService(), MetricsCollector())
        events = []
        station.send_event = events.append
        station.handle_event(Event(0, 0, 6, "ARRIVAL", {"order_id": 1}))
        station.handle_event(Event(0.1, 0, 6, "ARRIVAL", {"order_id": 2}))
        self.assertEqual(station._in_system, 2)
        completion = next(event for event in events if event.event_type == "SERVICE_COMPLETE")
        station.handle_event(completion)
        self.assertEqual((station._in_system, station.busy, len(station.waiting)), (1, 1, 0))
        station.handle_event(Event(1.1, 0, 6, "ARRIVAL", {"order_id": 3}))
        self.assertEqual((station.stats.admitted, station.stats.dropped), (3, 0))
        self.assertEqual(station._in_system, 2)

    def test_isolated_queues_approach_analytical_values(self):
        cases = [
            QueueSpec("M/M/1", 0.6, 1.5),
            QueueSpec("M/M/1/K", 0.6, 1.5, 1, 3),
            QueueSpec("M/M/inf", 2.0, 1.5),
            QueueSpec("M/M/n/n", 2.0, 1.0, 3, 3),
            QueueSpec("M/M/c", 2.0, 1.0, 3),
            QueueSpec("M/M/c/K", 2.0, 1.0, 3, 5),
        ]
        for spec in cases:
            with self.subTest(model=spec.model):
                horizon = 10000.0
                config = OrderRelayConfig(end_time=horizon)
                metrics = MetricsCollector()
                station = QueueStationLP(6, "X", StationConfig("test", spec.model,
                    spec.service_rate, spec.servers, spec.capacity), 7, config,
                    random.Random(789), metrics)
                dispatcher = SequentialEventDispatcher(end_time=horizon)
                dispatcher.register_lp(station)
                dispatcher.register_lp(SinkLP(7, metrics))
                arrivals = random.Random(123)
                now = 0.0
                order_id = 0
                while True:
                    now += arrivals.expovariate(spec.arrival_rate)
                    if now > horizon:
                        break
                    order_id += 1
                    dispatcher.schedule_event(Event(now, 0, 6, "ARRIVAL", {"order_id": order_id}))
                dispatcher.run()
                observed = station.stats.snapshot(horizon, None if spec.model == "M/M/inf" else spec.servers)
                expected = steady_state(spec)
                self.assertAlmostEqual(observed["attempt_drop_rate"], expected.blocking_probability, delta=0.025)
                self.assertAlmostEqual(observed["mean_sojourn"], expected.mean_time_system, delta=0.13)
                if expected.utilization is not None:
                    self.assertAlmostEqual(observed["utilization"], expected.utilization, delta=0.025)
                self.assertEqual(observed["admitted"], observed["completed"] +
                                 observed["at_end_in_service"] + observed["at_end_waiting"])

    def test_order_accounting_and_repeatability(self):
        config = OrderRelayConfig(end_time=100, seed=101, shipper_reject_probability=0.2)
        first = run_orderrelay_sequential(config)
        second = run_orderrelay_sequential(config)
        first.pop("runtime")
        second.pop("runtime")
        self.assertEqual(first, second)
        self.assertEqual(first["orders_created"], first["stations"]["S1"]["arrivals"])
        self.assertEqual(first["orders_created"], first["orders_assigned"] +
                         first["orders_cancelled"] + first["orders_pending_at_end"])
        self.assertGreaterEqual(first["orders_pending_at_end"], 0)
        self.assertEqual(first["stations"]["S3"]["completed"], first["http_responses"])
        self.assertEqual(first["stations"]["S6"]["completed"], first["notifications_delivered"])
        for station in first["stations"].values():
            self.assertEqual(station["arrivals"], station["admitted"] + station["dropped"])
            self.assertEqual(station["admitted"], station["completed"] +
                             station["at_end_in_service"] + station["at_end_waiting"])

    def test_rejects_invalid_station_capacity(self):
        config = OrderRelayConfig()
        config.stations["S4"].capacity += 1
        with self.assertRaises(ValueError):
            config.validate()

    def test_experiment_factors_have_consistent_waiting_capacity(self):
        self.assertEqual(len(baseline_scenarios()), 1)
        self.assertEqual(len(screening_scenarios()), 16)
        self.assertEqual(len(fine_tuning_scenarios()), 27)
        for scenario in screening_scenarios() + fine_tuning_scenarios():
            self.assertEqual(scenario.k5, scenario.c5 + scenario.w5)
            self.assertIn(scenario.w5, (3, 4, 5))
            scenario.build_config(seed=1)


class RecordingLP(BkSysCoLogicalProcess):
    def __init__(self, seen):
        super().__init__(7)
        self.seen = seen

    async def coroutine_run(self):
        while True:
            event = await self.wait_for_multiple(["ACK", "FINISHED"])
            self.seen.append((event.event_type, event.payload))


class AsyncChecks(unittest.IsolatedAsyncioTestCase):
    async def test_same_timestamp_events_are_delivered_once_in_order(self):
        engine = AsyncDES(2.0)
        seen = []
        engine.register(RecordingLP(seen))
        expected = [("FINISHED", 1), ("ACK", 2), ("FINISHED", 3), ("ACK", 4)]
        for event_type, order_id in expected:
            engine.schedule_event(Event(1.0, 0, 7, event_type, order_id))
        engine.schedule_event(Event(3.0, 0, 7, "ACK", 5))
        result = await engine.run_async()
        self.assertEqual(seen, expected)
        self.assertEqual(result["events_processed"], 4)
        self.assertEqual(result["virtual_time"], 1.0)
        self.assertFalse(any(engine._event_waiters.values()))

    async def test_async_matches_reference_including_end_of_run_areas(self):
        for horizon in (1.0, 1100.0):
            with self.subTest(horizon=horizon):
                config = OrderRelayConfig(end_time=horizon, seed=123,
                                          shipper_reject_probability=0.2)
                actual = await run_orderrelay(config)
                expected = run_orderrelay_sequential(config)
                actual_runtime = actual.pop("runtime")
                expected_runtime = expected.pop("runtime")
                self.assertEqual(actual_runtime["events_processed"],
                                 expected_runtime["events_processed"])
                self.assertEqual(actual_runtime["virtual_time"], expected_runtime["virtual_time"])
                self.assertEqual(actual, expected)

    async def test_coroutine_failure_prevents_a_partial_result(self):
        class FailingLP(RecordingLP):
            async def coroutine_run(self):
                await self.wait_for_multiple(["ACK"])
                raise ValueError("test failure")

        engine = AsyncDES(2.0)
        engine.register(FailingLP([]))
        engine.schedule_event(Event(1.0, 0, 7, "ACK"))
        with self.assertLogs("bkitevsim.core.logical_coProcess", level="ERROR"):
            with self.assertRaisesRegex(RuntimeError, "LP 7 coroutine failed"):
                await engine.run_async()


if __name__ == "__main__":
    unittest.main()
