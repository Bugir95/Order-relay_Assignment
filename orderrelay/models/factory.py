"""Build a queue model from a StationConfig-style description.

Owner: Coder 2.
AGREED: `model` strings are the ones used in config.py: mm1, mm1k, mmc, mmck, mminf, mmnn.
Arguments that do not apply to a model are ignored (e.g. `servers` for mm1 / mminf), except
mmnn, where capacity (if given) must equal servers.
"""

from .mm1 import MM1Model
from .mm1k import MM1KModel
from .mmc import MMcModel
from .mmck import MMcKModel
from .mminf import MMInfModel
from .mmnn import MMnnModel


def create_queue_model(kind, service_rate, servers=1, capacity=None):
    if kind == "mm1":
        return MM1Model(service_rate)
    if kind == "mm1k":
        return MM1KModel(service_rate, capacity)
    if kind == "mmc":
        return MMcModel(service_rate, servers)
    if kind == "mmck":
        return MMcKModel(service_rate, servers, capacity)
    if kind == "mminf":
        return MMInfModel(service_rate)
    if kind == "mmnn":
        if capacity is not None and capacity != servers:
            raise ValueError("mmnn requires capacity == servers")
        return MMnnModel(service_rate, servers)
    raise ValueError(f"Unknown queue model {kind!r}")
