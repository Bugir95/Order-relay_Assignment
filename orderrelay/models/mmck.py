"""M/M/c/K queue model.

Owner: Coder 2.
Model purpose: c parallel servers and finite TOTAL system capacity K; reject when total occupancy reaches K.
Behaviour comes from QueueModel; this class only fixes the parameters.
TODO: unit tests (tests/test_queue_models.py) and analytical verification.
"""

from .queue_model import QueueModel

class MMcKModel(QueueModel):
    def __init__(self, service_rate, servers, capacity):
        super().__init__(service_rate, servers=servers, capacity=capacity)
