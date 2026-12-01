"""Checks that can be rerun before using OrderRelay output in a report."""
import random
import unittest

from bkitevsim.core import Event
from orderrelay.metrics.collector import MetricsCollector, StationStats
from orderrelay.models.queueing import QueueSpec, steady_state
from orderrelay.simulation.engine import AsyncDES, OrderedLadderQueue, SequentialDES
from orderrelay.simulation.inbox import CoroutineLP
from orderrelay.system.application import run_orderrelay, run_orderrelay_sequential, _make_result
from orderrelay.system.config import OrderRelayConfig, StationConfig
from orderrelay.system.lps import QueueStationLP, SinkLP
from orderrelay.experiments.scenarios import baseline_scenarios, screening_scenarios, fine_tuning_scenarios
from orderrelay.experiments.analysis import analyze_records
from orderrelay.experiments.analysis import analyze_paired_records

class FixedService:
    def expovariate(self, rate):
        return 1.0


class QueueChecks(unittest.TestCase):
    def test_event_order_across_old_bucket_boundary(self):
        queue = OrderedLadderQueue()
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

    def test_m4_rejects_immediately_when_all_servers_are_busy(self):
        config = OrderRelayConfig(end_time=10)
        metrics = MetricsCollector()
        station = QueueStationLP(
            4, "S4",
            StationConfig("Payment authorization", "M/M/n/n", 1.0, 3, 3),
            5, config, FixedService(), metrics
        )

        events = []
        station.send_event = events.append

        for order_id in range(1, 4):
            station.handle_event(
                Event(0, 0, 4, "ARRIVAL", {"order_id": order_id})
            )

        self.assertEqual(station.busy, 3)
        self.assertEqual(station._in_system, 3)

        station.handle_event(
            Event(0.1, 0, 4, "ARRIVAL", {"order_id": 4})
        )

        self.assertEqual(station.stats.admitted, 3)
        self.assertEqual(station.stats.dropped, 1)
        self.assertEqual(station.busy, 3)
        self.assertEqual(station._in_system, 3)
        self.assertEqual(metrics.orders_cancelled, 1)

        notifications = [
            event for event in events
            if event.event_type == "ARRIVAL" and event.receiver_id == 6
        ]
        self.assertEqual(len(notifications), 1)
        self.assertEqual(notifications[0].payload["order_id"], 4)
        self.assertTrue(notifications[0].payload["cancelled"])
        self.assertEqual(metrics.orders_payment_rejected, 0)
        self.assertFalse(
            any(event.event_type == "RETRY_ARRIVAL" for event in events)
        )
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
                dispatcher = SequentialDES(end_time=horizon)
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
    
    def test_m1_uses_mm_c_with_unlimited_waiting_capacity(self):
        config = OrderRelayConfig(end_time=10)
        station_config = config.stations["S1"]

        self.assertEqual(station_config.model, "M/M/c")
        self.assertEqual(station_config.servers, 4)
        self.assertIsNone(station_config.capacity)

        station = QueueStationLP(
            1, "S1", station_config, 2, config,
            FixedService(), MetricsCollector()
        )

        events = []
        station.send_event = events.append

        for order_id in range(1, 6):
            station.handle_event(
                Event(0, 0, 1, "ARRIVAL", {"order_id": order_id})
            )

        self.assertEqual(station.busy, 4)
        self.assertEqual(len(station.waiting), 1)
        self.assertEqual(station._in_system, 5)
        self.assertEqual(station.stats.admitted, 5)
        self.assertEqual(station.stats.dropped, 0)

    def test_unbounded_stations_reject_finite_capacity(self):
        for station_id in ("S1", "S2", "S3"):
            with self.subTest(station=station_id):
                config = OrderRelayConfig()
                config.stations[station_id].capacity = 10

                with self.assertRaises(ValueError):
                    config.validate()

    def test_bounded_stations_keep_required_capacity_rules(self):
        config = OrderRelayConfig()
        config.validate()

        self.assertEqual(config.stations["S4"].capacity,
                         config.stations["S4"].servers)
        self.assertEqual(config.stations["S5"].capacity, 8)
        self.assertEqual(config.stations["S6"].capacity, 3)

