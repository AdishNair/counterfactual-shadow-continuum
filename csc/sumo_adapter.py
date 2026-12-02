"""SUMO intersection contract v1; only the capability-bound world owns TraCI.

Predictors receive J1 aggregate anchors, never a connection or future route file.
This is an independent simulator reference, not a physical traffic twin.
"""
from dataclasses import asdict
import hashlib
import json
import math
from pathlib import Path
import random
import subprocess
import uuid
import xml.etree.ElementTree as ET

from .contracts import ACTIONS, Branch, Config, Event, State, StateCaptureEngine, canonical
from .safety import VirtualActuator
from .world import ShadowWorldModel, domain_metrics, phase_for

CONTRACT = "sumo-j1-straight-v1"
APPROACHES = ("N", "S", "E", "W")
SCENARIOS = ("low", "moderate", "high", "asymmetric", "change", "restriction")


def seed_for(split, index):
    if split not in ("development", "evaluation") or not 0 <= index < 100:
        raise ValueError("invalid independent seed identity")
    return int.from_bytes(hashlib.sha256(f"CSC-O5-20261111/{split}/{index}".encode()).digest()[:4], "big") % 2147483647


def build_network(directory, netconvert):
    directory = Path(directory)
    nodes = ET.Element("nodes")
    ET.SubElement(nodes, "node", id="J1", x="0", y="0", type="traffic_light")
    edges, connections = ET.Element("edges"), ET.Element("connections")
    opposite = {"N": "S", "S": "N", "E": "W", "W": "E"}
    for side, x, y in (("N", 0, 200), ("S", 0, -200), ("E", 200, 0), ("W", -200, 0)):
        ET.SubElement(nodes, "node", id=side, x=str(x), y=str(y))
        for suffix, source, target in (("in", side, "J1"), ("out", "J1", side)):
            ET.SubElement(edges, "edge", {"id": f"{side}_{suffix}", "from": source, "to": target, "numLanes": "1", "speed": "13.89"})
        ET.SubElement(connections, "connection", {"from": f"{side}_in", "to": f"{opposite[side]}_out", "fromLane": "0", "toLane": "0"})
    for name, element in (("nodes", nodes), ("edges", edges), ("connections", connections)):
        ET.ElementTree(element).write(directory / f"{name}.xml", encoding="utf-8")
    args = [str(netconvert), "--node-files", str(directory / "nodes.xml"), "--edge-files", str(directory / "edges.xml"),
            "--connection-files", str(directory / "connections.xml"), "--output-file", str(directory / "network.net.xml"),
            "--no-turnarounds", "true", "--tls.yellow.time", "3", "--tls.allred.time", "1"]
    result = subprocess.run(args, capture_output=True, text=True, timeout=30)
    (directory / "netconvert.json").write_text(json.dumps({"command": args, "returncode": result.returncode, "stdout": result.stdout, "stderr": result.stderr}, indent=2))
    if result.returncode:
        raise RuntimeError("netconvert failed; inspect netconvert.json")
    # A persistent program survives saved-state loading; TraCI's ephemeral
    # 'online' program is ignored when restored into a separate SUMO process.
    path = directory / "network.net.xml"
    tree = ET.parse(path)
    network = tree.getroot()
    links = {int(c.attrib["linkIndex"]): c.attrib["from"][0] for c in network.findall("connection") if c.attrib.get("tl") == "J1"}
    logic = ET.Element("tlLogic", id="J1", type="static", programID="csc-v1", offset="0")
    for colour, active in (("G", "NS"), ("y", "NS"), ("r", ""), ("G", "EW"), ("y", "EW"), ("r", "")):
        ET.SubElement(logic, "phase", duration="100000", state="".join(colour if links[i] in active else "r" for i in range(len(links))))
    # SUMO binds programs when reading connections, so logic must precede them.
    first_connection = next(i for i, element in enumerate(network) if element.tag == "connection")
    network.insert(first_connection, logic)
    tree.write(path, encoding="utf-8", xml_declaration=True)


def demand_file(path, seed, scenario, end=145):
    if scenario not in SCENARIOS:
        raise ValueError("unknown demand scenario")
    rng = random.Random(seed)
    root = ET.Element("routes")
    ET.SubElement(root, "vType", id="car", accel="2.6", decel="4.5", sigma="0", length="5", minGap="2.5", tau="1")
    opposite = {"N": "S", "S": "N", "E": "W", "W": "E"}
    for side in APPROACHES:
        ET.SubElement(root, "route", id=side, edges=f"{side}_in {opposite[side]}_out")
    for tick in range(end):
        for side in APPROACHES:
            probability = {"low": .06, "moderate": .18, "high": .36, "restriction": .18}.get(scenario, .18)
            if scenario == "asymmetric":
                probability = .30 if side in ("N", "S") else .06
            elif scenario == "change":
                probability = .06 if tick < 100 else .36
            if rng.random() < probability:
                ET.SubElement(root, "vehicle", id=f"{side}-{tick}", type="car", route=side, depart=str(tick), departSpeed="max")
    ET.ElementTree(root).write(path, encoding="utf-8")


