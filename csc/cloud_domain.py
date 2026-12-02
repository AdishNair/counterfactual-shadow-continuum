"""Cloud replica decisions in a bounded queueing test world, NOT a deployment.

One tick is one second. At a tick boundary, arrivals join a FIFO of at most 256
requests. Each active replica supplies one CPU-second per tick. Requests do not
share replicas within a tick; a replica serves its FIFO request until that request
finishes, then can take another. Completion timestamps have one-second resolution.
Scaling takes two ticks, including scale-in; queued requests survive scaling.
The fluid estimator uses past mean service time and approximate waiting latency.
"""
from dataclasses import dataclass, field
from copy import deepcopy
import math
import random
from typing import ClassVar

from .domains import CLOUD, actions


@dataclass
class CloudState:
    domain_id: ClassVar[str] = CLOUD
    schema_version: int = 1
    state_version: int = 0
    input_sequence_watermark: int = -1
    rng_seed: int = 1
    replicas: int = 2
    target_replicas: int = 2
    scale_remaining: int = 0
    service_mean_s: float = .5
    arrival_rate_rps: float = 0
    queue: list = field(default_factory=list)
    policy_context: dict = field(default_factory=lambda: {"version": "cloud-threshold-v1"})

    def validate(self):
        for name in ("state_version", "rng_seed", "scale_remaining"):
            if type(getattr(self, name)) is not int or getattr(self, name) < 0:
                raise ValueError("invalid cloud counter")
        if self.schema_version != 1 or type(self.input_sequence_watermark) is not int or self.input_sequence_watermark < -1:
            raise ValueError("invalid cloud schema/watermark")
        if any(type(n) is not int or not 1 <= n <= 3 for n in (self.replicas, self.target_replicas)) or self.scale_remaining > 2:
            raise ValueError("invalid replica state")
        if any(type(x) not in (int, float) or not math.isfinite(x) or not 0 < x <= 100 for x in (self.service_mean_s,)):
            raise ValueError("invalid service estimate")
        if type(self.arrival_rate_rps) not in (float, int) or not math.isfinite(self.arrival_rate_rps) or not 0 <= self.arrival_rate_rps <= 64:
            raise ValueError("invalid arrival observation")
        if not isinstance(self.queue, list) or len(self.queue) > 256:
            raise ValueError("invalid cloud queue")
        for job in self.queue:
            if not isinstance(job, dict) or set(job) != {"arrival", "remaining"}:
                raise ValueError("invalid queued request")
            if type(job["arrival"]) is not int or not 0 <= job["arrival"] <= self.input_sequence_watermark:
                raise ValueError("invalid request timestamp")
            if type(job["remaining"]) not in (int, float) or not math.isfinite(job["remaining"]) or not 0 < job["remaining"] <= 100:
                raise ValueError("invalid request work")
        if self.policy_context != {"version": "cloud-threshold-v1"}:
            raise ValueError("unsupported cloud policy")
        return self


@dataclass(frozen=True)
class CloudEvent:
    event_id: str
    experiment_id: str
    sequence_number: int
    event_time: int
    epoch: int
    service_times_s: list
    source: str = "declared-realized-workload-replay-v1"

    def validate(self):
        if any(type(x) is not int or x < 0 for x in (self.sequence_number, self.event_time, self.epoch)) or self.event_time != self.sequence_number:
            raise ValueError("invalid cloud event clock")
        if self.source != "declared-realized-workload-replay-v1" or not isinstance(self.service_times_s, list) or len(self.service_times_s) > 64:
            raise ValueError("invalid cloud input contract")
        if any(type(x) not in (int, float) or not math.isfinite(x) or not 0 < x <= 100 for x in self.service_times_s):
            raise ValueError("invalid service work")
        return self


def decide(state):
    demand = len(state.queue) + state.arrival_rate_rps * state.service_mean_s
    return f"replicas-{3 if demand > 2 else 1 if demand < .7 else 2}"


