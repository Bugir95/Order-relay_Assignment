"""M/M/c queue model.

Owner: Coder 2.
Model purpose: c parallel servers sharing one unbounded FIFO waiting line.
Behaviour comes from QueueModel; this class only fixes the parameters.
TODO: unit tests (tests/test_queue_models.py) and analytical verification.
"""

from .queue_model import QueueModel

class MMcModel(QueueModel):
    def __init__(self, service_rate, servers):
        super().__init__(service_rate, servers=servers, capacity=None)