def start_simulator(binary, network, routes, seed, log):
    import traci
    args = [str(binary), "--net-file", str(network), "--route-files", str(routes), "--seed", str(seed),
            "--step-length", "1", "--route-steps", "0", "--save-state.rng", "true", "--save-state.precision", "15",
            "--threads", "1", "--thread-rngs", "1", "--time-to-teleport", "-1", "--no-step-log", "true",
            "--duration-log.disable", "true", "--log", str(log)]
    label = uuid.uuid4().hex
    traci.start(args, label=label, stdout=subprocess.DEVNULL)
    connection = traci.getConnection(label)
    connection.trafficlight.setProgram("J1", "csc-v1")
    return connection, args


def safe_plan(action, current, horizon):
    """Five-second minimum green, three yellow seconds and one all-red second.

    Windows start from a stable green after the fixed warmup, not mid-intergreen.
    J1's instantaneous switch is deliberately not claimed equivalent to SUMO v1.
    """
    if action not in ACTIONS or current not in ACTIONS[:2] or type(horizon) is not int or not 12 <= horizon <= 60:
        raise ValueError("invalid action, green anchor or horizon")
    result, age = [], 5
    while len(result) < horizon:
        wanted = phase_for(action, len(result), horizon)
        if wanted != current and age >= 5:
            result.extend([("yellow", current)] * 3 + [("all_red", current)])
            current, age = wanted, 0
        else:
            result.append(("green", current))
            age += 1
        if len(result) >= horizon:
            return result[:horizon]
    return result[:horizon]


def restore_simulator(connection, command, snapshot, log):
    """Full reload avoids retained state across successive alternative rollouts."""
    args = list(command[1:])
    args[args.index("--log") + 1] = str(log)
    args.extend(["--load-state", str(snapshot)])
    with Path(log).with_suffix(".command.json").open("x", encoding="utf-8") as handle:
        json.dump({"traci_command": "load", "arguments": args}, handle, indent=2)
    connection.load(args)


def signal(connection, colour, phase):
    links = connection.trafficlight.getControlledLinks("J1")
    if len(links) != 4 or any(len(group) != 1 for group in links):
        raise RuntimeError("SUMO action contract requires exactly four controlled straight movements")
    active = ("N", "S") if phase == "NS_GREEN" else ("E", "W")
    states = "".join(("G" if colour == "green" else "y") if colour != "all_red" and group[0][0][0] in active else "r" for group in links)
    phase_index = {("green", "NS_GREEN"): 0, ("yellow", "NS_GREEN"): 1, ("all_red", "NS_GREEN"): 2,
                   ("green", "EW_GREEN"): 3, ("yellow", "EW_GREEN"): 4, ("all_red", "EW_GREEN"): 5}
    connection.trafficlight.setPhase("J1", phase_index[colour, phase])
    connection.trafficlight.setPhaseDuration("J1", 100000)
    if connection.trafficlight.getRedYellowGreenState("J1") != states:
        raise RuntimeError("SUMO signal readback differs from authorized plan")
    return states


def observe(connection, sequence, previous=()):
    if connection.simulation.getCollidingVehiclesIDList() or connection.simulation.getStartingTeleportIDList():
        raise RuntimeError("SUMO collision/teleport invalidates the controlled scenario; inspect raw simulator log")
    queues, vehicles = {}, set()
    delay, waiting = 0.0, 0.0
    for side in APPROACHES:
        lane = side + "_in_0"
        queues[side] = connection.lane.getLastStepHaltingNumber(lane)
        for vehicle in connection.lane.getLastStepVehicleIDs(lane):
            vehicles.add(vehicle)
            speed, limit = connection.vehicle.getSpeed(vehicle), connection.vehicle.getAllowedSpeed(vehicle)
            delay += max(0.0, 1 - speed / limit) if limit else 0
            waiting += connection.vehicle.getWaitingTime(vehicle)
    return {"sequence_number": sequence, "simulation_time": connection.simulation.getTime(),
            "queue_ns": queues["N"] + queues["S"], "queue_ew": queues["E"] + queues["W"],
            "approach_queues": queues, "departed": len(set(previous) - vehicles), "switched": 0,
            "trip_completions": connection.simulation.getArrivedNumber(), "inserted": list(connection.simulation.getDepartedIDList()), "delay_vehicle_seconds": delay,
            "current_vehicle_waiting_seconds": waiting, "vehicles": sorted(vehicles)}


