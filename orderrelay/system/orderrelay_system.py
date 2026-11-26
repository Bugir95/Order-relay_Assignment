"""Build the current OrderRelay topology from configuration.

Owner: Coder 3.
TODO:
- Create SourceLP, six station LPs and SinkLP (8 LPs total).
- Connect the station flow using the confirmed sender/receiver message table.
- Configure S1 M/M/c, S2 M/M/∞, S3 M/M/1, S4 M/M/n/n,
  S5 M/M/c/K and S6 M/M/1/K.
- Model HTTP reply/ACK and external customer/shipper messages explicitly.
- Add payment retry/backoff and shipper reject/reoffer behavior.
- Model notifier messages independently from order lifecycle.
- Do not invent missing message steps: mark unresolved transitions and ask design team.
"""

def build_orderrelay(config):
    raise NotImplementedError
