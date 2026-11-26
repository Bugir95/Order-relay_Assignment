"""Explicit retry/backoff policies for OrderRelay stations.

Owner: Coder 3.
TODO:
- Implement bounded retry count and configurable backoff distribution.
- Distinguish payment-provider capacity refusal from shipper rejection.
- Current design note: S4 up to 3 retries (4 total attempts).
- Current design note: S5 rejected offers return to queue, up to 3 retries (4 total offers).
- Define what happens after the final failed attempt (e.g. cancellation and notification).
- Schedule retry as a future DES event; never sleep in real time.
"""

class RetryPolicy:
    def __init__(self, max_retries, backoff_sampler):
        self.max_retries = max_retries
        self.backoff_sampler = backoff_sampler

    def next_retry_time(self, now, attempt):
        raise NotImplementedError
