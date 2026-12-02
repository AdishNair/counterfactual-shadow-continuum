"""Decision-time lane fluid model for the H40 straight-intersection experiment."""
import math
import xml.etree.ElementTree as ET

from csc.sumo_interventions import ACTION_CHOICES, plan

LANES = ('N', 'S', 'E', 'W')
LENGTH = 192.8
TRAVEL = math.ceil(LENGTH / 13.89)


def lane_snapshot(path):
    """Project a saved anchor to active-lane kinematics and already-due counts."""
    root = ET.parse(path).getroot()
    vehicles = {v.attrib['id']: v.attrib for v in root.findall('vehicle')}
    active = set()
    lanes = {side: [] for side in LANES}
    for lane in root.findall('lane'):
        ids = [vid for group in lane.findall('vehicles') for vid in group.get('value', '').split()]
        active.update(ids)
        side = lane.attrib['id'].removesuffix('_in_0')
        if side in lanes:
            lanes[side].extend(tuple(float(vehicles[v][key].split()[0]) for key in ('pos', 'speed')) for v in ids)
    now = float(root.attrib['time'])
    pending = dict.fromkeys(LANES, 0)
    for vid, v in vehicles.items():
        if vid not in active and float(v['depart']) < now:
            pending[vid[0]] += 1
    return lanes, pending


def live_snapshot(state):
    lanes, pending = {side: [] for side in LANES}, dict.fromkeys(LANES, 0)
    for v in state['vehicles'].values():
        side = v['lane'].removesuffix('_in_0')
        if side in lanes:
            lanes[side].append((v['lane_position'], v['speed']))
    for vid in state['pending_ids']:
        pending[vid[0]] += 1
    return lanes, pending


def lane_trace(state, snapshot, action, *, startup=2, rate=.48, travel=True):
    """Estimate stopped stock and stop-line service in each opposing lane."""
    lanes, pending = snapshot
    queue = [float(pending[side] + sum(speed < .1 for _, speed in lanes[side])) for side in LANES]
    pipeline = [[] for _ in LANES]
    for i, side in enumerate(LANES):
        for position, speed in lanes[side]:
            if speed >= .1 and travel:
                distance = max(0., LENGTH - position - queue[i] * 7.5)
                pipeline[i].append(max(0, math.ceil(distance / 13.89) - 1))
    schedule = plan(action, state['signal_phase'], state['phase_elapsed'], 40)
    green_age = state['phase_elapsed']
    trace = []
    for tick, (colour, phase) in enumerate(schedule):
        green_age = green_age + 1 if colour == 'green' else 0
        served = 0.
        for i, side in enumerate(LANES):
            inflow = state['recent_arrivals'][i // 2] / 2
            queue[i] += (inflow if not travel or tick >= TRAVEL else 0.) + pipeline[i].count(tick)
            if colour == 'green' and side in phase[:2]:
                out = min(queue[i], rate if green_age > startup else 0.)
                queue[i] -= out
                served += out
        trace.append((sum(queue[:2]), sum(queue[2:]), served))
    return trace


def predict(state, snapshot, **options):
    return {a: -sum(ns + ew for ns, ew, _ in lane_trace(state, snapshot, a, **options)) / 40
            for a in ACTION_CHOICES}
