"""Independent finite sustained study; never reuses the closed Cycle 6 identity."""
import argparse
from dataclasses import asdict
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from csc.contracts import Config
from experiments.architecture_study import sha, write, seal, preflight
from experiments.cycle6_campaign import available_memory, terminate_tree


def slope(rows, name, low, high):
    pairs = [(r["epoch"], r[name]) for r in rows if low <= r["epoch"] <= high and r.get(name) is not None]
    if len(pairs) < 2:
        return None
    mx = sum(x for x,y in pairs)/len(pairs)
    my = sum(y for x,y in pairs)/len(pairs)
    return sum((x-mx)*(y-my) for x,y in pairs)/sum((x-mx)**2 for x,y in pairs)


def freeze(output, runtime, corrected=False):
    output.mkdir(parents=True, exist_ok=False)
    config = Config(duration_epochs=10000, warmup_epochs=500, random_seed=94729,
                    execution_mode="asynchronous", worker_mode="warm", shadow_count=2,
                    max_shadow_slots=3, production_period_s=.04, shadow_result_deadline_s=1)
    write(output / "config.json", asdict(config.validate()))
    shutil.copyfile(__file__, output / "method.py")
    shutil.copyfile("research/operational/CSC_RESOURCE_PROTOCOL.md", output / "protocol.md")
    driver_hashes={}
    if corrected:
        for name in ('experiments/architecture_study.py','experiments/cycle6_campaign.py','experiments/cycle6_faults.py'):
            target=output/'driver-source'/name;target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(name,target);driver_hashes[name]=sha(target)
    write(output / "frozen.json", {"runtime": str(runtime.resolve()), "runtime_freeze_sha256": sha(runtime / "frozen.json"),
                                  "epochs":10000,"seed":94729,"protocol_sha256":sha(output / "protocol.md"),
                                  "method_sha256":sha(output / "method.py"),"config_sha256":sha(output / "config.json"),
                                  "primary":"descriptive RSS/Python late-run slopes; no indefinite-boundedness claim",
                                  "timeout_s":1200,"memory_min_bytes":2*1024**3,
                                  "startup_reserve_bytes":384*1024**2 if corrected else 0,
                                  "driver_source_sha256":driver_hashes,
                                  "source_scope":"corrected worker-reservation accounting" if corrected else "historical runtime identity",
                                  "comparison":"One paired workload seed, descriptive source comparison only; host timing differs. Original archive unchanged."})
    seal(output,"FROZEN")


def execute(frozen, output):
    frozen,output=frozen.resolve(),output.resolve()
    spec=json.loads((frozen/"frozen.json").read_text())
    for n,h in json.loads((frozen/"archive.json").read_text())["sha256"].items():
        if sha(frozen/n)!=h: raise ValueError("sustained freeze mismatch")
    runtime=Path(spec["runtime"])
    if sha(runtime/"frozen.json")!=spec["runtime_freeze_sha256"]: raise ValueError("runtime identity")
    if (runtime/"archive.json").exists():
        for n,h in json.loads((runtime/"archive.json").read_text())["sha256"].items():
            if sha(runtime/n)!=h: raise ValueError("runtime package mismatch")
    else:
        for n,h in json.loads((runtime/"frozen.json").read_text())["source_sha256"].items():
            if sha(runtime/"source"/n)!=h:raise ValueError("runtime source closure mismatch")
    output.mkdir(parents=True,exist_ok=False)
    status="FAILED"
    samples=[]
    try:
        ready=preflight(output)
        ready['startup_reserve_bytes']=spec.get('startup_reserve_bytes',0)
        write(output/"preflight.json",ready)
        if ready['available_memory_bytes']<spec['memory_min_bytes']+ready['startup_reserve_bytes']:
            raise RuntimeError('resource preflight: 2GiB floor plus startup reserve unavailable')
        command=[sys.executable,"-m","csc",str(frozen/"config.json"),"--output",str(output),"--experiment-id","continuous-94729"]
        write(output/"command.json",{"argv":command,"cwd":str(runtime/"source"),"freeze_sha256":sha(frozen/"frozen.json")})
        with (output/"stdout.txt").open("x") as out,(output/"stderr.txt").open("x") as err:
            child=subprocess.Popen(command,cwd=runtime/"source",stdout=out,stderr=err,
                                   creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)
            began=time.monotonic()
            try:
                while child.poll() is None:
                    mem,disk=available_memory(),shutil.disk_usage(output).free
                    elapsed=time.monotonic()-began
                    samples.append(dict(elapsed_s=elapsed,available_memory_bytes=mem,free_disk_bytes=disk))
                    if min(mem,disk)<2*1024**3 or elapsed>spec["timeout_s"]:
                        raise RuntimeError(f"safety stop: memory={mem}, disk={disk}, elapsed={elapsed}")
                    time.sleep(.5)
                if child.returncode: raise RuntimeError(f"native run exit {child.returncode}")
            finally:
                if child.poll() is None:
                    write(output/"owned_cleanup.json",{"errors":terminate_tree(child)})
        path=output/"continuous-94729"
        rows=[json.loads(l) for l in (path/"resource_metrics.jsonl").read_text().splitlines()]
        assert [r["epoch"] for r in rows]==list(range(10000))
        native=json.loads((path/"summary.json").read_text())
        report={"epochs":len(rows),"seed":94729,"replication_units":1,"native_summary":native,
                "slopes_bytes_per_epoch":{k:{"500_4999":slope(rows,k,500,4999),"5000_9999":slope(rows,k,5000,9999)}
                    for k in ("coordinator_rss_bytes","coordinator_python_current_bytes","artifact_storage_bytes")},
                "maxima":{k:max(r[k] for r in rows if r.get(k) is not None) for k in
                    ("worker_count","physical_inflight_tasks","physical_inflight_bytes","pending_epochs","result_ledger_size")},
                "limits":["One finite software run; slopes are descriptive, no epoch-independent inference.",
                          "Append-only archive growth is intentional; a finite run cannot establish indefinite boundedness."]}
        write(output/"analysis.json",report)
        status="COMPLETE"
    except Exception as exc:
        write(output/"failure.json",{"exception":type(exc).__name__,"reason":str(exc)})
        status="BLOCKED" if "safety" in str(exc) or "preflight" in str(exc) else "FAILED"
    finally:
        write(output/"monitor.json",samples)
        seal(output,status)
    print(json.dumps({"status":status,"output":str(output)}),flush=True)


if __name__=="__main__":
    assert slope([dict(epoch=i,x=2*i+3) for i in range(5)],"x",0,4)==2
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command",choices=("freeze","execute"))
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--runtime",type=Path)
    parser.add_argument("--frozen",type=Path)
    parser.add_argument("--corrected",action="store_true")
    args=parser.parse_args()
    if args.command=="freeze": freeze(args.output,args.runtime,args.corrected)
    else: execute(args.frozen,args.output)
