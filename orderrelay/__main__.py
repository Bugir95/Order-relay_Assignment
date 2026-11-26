"""
FILE OWNER: CODER 3
PURPOSE: Command-line entry point for running a configured OrderRelay simulation.
IMPLEMENTATION CHECKLIST:
- Parse or load runtime configuration (end time, seed, arrival rate, station parameters).
- Build the system, execute it, and print a concise reproducible summary/report.
- Handle invalid configuration and incomplete implementation gracefully; never hide failed tests or TODOs.
"""

from orderrelay.config import SimulationConfig
from orderrelay.system.orderrelay_system import build_orderrelay
from orderrelay.simulation.runner import SimulationRunner


def main() -> None:
    config = SimulationConfig()
    simulation = build_orderrelay(config)
    results = SimulationRunner(simulation).run()
    print(results)


if __name__ == "__main__":
    main()
