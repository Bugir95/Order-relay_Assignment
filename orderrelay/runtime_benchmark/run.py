"""Run paired runtime benchmarks over identical generated traces and export CSV."""
from __future__ import annotations
import argparse, asyncio, csv, json, subprocess, tempfile
from pathlib import Path
from .workload import generate_trace
from .python_runners import run_asyncio, run_free_threaded

ROOT=Path(__file__).resolve().parents[2]
JAVA_SOURCE=ROOT/"java"/"src"/"main"/"java"/"orderrelay"/"benchmark"/"VirtualThreadBenchmark.java"

def compile_java(build: Path):
    build.mkdir(parents=True,exist_ok=True)
    subprocess.run(["javac","-d",str(build),str(JAVA_SOURCE)],check=True)

def run_java(trace: Path, scale: float, build: Path):
    cp=subprocess.run(["java","-cp",str(build),"orderrelay.benchmark.VirtualThreadBenchmark",
                       str(trace),str(scale)],check=True,capture_output=True,text=True)
    return json.loads(cp.stdout.strip().splitlines()[-1])

async def run(args):
    output=Path(args.output)
    output.parent.mkdir(parents=True,exist_ok=True)
    fields=["load_level","arrival_rate","replication","seed","status","error",
      "mechanism","requests_submitted","requests_completed","requests_dropped","throughput_rps",
      "mean_response_time_s","median_response_time_s","p95_response_time_s","cpu_time_s",
      "cpu_utilization_one_core_pct","peak_traced_python_memory_bytes","heap_used_bytes_end",
      "wall_time_s","time_scale","gil_enabled","worker_threads","available_processors","virtual_thread_per_request"]
    build=Path(args.java_build)
    if not args.skip_java: compile_java(build)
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
                            result=await run_asyncio(trace,args.time_scale)
                        elif mechanism=="python_free_threaded":
                            result=run_free_threaded(trace,args.time_scale,args.workers)
                        elif args.skip_java:
                            raise RuntimeError("Java execution skipped by --skip-java")
                        else:
                            result=run_java(trace,args.time_scale,build)
                        records.append({**common,"status":"completed","error":"",**result})
                        print(f"  {mechanism}: {result['requests_completed']} completed in {result['wall_time_s']:.4f}s",flush=True)
                    except Exception as exc:
                        records.append({**common,"status":"skipped_or_failed","error":str(exc),"mechanism":mechanism})
                        print(f"  {mechanism}: NOT RUN: {exc}",flush=True)
    with output.open("w",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore")
        writer.writeheader();writer.writerows(records)
    print(f"Wrote {len(records)} mechanism-run records to {output}")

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
    a=p.parse_args()
    if a.duration<=0 or a.replications<1 or a.time_scale<=0 or a.workers<1:p.error("duration, time-scale, replications, and workers must be positive")
    asyncio.run(run(a))
if __name__=="__main__":main()
