"""External customer application arrival generator.

Owner: Coder 3.
TODO:
- Generate arrivals using exponential interarrival times for a Poisson workload.
- Create unique request/order IDs and record system-entry timestamp.
- Schedule the next arrival without blocking the event loop.
- Support deterministic arrival streams for debugging and common random numbers
  for paired experiments.
"""

from orderrelay.simulation.logical_process import LogicalProcess

class SourceLP(LogicalProcess):
    def initialize(self):
        raise NotImplementedError

    def handle_event(self, event):
        raise NotImplementedError
