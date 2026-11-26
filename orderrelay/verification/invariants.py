"""Runtime invariants and order/message accounting checks.

Owner: Coder 2 + Coder 3.
TODO:
- Check busy servers are within [0, c] for finite-server stations.
- Check finite-capacity system occupancy never exceeds K.
- Check FIFO behavior where FIFO is specified.
- Check no event is scheduled earlier than current virtual time.
- Reconcile arrivals = completed + dropped/cancelled + still-in-system at termination,
  with a clearly defined accounting boundary.
- Reconcile notification messages separately from orders.
"""

def validate_station_state(station):
    raise NotImplementedError

def validate_order_accounting(counters):
    raise NotImplementedError