class WarmupMeasurementChecks(unittest.TestCase):
    def test_time_areas_exclude_warmup_period(self):
        stats = StationStats(warmup_time=5.0)
        stats.busy_servers = 2
        stats.queue_length = 3

        stats.update_area(0.0)
        stats.update_area(10.0)

        self.assertEqual(stats.busy_area, 20.0)
        self.assertEqual(stats.queue_area, 30.0)
        self.assertEqual(stats.measured_busy_area, 10.0)
        self.assertEqual(stats.measured_queue_area, 15.0)

    def test_snapshot_reports_measurement_window(self):
        stats = StationStats(warmup_time=5.0)
        stats.measured_arrivals = 10
        stats.measured_admitted = 8
        stats.measured_dropped = 2
        stats.measured_completed = 6
        stats.measured_busy_area = 10.0
        stats.measured_queue_area = 15.0
        stats.measured_wait_sum = 12.0
        stats.measured_sojourn_sum = 30.0

        result = stats.snapshot(15.0, 2)
        measured = result["measurement"]

        self.assertEqual(measured["warmup_time"], 5.0)
        self.assertEqual(measured["measurement_duration"], 10.0)
        self.assertEqual(measured["arrivals"], 10)
        self.assertEqual(measured["admitted"], 8)
        self.assertEqual(measured["dropped"], 2)
        self.assertEqual(measured["completed"], 6)
        self.assertAlmostEqual(measured["attempt_drop_rate"], 0.2)
        self.assertAlmostEqual(measured["utilization"], 0.5)
        self.assertAlmostEqual(measured["mean_queue_length"], 1.5)
        self.assertAlmostEqual(measured["mean_wait"], 2.0)
        self.assertAlmostEqual(measured["mean_sojourn"], 5.0)

    def test_full_run_metrics_remain_separate(self):
        stats = StationStats(warmup_time=5.0)
        stats.arrivals = 20
        stats.admitted = 16
        stats.dropped = 4
        stats.completed = 12
        stats.measured_arrivals = 10
        stats.measured_admitted = 8
        stats.measured_dropped = 2
        stats.measured_completed = 6

        result = stats.snapshot(15.0, 2)

        self.assertEqual(result["arrivals"], 20)
        self.assertEqual(result["admitted"], 16)
        self.assertEqual(result["dropped"], 4)
        self.assertEqual(result["completed"], 12)
        self.assertEqual(result["measurement"]["arrivals"], 10)
        self.assertEqual(result["measurement"]["completed"], 6)

    def test_warmup_configuration_validation(self):
        config = OrderRelayConfig(end_time=1000.0, warmup_time=100.0)
        config.validate()

    def test_invalid_warmup_values_are_rejected(self):
        invalid_values = [-1.0, 10.0]

        for warmup_time in invalid_values:
            with self.subTest(warmup_time=warmup_time):
                config = OrderRelayConfig(
                    end_time=10.0,
                    warmup_time=warmup_time,
                )
                with self.assertRaises(ValueError):
                    config.validate()
    def test_station_events_use_warmup_boundary(self):
        config = OrderRelayConfig(end_time=10.0, warmup_time=5.0)
        metrics = MetricsCollector()
        station = QueueStationLP(
            6,
            "X",
            StationConfig("test", "M/M/1", 1.0, 1, None),
            7,
            config,
            FixedService(),
            metrics,
        )

        events = []
        station.send_event = events.append

        station.handle_event(
            Event(2.0, 0, 6, "ARRIVAL", {"order_id": 1})
        )

        first_completion = next(
            event for event in events
            if event.event_type == "SERVICE_COMPLETE"
        )
        events.remove(first_completion)
        station.handle_event(first_completion)

        station.handle_event(
            Event(6.0, 0, 6, "ARRIVAL", {"order_id": 2})
        )

        second_completion = next(
            event for event in events
            if event.event_type == "SERVICE_COMPLETE"
        )
        events.remove(second_completion)
        station.handle_event(second_completion)

        self.assertEqual(station.stats.arrivals, 2)
        self.assertEqual(station.stats.admitted, 2)
        self.assertEqual(station.stats.completed, 2)

        self.assertEqual(station.stats.measured_arrivals, 1)
        self.assertEqual(station.stats.measured_admitted, 1)
        self.assertEqual(station.stats.measured_completed, 1)
    def test_simulator_updates_measurement_counters(self):
        import asyncio
        from orderrelay.system.application import run_orderrelay

        config = OrderRelayConfig(
            end_time=20.0,
            warmup_time=5.0,
            seed=2026,
        )
        result = asyncio.run(run_orderrelay(config))

        for station in result["stations"].values():
            measured = station["measurement"]

            self.assertEqual(measured["warmup_time"], 5.0)
            self.assertEqual(measured["measurement_duration"], 15.0)
            self.assertLessEqual(measured["arrivals"], station["arrivals"])
            self.assertLessEqual(measured["admitted"], station["admitted"])
            self.assertLessEqual(measured["dropped"], station["dropped"])
            self.assertLessEqual(measured["completed"], station["completed"])

    def test_zero_warmup_matches_full_run_station_metrics(self):
        import asyncio
        from orderrelay.system.application import run_orderrelay

        config = OrderRelayConfig(
            end_time=20.0,
            warmup_time=0.0,
            seed=2026,
        )
        result = asyncio.run(run_orderrelay(config))

        for station in result["stations"].values():
            measured = station["measurement"]

            self.assertEqual(measured["arrivals"], station["arrivals"])
            self.assertEqual(measured["admitted"], station["admitted"])
            self.assertEqual(measured["dropped"], station["dropped"])
            self.assertEqual(measured["completed"], station["completed"])
            self.assertAlmostEqual(
                measured["utilization"], station["utilization"]
            )
            self.assertAlmostEqual(
                measured["mean_queue_length"], station["mean_queue_length"]
            )
            self.assertAlmostEqual(measured["mean_wait"], station["mean_wait"])
            self.assertAlmostEqual(
                measured["mean_sojourn"], station["mean_sojourn"]
            )
    def test_unique_drop_metrics_count_retry_order_once(self):
        config = OrderRelayConfig(end_time=10.0, warmup_time=1.05)
        metrics = MetricsCollector()
        station = QueueStationLP(
            5,
            "S5",
            StationConfig("Shipper assignment", "M/M/c/K", 1.0, 1, 1),
            6,
            config,
            FixedService(),
            metrics,
        )
        station.rng.random = lambda: 1.0

        events = []
        station.send_event = events.append

        station.handle_event(
            Event(0.0, 0, 5, "ARRIVAL", {"order_id": 1, "shipper_retries": 0})
        )

        completion = next(
            event for event in events
            if event.event_type == "SERVICE_COMPLETE"
        )
        events.remove(completion)
        station.handle_event(completion)

        station.handle_event(
            Event(1.05, 0, 5, "ARRIVAL", {"order_id": 2, "shipper_retries": 0})
        )

        station.handle_event(
            Event(1.1, 0, 5, "RETRY_ARRIVAL", {"order_id": 1, "shipper_retries": 1})
        )

        result = station.stats.snapshot(10.0, 1)

        self.assertEqual(result["arrivals"], 3)
        self.assertEqual(result["dropped"], 1)
        self.assertEqual(result["unique_arrivals"], 2)
        self.assertEqual(result["unique_dropped"], 1)
        self.assertAlmostEqual(result["unique_drop_rate"], 0.5)

        self.assertEqual(result["measurement"]["unique_arrivals"], 2)
        self.assertEqual(result["measurement"]["unique_dropped"], 1)
        self.assertAlmostEqual(result["measurement"]["unique_drop_rate"], 0.5)
    def test_snapshot_reports_end_of_run_occupancy(self):
        stats = StationStats(
            busy_servers=2,
            queue_length=3,
        )

        result = stats.snapshot(duration=100, servers=4)

        self.assertEqual(result["at_end_in_service"], 2)
        self.assertEqual(result["at_end_waiting"], 3)
        self.assertEqual(result["at_end_in_system"], 5)

    def test_result_reports_end_of_run_pending_counts(self):
        metrics = MetricsCollector()

        metrics.orders_created = 10
        metrics.orders_assigned = 4
        metrics.orders_cancelled = 2
        metrics.http_responses = 7

        metrics.stations["S1"] = StationStats(
            busy_servers=1,
            queue_length=2,
        )
        metrics.stations["S6"] = StationStats(
            busy_servers=1,
            queue_length=3,
        )

        result = metrics.result(
            duration=100,
            server_counts={"S1": 4, "S6": 1},
        )

        self.assertEqual(result["orders_pending_at_end"], 4)
        self.assertEqual(result["http_requests_pending_at_end"], 3)
        self.assertEqual(result["notifications_pending_at_end"], 4)

        self.assertEqual(
            result["station_work_items_in_service_at_end"], 2
        )
        self.assertEqual(
            result["station_work_items_waiting_at_end"], 5
        )
        self.assertEqual(result["station_work_items_at_end"], 7)

    def test_application_result_includes_warmup_configuration(self):
        config = OrderRelayConfig(
            end_time=100,
            warmup_time=20,
        )

        result = _make_result(
            config,
            MetricsCollector(),
            {},
        )

        self.assertEqual(result["configuration"]["warmup_time"], 20)
        self.assertEqual(
            result["configuration"]["measurement_duration"], 80
        )
    def test_shipper_metrics_report_attempts_rejections_and_assignments(self):
        metrics = MetricsCollector()
        metrics.stations["S5"] = StationStats(completed=5)
        metrics.orders_shipper_rejected = 2
        metrics.orders_assigned = 3

        result = metrics.result(
            duration=100,
            server_counts={"S5": 5},
        )

        self.assertEqual(result["orders_shipper_service_attempts"], 5)
        self.assertEqual(result["orders_shipper_successful_assignments"], 3)
        self.assertEqual(result["orders_shipper_rejected_offers"], 2)
        self.assertAlmostEqual(result["shipper_offer_rejection_rate"], 0.4)

    def test_shipper_rejection_rate_is_zero_without_service_attempts(self):
        metrics = MetricsCollector()
        metrics.stations["S5"] = StationStats(completed=0)

        result = metrics.result(
            duration=100,
            server_counts={"S5": 5},
        )

        self.assertEqual(result["orders_shipper_service_attempts"], 0)
        self.assertEqual(result["shipper_offer_rejection_rate"], 0.0)

    def test_shipper_metrics_preserve_existing_counters(self):
        metrics = MetricsCollector()
        metrics.stations["S5"] = StationStats(completed=4)
        metrics.orders_shipper_rejected = 1
        metrics.orders_assigned = 3

        result = metrics.result(
            duration=100,
            server_counts={"S5": 5},
        )

        self.assertEqual(result["orders_shipper_rejected"], 1)
        self.assertEqual(result["orders_assigned"], 3)
        self.assertEqual(result["orders_shipper_retries_exhausted"], 0)
