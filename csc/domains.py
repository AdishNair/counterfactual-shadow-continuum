"""Allowlisted versioned semantics; serialized inputs never select arbitrary code."""
import math

TRAFFIC = "traffic-j1-v1"
CLOUD = "cloud-replicas-v1"
SUMO = "sumo-j1-interventions-v2"


def actions(domain):
    if domain == TRAFFIC:
        from .contracts import ACTIONS
        return ACTIONS
    if domain == CLOUD:
        return ("replicas-1", "replicas-2", "replicas-3")
    if domain == SUMO:
        from .sumo_interventions import ACTION_CHOICES
        return ACTION_CHOICES
    raise ValueError("unsupported domain contract")


def site(domain):
    actions(domain)
    return "J1" if domain == TRAFFIC else "SUMO-J1-v2" if domain == SUMO else "cloud-queue-lab"


def decode_state(domain, value):
    if domain == TRAFFIC:
        from .contracts import State
        return State(**value).validate()
    if domain == SUMO:
        from .sumo_interventions import InterventionState
        return InterventionState(**value).validate()
    actions(domain)
    from .cloud_domain import CloudState
    return CloudState(**value).validate()


def decode_event(domain, value):
    if domain in (TRAFFIC,SUMO):
        from .contracts import Event
        return Event(**value).validate()
    actions(domain)
    from .cloud_domain import CloudEvent
    return CloudEvent(**value).validate()


def metrics(domain, trace):
    if domain == SUMO:
        from .sumo_interventions import metrics as measure
        return measure(trace)
    if domain == TRAFFIC:
        from .world import domain_metrics
        return domain_metrics(trace)
    actions(domain)
    from .cloud_domain import cloud_metrics
    return cloud_metrics(trace)


def validate_observation(domain, values, trace):
    """Domain bounds supplement shared identity, byte, window and timing checks."""
    keys = (("mean_queue", "waiting_vehicle_ticks", "phase_switches", "throughput")
            if domain in (TRAFFIC,SUMO) else
            ("mean_latency_s", "p95_latency_s", "p99_latency_s", "throughput_rps",
             "rejected_requests", "final_queue", "replica_seconds", "sla_violations", "completed_requests"))
    columns = ("queue_ns", "queue_ew") if domain in (TRAFFIC,SUMO) else ("queue_length", "replicas", "utilization")
    actions(domain)
    for row, names in [(values, keys)] + [(row, columns) for row in trace]:
        if not isinstance(row, dict) or any(type(row.get(k)) not in (int, float) or
                not math.isfinite(row[k]) or not 0 <= row[k] <= 1e100 for k in names):
            raise ValueError("invalid domain observation")
    if domain == CLOUD and any(not 1 <= row["replicas"] <= 3 or row["utilization"] > 1 for row in trace):
        raise ValueError("invalid cloud resources")


def distance(domain, production, mirror):
    if domain in (TRAFFIC,SUMO):
        return math.hypot(production["queue_ns"] - mirror["queue_ns"],
                          production["queue_ew"] - mirror["queue_ew"])
    actions(domain)
    return abs(production["queue_length"] - mirror["queue_length"])


def production(config, capability):
    if config.domain_id == SUMO:
        raise ValueError('SUMO production requires the trusted intervention controller')
    if config.domain_id == TRAFFIC:
        from .contracts import State
        from .world import ProductionWorld
        return ProductionWorld(State(rng_seed=config.random_seed), capability, config)
    actions(config.domain_id)
    from .cloud_domain import CloudState, CloudProductionWorld
    return CloudProductionWorld(CloudState(rng_seed=config.random_seed), capability, config)


def workload(config, experiment_id):
    if config.domain_id == SUMO:
        raise ValueError('SUMO demand belongs to the trusted intervention controller')
    if config.domain_id == TRAFFIC:
        from .world import workload as generate
    else:
        actions(config.domain_id)
        from .cloud_domain import workload as generate
    return generate(config, experiment_id)
