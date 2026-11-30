import csv
import tempfile
import unittest
from pathlib import Path

from orderrelay.runtime_benchmark.workload import (generate_trace, load_trace, STATIONS,
    LOAD_LEVELS, BASELINE_ARRIVAL_RATE)
from orderrelay.system.config import OrderRelayConfig
from orderrelay.runtime_benchmark.python_runners import run_asyncio, _percentile

class SharedWorkloadTests(unittest.TestCase):
    def test_station_trace_settings_come_from_orderrelay_design_config(self):
        config = OrderRelayConfig()
        expected = tuple(
            (name, station.service_rate,
             None if station.model == "M/M/inf" else station.servers,
             station.capacity)
            for name, station in config.stations.items()
        )
        self.assertEqual(STATIONS, expected)

    def test_load_levels_match_design_baseline_and_peak_multipliers(self):
        self.assertEqual(LOAD_LEVELS, (("baseline", BASELINE_ARRIVAL_RATE),
                                      ("peak_1_5x", BASELINE_ARRIVAL_RATE * 1.5),
                                      ("peak_2x", BASELINE_ARRIVAL_RATE * 2.0)))

    def test_percentile_uses_nearest_rank(self):
        self.assertEqual(_percentile(list(range(1, 21)), .95), 19)

    def test_changed_sidecar_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            trace = Path(td) / "trace.csv"
            generate_trace(trace, 4.5, 2, 9)
            sidecar = Path(str(trace) + ".stations.csv")
            sidecar.write_text(sidecar.read_text().replace("S4,1.0,3,3", "S4,1.0,4,4"))
            with self.assertRaisesRegex(ValueError, "sidecar"):
                load_trace(trace)

    def test_nonfinite_workload_is_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            with self.assertRaises(ValueError):
                generate_trace(Path(td) / "trace.csv", float("inf"), 10, 1)

    def test_trace_is_reproducible_and_has_all_station_demands(self):
        with tempfile.TemporaryDirectory() as td:
            a, b = Path(td)/"a.csv", Path(td)/"b.csv"
            na = generate_trace(a, 3.0, 20.0, 77)
            nb = generate_trace(b, 3.0, 20.0, 77)
            self.assertEqual(na, nb)
            self.assertEqual(a.read_bytes(), b.read_bytes())
            rows = load_trace(a)
            sidecar = Path(str(a) + ".stations.csv")
            self.assertTrue(sidecar.exists())
            with sidecar.open(newline="", encoding="utf-8") as config_file:
                station_rows = list(csv.DictReader(config_file))
            self.assertEqual([r["station"] for r in station_rows],
                             [station[0] for station in STATIONS])
            self.assertEqual(len(rows), na)
            self.assertEqual(list(rows[0]), ["request_id","arrival_time"] +
                             [f"{name}_service" for name, *_ in STATIONS])
            self.assertTrue(all(rows[i]["arrival_time"] < rows[i+1]["arrival_time"]
                                for i in range(len(rows)-1)))

    def test_asyncio_runner_emits_consistent_request_counts(self):
        import asyncio
        with tempfile.TemporaryDirectory() as td:
            trace = Path(td)/"trace.csv"
            generate_trace(trace, 4.5, 2.0, 9)
            result = asyncio.run(run_asyncio(trace, time_scale=0.00001))
            self.assertEqual(result["requests_submitted"], result["requests_completed"] +
                             result["requests_dropped"])
            self.assertGreaterEqual(result["wall_time_s"], 0)
            self.assertGreaterEqual(result["throughput_rps"], 0)
            self.assertEqual(result["mechanism"], "python_asyncio")

if __name__ == "__main__":
    unittest.main()
