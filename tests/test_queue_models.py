"""
FILE OWNER: CODER 2
PURPOSE: Unit tests for the six queue-model admission rules.
IMPLEMENTATION CHECKLIST:
- Add boundary tests for each model, including M/M/1, M/M/∞, M/M/n/n, M/M/c/K, and M/M/1/K.
- Cover immediate service versus waiting versus rejection separately.
- Check invalid server counts and capacity configurations.
"""

from orderrelay.models.mmc import MMc
from orderrelay.models.mminf import MMInf
from orderrelay.models.mmnn import MMnn
from orderrelay.models.mmck import MMcK


def test_mmc_has_unbounded_waiting_room():
    model = MMc(servers=2)
    assert model.can_admit(2, 100)


def test_mminf_always_starts_service():
    assert MMInf().can_start_service(1000)


def test_mmnn_rejects_when_all_servers_busy():
    model = MMnn(servers=3)
    assert not model.can_admit(3, 0)


def test_mmck_capacity_includes_service_and_waiting():
    model = MMcK(servers=2, capacity=4)
    assert model.can_admit(2, 1)
    assert not model.can_admit(2, 2)
