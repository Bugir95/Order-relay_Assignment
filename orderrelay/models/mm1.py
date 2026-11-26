"""M/M/1 queue model.

Owner: Coder 2.
Model purpose: One server with an unbounded FIFO waiting line.
Behaviour comes from QueueModel; this class only fixes the parameters.
TODO: unit tests (tests/test_queue_models.py) and analytical verification.
"""

from .queue_model import QueueModel

class MM1Model(QueueModel):
    def __init__(self, service_rate):
        super().__init__(service_rate, servers=1, capacity=None)
