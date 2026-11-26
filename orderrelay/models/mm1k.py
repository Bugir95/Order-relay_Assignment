"""M/M/1/K queue model.

Owner: Coder 2.
Model purpose: One server, finite TOTAL system capacity K (in service + waiting).
Behaviour comes from QueueModel; this class only fixes the parameters.
TODO: unit tests (tests/test_queue_models.py) and analytical verification.
"""

from .queue_model import QueueModel

class MM1KModel(QueueModel):
    def __init__(self, service_rate, capacity):
        super().__init__(service_rate, servers=1, capacity=capacity)
