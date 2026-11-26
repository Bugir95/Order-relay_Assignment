"""
FILE OWNER: CODER 1 (engine result contract) + CODER 3 (report integration)
PURPOSE: High-level wrapper to execute a simulation and return run metadata.
IMPLEMENTATION CHECKLIST:
- Return a stable result object containing virtual time, processed events, termination reason, and component statistics.
- Keep execution policy in the dispatcher and reporting/aggregation in metrics modules.
- Provide a clean hook for sequential versus asynchronous dispatcher implementations.
"""

from dataclasses import dataclass
from .dispatcher import Dispatcher


@dataclass
class Simulation:
    dispatcher: Dispatcher


class SimulationRunner:
    def __init__(self, simulation: Simulation) -> None:
        self.simulation = simulation

    def run(self):
        self.simulation.dispatcher.run()
        # TODO: collect and return metrics/statistics from registered components.
        return {
            "virtual_time": self.simulation.dispatcher.virtual_time,
            "events_processed": self.simulation.dispatcher.events_processed,
        }
