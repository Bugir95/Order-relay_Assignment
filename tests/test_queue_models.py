"""Owner: Coder 2. Boundary tests for the shared QueueModel behaviour (extend per model)."""

import math

import pytest

from orderrelay.models.factory import create_queue_model


def test_mm1_queues_then_fifo_handoff():
    m = create_queue_model("mm1", 1.0)
    assert m.admit("a", 0.0).service_starts
    r = m.admit("b", 0.1)
    assert r.accepted and not r.service_starts
    m.admit("c", 0.2)
    assert m.service_completed(1.0) == "b"      # FIFO: b starts next
    assert m.service_completed(2.0) == "c"
    assert m.service_completed(3.0) is None
    assert m.busy == 0


def test_mm1k_rejects_when_total_capacity_reached():
    m = create_queue_model("mm1k", 1.0, capacity=2)   # K counts the job in service
    assert m.admit("a", 0.0).accepted
    assert m.admit("b", 0.0).accepted
    r = m.admit("c", 0.0)
    assert not r.accepted and r.reason == "capacity_full"
    assert m.system_size() == 2 and m.rejected == 1


def test_mmnn_has_no_waiting_room():
    m = create_queue_model("mmnn", 1.0, servers=2, capacity=2)
    assert m.admit("a", 0.0).service_starts
    assert m.admit("b", 0.0).service_starts
    assert not m.admit("c", 0.0).accepted
    assert len(m.waiting) == 0


def test_mminf_never_blocks_or_waits():
    m = create_queue_model("mminf", 1.0)
    assert m.servers == math.inf
    assert all(m.admit(i, 0.0).service_starts for i in range(1000))
    assert len(m.waiting) == 0


def test_mmc_and_mmck_use_servers_then_queue():
    c = create_queue_model("mmc", 1.0, servers=2)
    assert [c.admit(i, 0.0).service_starts for i in range(3)] == [True, True, False]
    ck = create_queue_model("mmck", 1.0, servers=2, capacity=3)
    assert [ck.admit(i, 0.0).accepted for i in range(4)] == [True, True, True, False]


def test_invalid_parameters_and_completion():
    with pytest.raises(ValueError):
        create_queue_model("mmck", 1.0, servers=3, capacity=2)
    with pytest.raises(ValueError):
        create_queue_model("nope", 1.0)
    with pytest.raises(RuntimeError):
        create_queue_model("mm1", 1.0).service_completed(1.0)
