import csv
import tempfile
import unittest
from pathlib import Path

from orderrelay.runtime_benchmark.workload import generate_trace, load_trace, STATIONS
from orderrelay.runtime_benchmark.python_runners import run_asyncio

class SharedWorkloadTests(unittest.TestCase):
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
            generate_trace(trace, 1.5, 2.0, 9)
            result = asyncio.run(run_asyncio(trace, time_scale=0.00001))
            self.assertEqual(result["requests_submitted"], result["requests_completed"] +
                             result["requests_dropped"])
            self.assertGreaterEqual(result["wall_time_s"], 0)
            self.assertGreaterEqual(result["throughput_rps"], 0)
            self.assertEqual(result["mechanism"], "python_asyncio")

if __name__ == "__main__":
    unittest.main()
