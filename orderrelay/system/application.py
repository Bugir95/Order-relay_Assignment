
"""OrderRelay six-station queueing network on the supplied BkSys framework."""
from __future__ import annotations
import random
from collections.abc import Callable
from bkitevsim.core import Event
from orderrelay.simulation.engine import AsyncDES, SequentialDES
from orderrelay.system.config import OrderRelayConfig
from orderrelay.system.lps import SourceLP, QueueStationLP, SinkLP, STATION_IDS, SINK
from orderrelay.metrics.collector import MetricsCollector

NEXT = {"S1": STATION_IDS["S2"], "S2": STATION_IDS["S3"], "S3": STATION_IDS["S4"],
        "S4": STATION_IDS["S5"], "S5": STATION_IDS["S6"], "S6": SINK}


def _build_lps(config: OrderRelayConfig, metrics: MetricsCollector):
    source = SourceLP(0, config, random.Random(config.seed), metrics)
    lps = [source]
    for name, lp_id in STATION_IDS.items():
        station = config.stations[name]
        lps.append(QueueStationLP(lp_id, name, station, NEXT[name], config,
                                  random.Random(config.seed + lp_id * 1009), metrics))
    lps.append(SinkLP(SINK, metrics))
    return lps


def _make_result(config: OrderRelayConfig, metrics: MetricsCollector, runtime: dict) -> dict:
    result = metrics.result(config.end_time, {
        name: (None if cfg.model == "M/M/inf" else cfg.servers)
        for name, cfg in config.stations.items()
    })
    result["runtime"] = runtime
    result["configuration"] = {
        "arrival_rate": config.arrival_rate,
        "end_time": config.end_time,
        "warmup_time": config.warmup_time,
        "measurement_duration": config.end_time - config.warmup_time,
        "seed": config.seed,
        "shipper_reject_probability": config.shipper_reject_probability,
        "payment_max_retries": config.payment_max_retries,
        "shipper_max_retries": config.shipper_max_retries,
        "retry_backoff": config.retry_backoff,
        "stations": {k: vars(v) for k, v in config.stations.items()},
    }
    return result


async def run_orderrelay(config: OrderRelayConfig | None = None) -> dict:
    """Run using the BkSys coroutine event loop and asyncio task coordination."""
    config = config or OrderRelayConfig()
    config.validate()
    metrics = MetricsCollector()
    engine = AsyncDES(config.end_time)
    for lp in _build_lps(config, metrics):
        engine.register(lp)
    runtime = await engine.run_async()
    runtime["dispatcher"] = "bkys_asyncio_coroutine"
    return _make_result(config, metrics, runtime)


def run_orderrelay_sequential(
    config: OrderRelayConfig | None = None,
    *,
    on_scheduled: Callable[[Event], None] | None = None,
) -> dict:
    """Run the same OrderRelay LPs using BkSys SequentialEventDispatcher."""
    config = config or OrderRelayConfig()
    config.validate()
    metrics = MetricsCollector()
    dispatcher = SequentialDES(end_time=config.end_time, on_scheduled=on_scheduled)
    for lp in _build_lps(config, metrics):
        dispatcher.register_lp(lp)
    runtime = dispatcher.run()
    runtime = {
        "events_processed": runtime["events_processed"],
        "virtual_time": dispatcher.current_time,
        "wall_time": runtime["wall_time"],
        "logical_processes": len(dispatcher.lps),
        "dispatcher": "bkys_sequential",
    }
    return _make_result(config, metrics, runtime)
