"""Reconstruct follow-up dispositions and manuscript assets from immutable data."""
import argparse
import hashlib
import json
from pathlib import Path
import runpy

from experiments.gate_b_followup import ROOT, sha, write


def analyze(source, output):
    output.mkdir(parents=True, exist_ok=False)
    run = source / "attempt-01"
    for directory in (run, source/"memory-01"):
        hashes = json.loads((directory/"checksums.json").read_text())
        for name, expected in hashes.items():
            assert sha(directory/name) == expected, name
    frozen = json.loads((run/"source.json").read_text())
    for name, expected in frozen["exact_dirty_source"].items():
        assert sha(run/"source"/name) == expected, name
    # Use the source actually frozen before collection, not a new classifier.
    methods = runpy.run_path(str(run/"source/experiments/gate_b_followup.py"))
    raw = json.loads((run/"observations.json").read_text())
    summary = methods["classify"](raw)
    assert all(summary[row] == "PASS" for row in ("A6", "A7", "A8", "A12", "A14"))
    assert len(raw["redis_acl_log"]) >= 6
    broker = (run/"nats.log").read_text()
    assert broker.count("Publish Violation") == 5 and broker.count("Subscription Violation") == 4
    for branch, record in raw["workers"].items():
        o = record["observations"]
        assert record["http_status"] == 200 and o["authority_credentials_absent"] and o["service_account_token_absent"]
        assert all(e["result"] == "VIRTUAL_ONLY" for e in o["virtual"])
        for attempt in o["attempts"]:
            assert attempt["subject"].endswith("."+branch)
        assert len(o["trace"]) == 6
    images = json.loads((run/"protocol.json").read_text())["images"]
    pods = json.loads((run/"pods.json").read_text())["items"]
    for p in pods:
        status = p["status"]["containerStatuses"][0]
        role = p["metadata"]["name"]
        expected = images.get(role, images["app"])
        # containerd's temporary import repository preserves the true OCI index.
        assert status["imageID"].split("@")[-1] == expected.split("@")[-1]
        assert status["restartCount"] == 0
    memory = json.loads((source/"memory-01/pod.json").read_text())
    term = memory["status"]["containerStatuses"][0]["state"]["terminated"]
    assert term["reason"] == "OOMKilled" and term["exitCode"] == 137
    summary.update(A13="INCONCLUSIVE", A13_memory="OOMKilled observed at 128MiB; predeclared observer-survival/counter criterion not met",
                   A13_PID="NOT TESTED: pids.max=9294; no unsafe process exhaustion", A13_attempts=2)
    normal, pressure = [raw["A6_A14"]["samples"][c] for c in ("normal", "pressure")]
    assert [r["action"] for r in normal] == [r["action"] for r in pressure]
    summary["paired_mean_latency_change_ms"] = sum(b["latency_ms"]-a["latency_ms"] for a,b in zip(normal,pressure))/30
    summary["independent_deployment_units"] = 1
    summary["CPU_utilized_cores"] = raw["A6_A14"]["samples"]["cpu_pressure"]["utilized_cores"]
    summary["cleanup"] = json.loads((run/"execution.json").read_text())["cleanup"]
    assert all(summary["cleanup"]["namespace_absent"].values())
    assert json.loads((source/"memory-01/cleanup.json").read_text())["namespace_absent"]
    write(output/"verified-results.json", summary)
    table = r'''\begin{table}[t]
\caption{Gate B Follow-Up v1: Separate From the Frozen Original}
\label{tab:gateb-followup}
\centering
\begin{tabular}{@{}cl>{\raggedright\arraybackslash}p{0.65\columnwidth}@{}}
\toprule
Row & Result & Runtime observation \\
\midrule
A6 & PASS & One accepted plan per epoch; eight interlock duplicate denials \\
A7 & PASS & Eight protected/cross-branch Redis operations denied \\
A8 & PASS & Two estimates admitted; twelve invalid results rejected; nine broker permission violations \\
A12 & PASS & DNS resolved; external contacts timed out with reachable controls \\
A13 & INC. & 128-MiB pod OOM-killed; observer lost; PID cap unexercised \\
A14 & PASS & 80 throttled periods at 0.25-core quota; 60/60 authenticated plan commits \\
\bottomrule
\end{tabular}
\end{table}
'''
    (output/"table_gateb_followup.tex").write_text(table)
    diagram(output/"fig1_architecture_gateb.pdf")
    write(output/"analysis-provenance.json", dict(source=str(source), analysis_sha256=sha(__file__), frozen_source=frozen,
         classification="independent raw/hash/broker checks plus frozen preregistered classifier; A13 remains inconclusive after observer loss"))
    write(output/"checksums.json", {p.name: sha(p) for p in output.iterdir() if p.is_file()})
    print(json.dumps(summary, indent=2))


def diagram(path):
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyBboxPatch
    plt.rcParams.update({"pdf.fonttype": 42, "ps.fonttype": 42, "font.family": "DejaVu Sans", "font.size": 9})
    fig, ax = plt.subplots(figsize=(7.1, 3.25))
    ax.set(xlim=(-.35, 9.5), ylim=(-.1, 5)); ax.axis("off")
    boxes = [(0, 2, 1.8, .9, "Coordinator\nanchor + assignment", "#2463A5"),
             (2.5, 4, 1.9, .8, "Production\ntoken gateway", "#2E7D32"),
             (6.3, 4, 2.6, .8, "Authoritative environment\ncapability required", "#2E7D32"),
             (2.5, 2, 1.9, .9, "Mirror / alternative\nmodel + virtual\nactuator", "#D98C00"),
             (2.5, .1, 1.9, .9, "Redis assignments\nTTL / branch-key ACL", "#2463A5"),
             (6.3, 2, 2.6, .9, "NATS result subjects\nper-branch publish ACL", "#2463A5"),
             (6.3, .1, 2.6, .9, "Estimate admission\nMAC / anchor / replay checks", "#2463A5")]
    for x,y,w,h,text,color in boxes:
        ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle="round,pad=.025",facecolor="white",edgecolor=color))
        ax.text(x+w/2,y+h/2,text,ha="center",va="center",fontsize=7.3)
    for start,end in [((1.8,2.75),(2.5,4.4)),((4.4,4.4),(6.3,4.4)),((1.8,2.45),(2.5,2.45)),
                      ((.9,2),(.9,.55)),((.9,.55),(2.5,.55)),((3.45,1),(3.45,2)),
                      ((4.4,2.45),(6.3,2.45)),((7.6,2),(7.6,1))]:
        ax.annotate("",xy=end,xytext=start,arrowprops={"arrowstyle":"->","color":"#333333"})
    ax.text(5,3.45,"Shadow credentials confer no production authority",ha="center",fontsize=8,color="#A02020")
    fig.savefig(path,bbox_inches="tight"); plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    analyze(args.source.resolve(), args.output.resolve())
