"""Run paired runtime benchmarks over identical generated traces and export CSV."""
from __future__ import annotations
import argparse, asyncio, csv, json, subprocess, tempfile
import shutil
import sys
import math
from pathlib import Path
from .workload import generate_trace

ROOT=Path(__file__).resolve().parents[2]
JAVA_SOURCE=ROOT/"java"/"src"/"main"/"java"/"orderrelay"/"benchmark"/"VirtualThreadBenchmark.java"

def compile_java(build: Path, executable):
    build.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(JAVA_SOURCE, build / JAVA_SOURCE.name)
    subprocess.run([executable, "-d", ".", JAVA_SOURCE.name], cwd=build,
                   check=True, timeout=120)


def run_java(trace: Path, scale: float, build: Path, executable):
    shutil.copyfile(trace, build / "trace.csv")
    shutil.copyfile(str(trace) + ".stations.csv", build / "trace.csv.stations.csv")
    cp = subprocess.run(
        [executable, "-cp", ".", "orderrelay.benchmark.VirtualThreadBenchmark",
         "trace.csv", str(scale)], cwd=build, check=True, capture_output=True,
        text=True, timeout=180)
    return json.loads(cp.stdout.strip().splitlines()[-1])


def run_python(args, mechanism, trace):
    executable = args.python_free if mechanism == "free" else args.python_async
    flag = "0" if mechanism == "free" else "1"
    command = [executable, "-X", f"gil={flag}", "-B", "-m",
               "orderrelay.runtime_benchmark.worker", mechanism, str(trace),
               str(args.time_scale), str(args.workers)]
    try:
        process = subprocess.run(command, check=True, capture_output=True,
                                 text=True, timeout=180)
    except subprocess.CalledProcessError as error:
        raise RuntimeError(error.stderr.strip()) from error
    return json.loads(process.stdout)

async def run(args):
    output=Path(args.output)
    output.parent.mkdir(parents=True,exist_ok=True)
    fields=["load_level","arrival_rate","replication","seed","status","error",
      "mechanism","requests_submitted","requests_completed","requests_dropped","throughput_rps",
      "mean_response_time_s","median_response_time_s","p95_response_time_s","cpu_time_s",
      "cpu_utilization_one_core_pct","peak_traced_python_memory_bytes","heap_used_bytes_end",
      "wall_time_s","time_scale","gil_enabled","worker_threads","available_processors","virtual_thread_per_request"]
    build=Path(args.java_build)
    if not args.skip_java: compile_java(build, args.javac)
    records=[]
    with tempfile.TemporaryDirectory(prefix="orderrelay-traces-") as td:
        td=Path(td)
        for level,rate in (("low",1.5),("normal",3.0),("high",4.5)):
            if args.load_levels and level not in args.load_levels: continue
            for rep in range(args.replications):
                seed=args.seed+rep
                trace=td/f"{level}_{rep+1}.csv"
                count=generate_trace(trace,rate,args.duration,seed)
                print(f"[{level} rep {rep+1}] shared trace: {count} requests, seed={seed}",flush=True)
                common={"load_level":level,"arrival_rate":rate,"replication":rep+1,"seed":seed}
                for mechanism in ("python_asyncio","python_free_threaded","java21_virtual_threads"):
                    try:
                        if mechanism=="python_asyncio":
                            result=run_python(args,"asyncio",trace)
                        elif mechanism=="python_free_threaded":
                            result=run_python(args,"free",trace)
                        elif args.skip_java:
                            raise RuntimeError("Java execution skipped by --skip-java")
                        else:
                            result=run_java(trace,args.time_scale,build,args.java)
                        records.append({**common,"status":"completed","error":"",**result})
                        print(f"  {mechanism}: {result['requests_completed']} completed in {result['wall_time_s']:.4f}s",flush=True)
                    except Exception as exc:
                        records.append({**common,"status":"skipped_or_failed","error":str(exc),"mechanism":mechanism})
                        print(f"  {mechanism}: NOT RUN: {exc}",flush=True)
    with output.open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore")
        writer.writeheader();writer.writerows(records)
    print(f"Wrote {len(records)} mechanism-run records to {output}")
    failures = [row for row in records if row["status"] != "completed"
                and not (args.skip_java and row["mechanism"] == "java21_virtual_threads")]
    if failures:
        raise SystemExit(1)

def main():
    p=argparse.ArgumentParser(description="Paired OrderRelay runtime benchmark (not the DES)")
    p.add_argument("--duration",type=float,default=1000.0,help="virtual workload duration in seconds")
    p.add_argument("--replications",type=int,default=10)
    p.add_argument("--seed",type=int,default=1000)
    p.add_argument("--time-scale",type=float,default=0.001,help="wall seconds per virtual second for modeled arrival/service latency")
    p.add_argument("--workers",type=int,default=32)
    p.add_argument("--load-levels",nargs="*",choices=("low","normal","high"))
    p.add_argument("--output",default="runtime_benchmark_results.csv")
    p.add_argument("--java-build",default="build/java")
    p.add_argument("--skip-java",action="store_true")
    p.add_argument("--python-async", default=sys.executable)
    p.add_argument("--python-free", default=sys.executable)
    p.add_argument("--java", default="java")
    p.add_argument("--javac", default="javac")
    a=p.parse_args()
    if not math.isfinite(a.duration) or not math.isfinite(a.time_scale) or a.duration<=0 or a.replications<1 or a.time_scale<=0 or a.workers<2:p.error("duration and time-scale must be finite and positive; replications 1+; workers 2+")
    asyncio.run(run(a))
if __name__=="__main__":main()
