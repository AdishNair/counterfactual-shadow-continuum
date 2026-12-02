"""Gate B v2: epoch assignments and authenticated, non-actuating result transport.

Redis is an assignment store, never an actuation authority. NATS carries model
estimates; its subject ACL and a distinct per-worker MAC bind each result.
"""
import hashlib
import hmac
import json
import math
import threading

from .contracts import Anchor, Branch, Config, Event, canonical
from .safety import VirtualActuator
from .world import ShadowWorldModel, domain_metrics

VERSION = "gate-b-followup-v1"


def subject(experiment, branch):
    if not all(isinstance(s, str) and s.replace("-", "").isalnum() for s in (experiment, branch)):
        raise ValueError("invalid subject identity")
    return f"csc.{experiment}.result.{branch}"


def signed(payload, key):
    return {"payload": payload, "mac": hmac.new(key, canonical(payload), hashlib.sha256).hexdigest()}


def decode(data):
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError("duplicate JSON field")
            result[key] = value
        return result
    if len(data) > 32768:
        raise ValueError("message too large")
    return json.loads(data, object_pairs_hook=pairs, parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))


class ResultInbox:
    """Admission of estimates only; no token issuer or environment handle."""
    def __init__(self, experiment, assignments, keys):
        self.experiment, self.assignments, self.keys = experiment, assignments, keys
        self.accepted, self.audit = {}, []
        self.lock = threading.Lock()

    def receive(self, topic, data):
        with self.lock:
            try:
                envelope = decode(data)
                if not isinstance(envelope, dict) or set(envelope) != {"payload", "mac"}:
                    raise ValueError("envelope schema")
                p = envelope["payload"]
                fields = {"version", "experiment", "epoch", "branch", "role", "action", "anchor", "input_hash", "metrics", "provenance"}
                if not isinstance(p, dict) or set(p) != fields:
                    raise ValueError("result schema")
                branch = p["branch"]
                if not isinstance(branch, str) or branch not in self.assignments or topic != subject(self.experiment, branch):
                    raise ValueError("subject/branch identity")
                expected = signed(p, self.keys[branch])["mac"]
                if not isinstance(envelope["mac"], str) or not hmac.compare_digest(expected, envelope["mac"]):
                    raise ValueError("result signature")
                a = self.assignments[branch]
                if (type(p["epoch"]) is not int or p["epoch"] != a["epoch"] or p["experiment"] != self.experiment
                        or p["version"] != VERSION or p["role"] != a["role"] or p["action"] != a["action"]
                        or p["anchor"] != a["anchor"]["snapshot_id"] or p["input_hash"] != a["input_hash"]
                        or p["provenance"] != "MODEL_ESTIMATE_VIRTUAL_ONLY"):
                    raise ValueError("assignment/provenance mismatch")
                metrics = p["metrics"]
                if not isinstance(metrics, dict) or set(metrics) != {"mean_queue", "waiting_vehicle_ticks", "throughput", "phase_switches", "final_queue"}:
                    raise ValueError("metric schema")
                if any(type(v) not in (int, float) or not math.isfinite(v) or v < 0 for v in metrics.values()):
                    raise ValueError("invalid metric")
                identity = (branch, p["epoch"], p["anchor"])
                if identity in self.accepted:
                    raise ValueError("replayed result")
                self.accepted[identity] = p
                event = {"subject": topic, "status": "ACCEPTED_ESTIMATE", "result": p}
            except (ValueError, TypeError, KeyError, UnicodeError) as error:
                event = {"subject": topic, "status": "REJECTED", "reason": str(error), "data_sha256": hashlib.sha256(data).hexdigest()}
            self.audit.append(event)
            return event


def evaluate(assignment):
    """The same existing model and virtual actuator, through the new boundary."""
    anchor = Anchor.from_envelope(assignment["anchor"])
    branch = Branch(assignment["branch"], assignment["experiment"], assignment["epoch"], assignment["role"],
                    assignment["action"], anchor.snapshot_id, 0, 5)
    model = ShadowWorldModel(anchor.hydrate(), Config(horizon_ticks=6))
    virtual, trace = VirtualActuator(branch, 6), []
    for tick, arrivals in enumerate(assignment["inputs"]):
        event = Event(f"fixture-{tick}", branch.experiment_id, tick, tick, branch.epoch, *arrivals)
        virtual.actuate(branch.action, tick)
        trace.append(model.step(event, branch.action, tick))
    return {"version": VERSION, "experiment": branch.experiment_id, "epoch": branch.epoch, "branch": branch.branch_id,
            "role": branch.role, "action": branch.action, "anchor": anchor.snapshot_id, "input_hash": assignment["input_hash"],
            "metrics": domain_metrics(trace), "provenance": "MODEL_ESTIMATE_VIRTUAL_ONLY"}, trace, virtual.entries