def workload(config, experiment_id):
    rng = random.Random(config.random_seed)
    for seq in range(config.duration_epochs * config.horizon_ticks):
        base = 1 if config.workload_profile == "light" else (6 if (seq // 15) % 2 else 2)
        count = rng.randrange(base + 1)
        work = [rng.choice((.25, .5, .5, 1.5)) for _ in range(count)]
        yield CloudEvent(f"request-batch-{seq}", experiment_id, seq, seq, seq // config.horizon_ticks, work)


class CloudProductionWorld:
    def __init__(self, state, capability, config):
        self.__state = deepcopy(state).validate()
        self.__capability = capability
        self.action = None
        self.audit = []
        self.denied_mutations = 0

    def snapshot_state(self):
        return deepcopy(self.__state)

    def apply_plan(self, action, capability, correlation_id):
        if capability is not self.__capability:
            self.denied_mutations += 1
            raise PermissionError("authoritative mutation requires gateway capability")
        if action not in actions(CLOUD):
            raise ValueError("invalid replica action")
        target = int(action[-1])
        state = self.__state
        if target != state.target_replicas:
            state.target_replicas, state.scale_remaining = target, 2
        self.action = action
        self.audit.append({"correlation_id": correlation_id, "action": action})

    def step(self, event, tick):
        event.validate()
        s = self.__state
        if self.action is None or event.sequence_number != s.input_sequence_watermark + 1:
            raise ValueError("production plan/input gap")
        if s.scale_remaining == 0:
            s.replicas = s.target_replicas
        else:
            s.scale_remaining -= 1
        rejected = max(0, len(s.queue) + len(event.service_times_s) - 256)
        for work in event.service_times_s[:256 - len(s.queue)]:
            s.queue.append({"arrival": event.event_time, "remaining": work})
        latencies, deferred, used = [], [], 0
        # Each replica receives a fresh per-tick budget; a request has one owner.
        for _ in range(s.replicas):
            budget = 1.0
            unfinished = None
            while s.queue and budget > 0:
                job = s.queue.pop(0)
                consumed = min(budget, job["remaining"])
                budget -= consumed
                used += consumed
                job["remaining"] -= consumed
                if job["remaining"] <= 1e-12:
                    latencies.append(event.event_time + 1 - job["arrival"])
                else:
                    unfinished = job
                    break
            if unfinished is not None:
                # Keep partially served requests for the next tick, outside this
                # tick's dispatch queue so two replicas never serve the same job.
                deferred.append(unfinished)
        s.queue = deferred + s.queue
        s.arrival_rate_rps = len(event.service_times_s)
        if event.service_times_s:
            s.service_mean_s = sum(event.service_times_s) / len(event.service_times_s)
        s.input_sequence_watermark = event.sequence_number
        s.state_version += 1
        return {"sequence_number": event.sequence_number, "queue_length": len(s.queue),
                "replicas": s.replicas, "utilization": used / s.replicas,
                "latencies_s": latencies, "rejected": rejected,
                "sla_violations": sum(x > 2 for x in latencies)}


class CloudModel:
    """Fluid CPU-capacity estimate; no authoritative object or capability."""
    def __init__(self, state, config):
        self.state = deepcopy(state)
        self.backlog = float(len(state.queue))
        self.initial_mean = state.service_mean_s

    def step(self, event, action, tick):
        s = self.state
        target = int(action[-1])
        if tick == 0 and target != s.target_replicas:
            s.target_replicas, s.scale_remaining = target, 2
        if s.scale_remaining:
            s.scale_remaining -= 1
        else:
            s.replicas = target
        offered = self.backlog + len(event.service_times_s)
        rejected = max(0, offered - 256)
        offered = min(256, offered)
        served = min(offered, s.replicas / self.initial_mean)
        latency = 1 + self.backlog * self.initial_mean / s.replicas
        self.backlog = offered - served
        s.queue = [{"arrival": event.event_time, "remaining": self.initial_mean}
                   for _ in range(math.ceil(self.backlog))]
        s.input_sequence_watermark = event.sequence_number
        s.state_version += 1
        return {"sequence_number": event.sequence_number, "queue_length": self.backlog,
                "replicas": s.replicas, "utilization": served * self.initial_mean / s.replicas,
                "latencies_s": [latency] * int(served), "rejected": rejected,
                "sla_violations": int(served) if latency > 2 else 0}


def cloud_metrics(trace):
    latencies = sorted(x for row in trace for x in row["latencies_s"])
    def percentile(q):
        return latencies[max(0, math.ceil(q * len(latencies)) - 1)] if latencies else 0
    return {"mean_latency_s": sum(latencies) / len(latencies) if latencies else 0,
            "p95_latency_s": percentile(.95), "p99_latency_s": percentile(.99),
            "throughput_rps": len(latencies) / len(trace) if trace else 0,
            "completed_requests": len(latencies), "rejected_requests": sum(r["rejected"] for r in trace),
            "final_queue": trace[-1]["queue_length"] if trace else 0,
            "replica_seconds": sum(r["replicas"] for r in trace),
            "sla_violations": sum(r["sla_violations"] for r in trace)}