class RecordingLP(CoroutineLP):
    def __init__(self, seen):
        super().__init__(7)
        self.seen = seen

    def _process_event(self, event):
        self.seen.append((event.event_type, event.payload))

class ExperimentAnalysisChecks(unittest.TestCase):
    def test_confidence_interval_uses_student_t_critical_value(self):
        records = [
            {"scenario": "A", "result": {"orders_assigned": 10}},
            {"scenario": "A", "result": {"orders_assigned": 12}},
            {"scenario": "A", "result": {"orders_assigned": 14}},
        ]

        result = analyze_records(records)
        metric = result["summaries"]["A"]["orders_assigned"]

        self.assertEqual(metric["n"], 3)
        self.assertEqual(metric["mean"], 12)
        self.assertAlmostEqual(metric["sample_sd"], 2)
        self.assertAlmostEqual(metric["ci95_lower"], 12 - 4.303 * 2 / (3 ** 0.5))
        self.assertAlmostEqual(metric["ci95_upper"], 12 + 4.303 * 2 / (3 ** 0.5))

    def test_analysis_handles_nested_and_null_metrics(self):
        records = [
            {"scenario": "A", "result": {
                "orders_assigned": 10,
                "stations": {"S1": {"utilization": 0.4}, "S2": {"utilization": None}},
            }},
            {"scenario": "A", "result": {
                "orders_assigned": 12,
                "stations": {"S1": {"utilization": 0.6}, "S2": {"utilization": None}},
            }},
        ]

        result = analyze_records(records)["summaries"]["A"]

        self.assertEqual(result["orders_assigned"]["mean"], 11)
        self.assertEqual(result["stations.S1.utilization"]["mean"], 0.5)
        self.assertNotIn("stations.S2.utilization", result)

    def test_single_replication_has_no_confidence_interval(self):
        records = [{"scenario": "A", "result": {"orders_assigned": 10}}]

        metric = analyze_records(records)["summaries"]["A"]["orders_assigned"]

        self.assertEqual(metric["mean"], 10)
        self.assertIsNone(metric["ci95_lower"])
        self.assertIsNone(metric["ci95_upper"])
    def test_paired_analysis_uses_matching_seeds(self):
        records = [
            {"scenario": "A", "seed": 1000, "result": {"orders_assigned": 10}},
            {"scenario": "A", "seed": 1001, "result": {"orders_assigned": 20}},
            {"scenario": "B", "seed": 1000, "result": {"orders_assigned": 14}},
            {"scenario": "B", "seed": 1001, "result": {"orders_assigned": 26}},
            {"scenario": "B", "seed": 1002, "result": {"orders_assigned": 100}},
        ]

        result = analyze_paired_records(records)
        comparison = result["comparisons"]["A vs B"]
        metric = comparison["metrics"]["orders_assigned"]

        self.assertEqual(comparison["paired_replications"], 2)
        self.assertEqual(metric["n"], 2)
        self.assertEqual(metric["mean"], -5)

    def test_paired_analysis_handles_nested_metrics(self):
        records = [
            {"scenario": "A", "seed": 1000, "result": {
                "stations": {"S1": {"utilization": 0.4}}
            }},
            {"scenario": "A", "seed": 1001, "result": {
                "stations": {"S1": {"utilization": 0.5}}
            }},
            {"scenario": "B", "seed": 1000, "result": {
                "stations": {"S1": {"utilization": 0.6}}
            }},
            {"scenario": "B", "seed": 1001, "result": {
                "stations": {"S1": {"utilization": 0.7}}
            }},
        ]

        result = analyze_paired_records(records)
        metric = result["comparisons"]["A vs B"]["metrics"]["stations.S1.utilization"]

        self.assertAlmostEqual(metric["mean"], -0.2)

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
        self.assertIsNone(engine.lps[7]._ready)
        self.assertTrue(engine._lp_coroutines[7].cancelled())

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
            def _process_event(self, event):
                raise ValueError("test failure")

        engine = AsyncDES(2.0)
        engine.register(FailingLP([]))
        engine.schedule_event(Event(1.0, 0, 7, "ACK"))
        with self.assertLogs("bkitevsim.core.logical_coProcess", level="ERROR"):
            with self.assertRaisesRegex(RuntimeError, "LP 7 coroutine failed"):
                await engine.run_async()


if __name__ == "__main__":
    unittest.main()
