"""M/M/∞ queue model.

Owner: Coder 2.
Model purpose: Infinite parallel servers: every arrival starts service immediately; no waiting or capacity blocking.
Behaviour comes from QueueModel; this class only fixes the parameters.
TODO: unit tests (tests/test_queue_models.py) and analytical verification.
"""

import math

from .queue_model import QueueModel

class MMInfModel(QueueModel):
    def __init__(self, service_rate):
        super().__init__(service_rate, servers=math.inf, capacity=None)