def advance(connection, action, current, horizon, start=100):
    plan = safe_plan(action, current, horizon)
    previous = observe(connection, start - 1)["vehicles"]
    trace = []
    for tick, (colour, phase) in enumerate(plan):
        states = signal(connection, colour, phase)
        connection.simulationStep()
        row = observe(connection, start + tick, previous)
        row.update(signal=states, phase=phase, colour=colour)
        row["switched"] = int(tick > 0 and plan[tick] != plan[tick - 1])
        previous = row["vehicles"]
        trace.append(row)
    return trace


def warmup(connection):
    rows = []
    for block in range(5):
        action = ACTIONS[block % 2]
        # Block zero begins with the declared NS green. Each later block is safe.
        rows.extend(advance(connection, action, ACTIONS[(block - 1) % 2] if block else "NS_GREEN", 20, block * 20))
    return rows


def capture(connection, history, seed, experiment_id):
    last = history[-1]
    # Only already inserted vehicles from the past 20 seconds enter the forecast.
    arrivals = [0, 0]
    for row in history[-20:]:
        for vehicle in row.get("inserted", []):
            arrivals[0 if vehicle[0] in ("N", "S") else 1] += 1
    state = State(queue_ns=last["queue_ns"], queue_ew=last["queue_ew"], signal_phase="NS_GREEN", phase_elapsed=16,
                  recent_arrivals=[n / 20 for n in arrivals], input_sequence_watermark=99, state_version=100, rng_seed=seed,
                  policy_context={"adapter_contract": CONTRACT, "forecast": "past-20-second inserted-rate", "observed_at": 100,
                                  "observed_lane_speed_limits": {s: connection.lane.getMaxSpeed(s + "_in_0") for s in APPROACHES}})
    return StateCaptureEngine().capture(state, experiment_id, 0)


class SumoProductionWorld:
    """A gateway target; no live connection is serialized into a shadow task."""
    def __init__(self, connection, capability):
        self.__connection, self.__capability = connection, capability
        self.action = None

    def apply_plan(self, action, capability, correlation_id):
        if capability is not self.__capability:
            raise PermissionError("SUMO production requires gateway capability")
        if action not in ACTIONS:
            raise ValueError("invalid SUMO action")
        self.action = action

    def execute(self, capability, horizon):
        if capability is not self.__capability or self.action is None:
            raise PermissionError("SUMO stepping requires authorized plan and capability")
        return advance(self.__connection, self.action, "NS_GREEN", horizon)


def predict(envelope, action, role, service_rate, horizon):
    from .contracts import Anchor
    if (action not in ACTIONS or type(horizon) is not int or not 12 <= horizon <= 60
            or type(service_rate) not in (int, float) or not math.isfinite(service_rate) or not 0 < service_rate <= 10):
        raise ValueError("invalid bounded predictor action, rate or horizon")
    anchor = Anchor.from_envelope(envelope)
    state = anchor.hydrate()
    branch = Branch(f"{role}-{action}", "sumo-prediction", 0, role, action, anchor.snapshot_id, 100, 99 + horizon)
    virtual = VirtualActuator(branch, horizon)
    model = ShadowWorldModel(state, Config(horizon_ticks=horizon, shadow_service_rate=service_rate))
    forecast = tuple(state.recent_arrivals)
    trace = []
    for tick in range(horizon):
        event = Event(f"forecast-{tick}", "sumo-prediction", 100 + tick, 100 + tick, 0, *forecast,
                      False, "forecast-from-past-only")
        virtual.actuate(action, event.sequence_number)
        trace.append(model.step(event, action, tick))
    return {"action": action, "role": role, "snapshot_id": anchor.snapshot_id, "source": "J1-fluid-forecast-v1",
            "service_rate": service_rate, "forecast_per_second": forecast, "trace": trace,
            "metrics": domain_metrics(trace), "virtual_actuation": virtual.entries,
            "provenance": "model estimate; not an observed or physical counterfactual"}


def measured_metrics(trace):
    return {**domain_metrics(trace), "delay_vehicle_seconds": sum(r["delay_vehicle_seconds"] for r in trace),
            "trip_completions": sum(r["trip_completions"] for r in trace),
            "mean_current_vehicle_waiting_seconds": sum(r["current_vehicle_waiting_seconds"] for r in trace) / len(trace)}
