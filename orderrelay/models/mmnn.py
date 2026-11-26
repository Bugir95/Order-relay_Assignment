"""M/M/n/n queue model.

Owner: Coder 2.
Model purpose: Erlang loss system: n servers and no waiting room; reject arrivals when all n servers are busy.
Behaviour comes from QueueModel; this class only fixes the parameters.
TODO: unit tests (tests/test_queue_models.py) and analytical verification.
"""

from .queue_model import QueueModel

class MMnnModel(QueueModel):
    def __init__(self, service_rate, servers):
        super().__init__(service_rate, servers=servers, capacity=servers)
