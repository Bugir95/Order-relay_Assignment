"""Asyncio and free-threaded Python wall-clock workload runners."""
from __future__ import annotations
import asyncio
import concurrent.futures
import os
import math
import statistics
import sys
import sysconfig
import threading
import time
import tracemalloc
from pathlib import Path
from .workload import STATIONS, PAYMENT_MAX_RETRIES, RETRY_BACKOFF, load_trace



class FairSemaphore:
    """FIFO permit gate for the free-threaded worker implementation."""
    def __init__(self, permits: int):
        self._permits = permits
        self._next_ticket = 0
        self._serving = 0
        self._condition = threading.Condition()

    def acquire(self):
        with self._condition:
            ticket = self._next_ticket
            self._next_ticket += 1
            while ticket != self._serving or self._permits == 0:
                self._condition.wait()
            self._permits -= 1
            self._serving += 1
            self._condition.notify_all()

    def release(self):
        with self._condition:
            self._permits += 1
            self._condition.notify_all()


def gil_status() -> bool:
    check = getattr(sys, "_is_gil_enabled", None)
    return bool(check()) if check else True

def verify_free_threaded() -> None:
    if sys.version_info < (3, 13) or not sysconfig.get_config_var("Py_GIL_DISABLED"):
        raise RuntimeError("Mechanism 2 requires a Python 3.13+ free-threaded build (Py_GIL_DISABLED=1).")
    if gil_status():
        raise RuntimeError("This interpreter currently has the GIL enabled. Use a free-threaded interpreter.")

def _percentile(values: list[float], q: float) -> float:
    if not values: return 0.0
    ordered = sorted(values)
    return ordered[max(0, math.ceil(len(ordered) * q) - 1)]

def _base_result(mechanism, rows, latencies, completed, dropped, start, cpu_start, peak_bytes):
    wall = time.perf_counter()-start
    cpu = time.process_time()-cpu_start
    return {
        "mechanism": mechanism, "requests_submitted": len(rows),
        "requests_completed": completed, "requests_dropped": dropped,
        "throughput_rps": completed/wall if wall else 0.0,
        "mean_response_time_s": statistics.fmean(latencies) if latencies else 0.0,
        "median_response_time_s": statistics.median(latencies) if latencies else 0.0,
        "p95_response_time_s": _percentile(latencies, .95),
        "cpu_time_s": cpu, "cpu_utilization_one_core_pct": 100*cpu/wall if wall else 0.0,
        "peak_traced_python_memory_bytes": peak_bytes,
        "wall_time_s": wall,
        "gil_enabled": gil_status(),
        "time_scale": None,
    }

async def run_asyncio(trace_path, time_scale=0.001):
    if not math.isfinite(time_scale) or time_scale <= 0:
        raise ValueError('time_scale must be finite and positive')
    rows=load_trace(trace_path)
    sem={n: asyncio.Semaphore(servers) if servers else None for n,_,servers,_ in STATIONS}
    locks={n: asyncio.Lock() for n,_,_,_ in STATIONS}
    in_system={n:0 for n,_,_,_ in STATIONS}
    latencies=[]; completed=0; dropped=0
    tracemalloc.start()
    start=time.perf_counter(); cpu_start=time.process_time()
    async def request(row):
        nonlocal completed,dropped
        arrival_deadline = start + row["arrival_time"]*time_scale
        arrival_delay = arrival_deadline - time.perf_counter()
        if arrival_delay > 0:
            await asyncio.sleep(arrival_delay)
        request_start=arrival_deadline
        index=0
        payment_retries=0
        cancelled=False
        while index < len(STATIONS):
            name,_,servers,capacity=STATIONS[index]
            async with locks[name]:
                full = capacity is not None and in_system[name] >= capacity
                if not full: in_system[name]+=1
            if full:
                if name == "S4" and payment_retries < PAYMENT_MAX_RETRIES:
                    payment_retries += 1
                    await asyncio.sleep(RETRY_BACKOFF*time_scale)
                    continue
                if name in {"S4","S5"}:
                    cancelled=True
                    index=5
                    continue
                dropped += 1
                latencies.append(time.perf_counter()-request_start)
                return
            try:
                if sem[name] is not None:
                    await sem[name].acquire()
                try:
                    await asyncio.sleep(row[f"{name}_service"]*time_scale)
                finally:
                    if sem[name] is not None: sem[name].release()
            finally:
                async with locks[name]: in_system[name]-=1
            index += 1
        if cancelled:
            dropped += 1
        else:
            completed+=1
        latencies.append(time.perf_counter()-request_start)
    await asyncio.gather(*(request(r) for r in rows))
    _, peak=tracemalloc.get_traced_memory(); tracemalloc.stop()
    result=_base_result("python_asyncio",rows,latencies,completed,dropped,start,cpu_start,peak)
    result["time_scale"]=time_scale
    return result

def run_free_threaded(trace_path, time_scale=0.001, workers=None):
    verify_free_threaded()
    rows=load_trace(trace_path)
    if not math.isfinite(time_scale) or time_scale <= 0:
        raise ValueError("time_scale must be finite and positive")
    workers = (os.cpu_count() or 4) if workers is None else workers
    if workers < 2:
        raise ValueError("free-threaded mode requires at least two workers")
    sem={n: FairSemaphore(servers) if servers else None for n,_,servers,_ in STATIONS}
    locks={n: threading.Lock() for n,_,_,_ in STATIONS}
    in_system={n:0 for n,_,_,_ in STATIONS}
    latencies=[]; dropped=0; completed=0
    result_lock=threading.Lock()
    tracemalloc.start()
    start=time.perf_counter(); cpu_start=time.process_time()
    def request(row):
        nonlocal dropped,completed
        request_start=start+row["arrival_time"]*time_scale
        index=0
        payment_retries=0
        cancelled=False
        while index < len(STATIONS):
            name,_,servers,capacity=STATIONS[index]
            with locks[name]:
                full=capacity is not None and in_system[name]>=capacity
                if not full: in_system[name]+=1
            if full:
                if name=="S4" and payment_retries<PAYMENT_MAX_RETRIES:
                    payment_retries+=1
                    time.sleep(RETRY_BACKOFF*time_scale)
                    continue
                if name in {"S4","S5"}:
                    cancelled=True
                    index=5
                    continue
                with result_lock:
                    dropped+=1; latencies.append(time.perf_counter()-request_start)
                return
            try:
                if sem[name] is not None: sem[name].acquire()
                try: time.sleep(row[f"{name}_service"]*time_scale) # modeled station service latency
                finally:
                    if sem[name] is not None: sem[name].release()
            finally:
                with locks[name]: in_system[name]-=1
            index+=1
        with result_lock:
            if cancelled: dropped+=1
            else: completed+=1
            latencies.append(time.perf_counter()-request_start)
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        # The producer owns arrival pacing; sleeping requests do not occupy workers.
        pending = []
        for row in rows:
            delay = start + row["arrival_time"] * time_scale - time.perf_counter()
            if delay > 0:
                time.sleep(delay)
            pending.append(pool.submit(request, row))
        for task in pending:
            task.result()
    verify_free_threaded()
    _,peak=tracemalloc.get_traced_memory(); tracemalloc.stop()
    result=_base_result("python_free_threaded",rows,latencies,completed,dropped,start,cpu_start,peak)
    result["time_scale"]=time_scale
    result["worker_threads"]=workers
    return result
