"""Reproducible, independent random streams (needed for paired experiments).

Owner: Coder 3 (experiments) -- used by everyone who draws random numbers.
AGREED: no module calls the global `random` functions. Every random draw comes from a
named stream, so changing one part of the model does not shift unrelated random draws.

Stream-name convention:  "source:arrivals", "station:S1:service", "retry:S4", ...
"""

import hashlib
import random


def _derive_seed(base_seed, label):
    digest = hashlib.sha256(f"{base_seed}|{label}".encode()).digest()
    return int.from_bytes(digest[:8], "big")


def replication_seed(base_seed, replication_index):
    """Seed for replication i of an experiment (independent across i, same across scenarios)."""
    return _derive_seed(base_seed, f"replication:{replication_index}")


class RandomStreams:
    def __init__(self, base_seed):
        self.base_seed = base_seed
        self._streams = {}

    def stream(self, name):
        """Return the random.Random for `name` (same object on repeated calls)."""
        if name not in self._streams:
            self._streams[name] = random.Random(_derive_seed(self.base_seed, name))
        return self._streams[name]
