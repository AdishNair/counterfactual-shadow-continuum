"""SUMO single-window intervention contract v2; no physical counterfactual claim."""
from dataclasses import asdict
import json
import math
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import ClassVar

from .contracts import Event, State, StateCaptureEngine, canonical, digest
from .sumo_adapter import APPROACHES, signal, safe_plan, start_simulator, restore_simulator

DOMAIN = "sumo-j1-interventions-v2"
ACTION_CHOICES = ("KEEP", "SWITCH_NOW", "SWITCH_AFTER_5", "SWITCH_AFTER_10", "SWITCH_AFTER_15")
MIN_GREEN, YELLOW, ALL_RED = 5, 3, 1
PHASE_INDEX = {("green", "NS_GREEN"): 0, ("yellow", "NS_GREEN"): 1, ("all_red", "NS_GREEN"): 2,
               ("green", "EW_GREEN"): 3, ("yellow", "EW_GREEN"): 4, ("all_red", "EW_GREEN"): 5}
PUBLIC_CONTEXT = {"adapter_contract", "observed_at", "input_semantics", "forecast_window_s", "pending_at_capture"}


def phase_age(now, next_switch, duration):
    # SUMO 1.28 loadState omits myLastSwitch; static deadlines are restored exactly.
    age = now - (next_switch - duration)
    if duration != 100000 or not math.isfinite(age) or not 0 <= age < duration or age != int(age):
        raise ValueError('invalid persistent static-controller clock')
    return int(age)


class InterventionState(State):
    domain_id: ClassVar[str] = DOMAIN

    def validate(self):
        super().validate()
        context = self.policy_context
        if (not isinstance(context, dict) or set(context) != PUBLIC_CONTEXT or
                context["adapter_contract"] != DOMAIN or context["input_semantics"] != "past-insertions-forecast" or
                context["forecast_window_s"] != 20 or
                type(context["pending_at_capture"]) is not int or context["pending_at_capture"] < 0 or
                context["observed_at"] != self.input_sequence_watermark + 1):
            raise ValueError("invalid public intervention state/timing contract")
        if type(self.phase_elapsed) is not int or not 0 <= self.phase_elapsed <= 100000:
            raise ValueError("invalid green age")
        if len(self.recent_arrivals) != 2 or any(type(x) not in (int,float) or not math.isfinite(x) or x < 0 for x in self.recent_arrivals):
            raise ValueError("invalid past arrival forecast")
        return self


def plan(action, phase, green_age, horizon):
    if (action not in ACTION_CHOICES or phase not in ("NS_GREEN", "EW_GREEN") or
            type(green_age) is not int or green_age < 0 or type(horizon) is not int or not 24 <= horizon <= 60):
        raise ValueError("invalid intervention/anchor/horizon")
    if action == "KEEP":
        return [("green", phase)] * horizon
    hold = 0 if action == "SWITCH_NOW" else int(action.rsplit("_",1)[1])
    if green_age + hold < MIN_GREEN or horizon - hold - YELLOW - ALL_RED < MIN_GREEN:
        raise ValueError("intervention violates minimum green")
    other = "EW_GREEN" if phase == "NS_GREEN" else "NS_GREEN"
    return ([('green',phase)] * hold + [('yellow',phase)] * YELLOW + [('all_red',phase)] * ALL_RED +
            [('green',other)] * (horizon-hold-YELLOW-ALL_RED))


def action_distance(action, production, phase, age, horizon):
    a,p = plan(action,phase,age,horizon),plan(production,phase,age,horizon)
    return sum(x!=y for x,y in zip(a,p))/horizon


def forecast_events(anchor, horizon):
    """Only the anchored past insertion rate; never the offline departure plan."""
    meta=json.loads(anchor.payload);s=anchor.hydrate();s.validate()
    start=s.input_sequence_watermark+1
    return [Event(f'forecast-{i}',meta['experiment_id'],i,i,meta['epoch'],*s.recent_arrivals,
                  source='anchor-past-insertions-v2') for i in range(start,start+horizon)]


class InterventionModel:
    """Fluid baseline, with legal signal plan and past-rate forecast; no TraCI."""
    def __init__(self, state, config):
        self.state=InterventionState(**asdict(state)).validate()
        self.config=config
        self.initial=InterventionState(**asdict(state))
        # Pending direction is unavailable in the public aggregate anchor.
        pending=state.policy_context['pending_at_capture']
        self.state.queue_ns+=pending/2;self.state.queue_ew+=pending/2
        self.state.policy_context['pending_at_capture']=0
        self.previous=('green',state.signal_phase)

    def step(self, event, action, tick):
        if (event.source!='anchor-past-insertions-v2' or event.blocked_ew or
                [event.arrivals_ns,event.arrivals_ew]!=self.initial.recent_arrivals):
            raise ValueError('SUMO worker accepts only anchor-frozen past-rate forecasts')
        colour,phase=plan(action,self.initial.signal_phase,self.initial.phase_elapsed,self.config.horizon_ticks)[tick]
        s=self.state
        q=[s.queue_ns+event.arrivals_ns,s.queue_ew+event.arrivals_ew]
        served=0.
        if colour=='green' or self.config.intervention_transition_credit:
            target=phase if colour=='green' else ('EW_GREEN' if self.initial.signal_phase=='NS_GREEN' else 'NS_GREEN')
            active=0 if target=='NS_GREEN' else 1
            rate=self.config.shadow_service_rate*(1 if colour=='green' else self.config.intervention_transition_credit)
            served=min(q[active],rate)
            q[active]-=served
        s.queue_ns,s.queue_ew=q
        s.signal_phase=phase
        s.phase_elapsed=s.phase_elapsed+1 if self.previous==(colour,phase) else 1
        s.state_version+=1;s.input_sequence_watermark=event.sequence_number
        s.policy_context['observed_at']=event.sequence_number+1
        self.previous=(colour,phase)
        return dict(time=event.sequence_number+1,queue_ns=q[0],queue_ew=q[1],pending_insertions=0,
                    predicted_departures=served,arrived=[],inserted=[],signal=colour+':'+phase,
                    delay_vehicle_seconds=q[0]+q[1],provenance='ESTIMATED')


def start(binary, network, routes, seed, log):
    connection, command = start_simulator(binary, network, routes, seed, log)
    # SUMO uses decimal places, not significant digits: include subnormal binary64.
    command = list(command)
    command[command.index('--save-state.precision')+1] = '340'
    connection.load(command[1:])
    connection.trafficlight.setProgram('J1','csc-v1')
    return connection,command


class Recorder:
    """Subscription reads avoid per-vehicle RPC loops; caches do not define state."""
    def __init__(self, connection):
        import traci.constants as tc
        self.connection = connection
        self.variables = {'position':tc.VAR_POSITION, 'speed':tc.VAR_SPEED, 'lane':tc.VAR_LANE_ID,
                          'lane_position':tc.VAR_LANEPOSITION, 'waiting':tc.VAR_WAITING_TIME,
                          'route_edges':tc.VAR_EDGES, 'route_index':tc.VAR_ROUTE_INDEX,
                          'acceleration':tc.VAR_ACCELERATION}
        self.subscribed = set()
        self.lanes = sorted(connection.lane.getIDList())

    def state(self):
        c = self.connection
        ids = set(c.vehicle.getIDList())
        self.subscribed.intersection_update(ids)
        for vehicle in sorted(ids-self.subscribed):
            c.vehicle.subscribe(vehicle,tuple(self.variables.values()))
        self.subscribed.update(ids)
        vehicles = {}
        for vehicle in sorted(ids):
            data = c.vehicle.getSubscriptionResults(vehicle)
            vehicles[vehicle] = {name:data[var] for name,var in self.variables.items()}
        # Normalize tuples at the serialization boundary, without rounding floats.
        return json.loads(canonical({'time':c.simulation.getTime(), 'vehicles':vehicles,
            'pending_ids':sorted(c.simulation.getPendingVehicles()),
            'signal':c.trafficlight.getRedYellowGreenState('J1'), 'program':c.trafficlight.getProgram('J1'),
            'phase_index':c.trafficlight.getPhase('J1'),
            'controller_elapsed_s':phase_age(c.simulation.getTime(),c.trafficlight.getNextSwitch('J1'),
                                             c.trafficlight.getPhaseDuration('J1')),
            'next_switch_s':c.trafficlight.getNextSwitch('J1')}))

    def step(self, colour, phase):
        c = self.connection
        before_ids = set(c.vehicle.getIDList())
        if c.trafficlight.getPhase('J1') != PHASE_INDEX[colour,phase]:
            signal(c,colour,phase)
        expected_index = PHASE_INDEX[colour,phase]
        c.simulationStep()
        if c.simulation.getCollidingVehiclesIDList() or c.simulation.getStartingTeleportIDList():
            raise RuntimeError('collision or teleport invalidates reference')
        state = self.state()
        if state['program'] != 'csc-v1' or state['phase_index'] != expected_index:
            raise RuntimeError('signal program/transition readback mismatch')
        inserted = sorted(c.simulation.getDepartedIDList())
        arrived = sorted(c.simulation.getArrivedIDList())
        if (before_ids | set(inserted)) - set(arrived) != set(state['vehicles']):
            raise RuntimeError('vehicle identity conservation failed')
        q = {s:c.lane.getLastStepHaltingNumber(s+'_in_0') for s in APPROACHES}
        state.update(colour=colour, phase=phase, inserted=inserted, arrived=arrived,
                     queue_ns=q['N']+q['S'], queue_ew=q['E']+q['W'], pending_insertions=len(state['pending_ids']),
                     lane_occupancy={lane:c.lane.getLastStepOccupancy(lane) for lane in self.lanes},
                     delay_vehicle_seconds=sum(max(0,1-v['speed']/13.89) for v in state['vehicles'].values()
                                               if v['lane'] in {s+'_in_0' for s in APPROACHES}))
        return state


def warmup(connection):
    recorder,rows = Recorder(connection),[]
    for block in range(5):
        current = 'NS_GREEN' if block == 0 or block % 2 else 'EW_GREEN'
        action = 'NS_GREEN' if block % 2 == 0 else 'EW_GREEN'
        for colour,phase in safe_plan(action,current,20):
            rows.append(recorder.step(colour,phase))
    return rows


def capture(connection, history, seed, experiment_id, epoch=0):
    c,last = connection,history[-1]
    now = c.simulation.getTime()
    age = last['controller_elapsed_s']
    if now != int(now) or age != int(age) or c.trafficlight.getPhase('J1') not in (0,3):
        raise ValueError('capture requires integral-time stable green')
    arrivals = [0,0]
    for row in history[-20:]:
        for vehicle in row['inserted']:
            arrivals[0 if vehicle[0] in ('N','S') else 1] += 1
    state = InterventionState(queue_ns=last['queue_ns'],queue_ew=last['queue_ew'],
        signal_phase='NS_GREEN' if c.trafficlight.getPhase('J1')==0 else 'EW_GREEN',phase_elapsed=int(age),
        recent_arrivals=[x/20 for x in arrivals],state_version=int(now),input_sequence_watermark=int(now)-1,rng_seed=seed,
        policy_context=dict(adapter_contract=DOMAIN,observed_at=int(now),input_semantics='past-insertions-forecast',
                            forecast_window_s=20,pending_at_capture=len(c.simulation.getPendingVehicles())))
    return StateCaptureEngine().capture(state,experiment_id,epoch)


def rollout(connection, action, state, horizon):
    recorder = Recorder(connection)
    return [recorder.step(colour,phase) for colour,phase in plan(action,state.signal_phase,state.phase_elapsed,horizon)]


def metrics(trace):
    if not trace: raise ValueError('empty intervention trace')
    queue = [r['queue_ns']+r['queue_ew']+r['pending_insertions'] for r in trace]
    return dict(mean_queue=sum(queue)/len(queue),waiting_vehicle_ticks=sum(queue),final_queue=queue[-1],
                phase_switches=sum(trace[i]['signal']!=trace[i-1]['signal'] for i in range(1,len(trace))),
                throughput=sum(r.get('predicted_departures',len(r['arrived'])) for r in trace),actual_insertions=sum(len(r['inserted']) for r in trace),
                mean_pending=sum(r['pending_insertions'] for r in trace)/len(trace),
                delay_vehicle_seconds=sum(r['delay_vehicle_seconds'] for r in trace),
                utility=-sum(queue)/len(queue),utility_version='negative-queue-plus-pending-v1')


class ProductionWorld:
    def __init__(self, connection, state, horizon, capability):
        self.__connection,self.__state,self.__capability = connection,state,capability
        self.horizon,self.action = horizon,None

    def apply_plan(self, action, capability, correlation_id):
        if capability is not self.__capability: raise PermissionError('production capability required')
        plan(action,self.__state.signal_phase,self.__state.phase_elapsed,self.horizon)
        self.action = action

    def execute(self, capability):
        if capability is not self.__capability or self.action is None: raise PermissionError('authorized action required')
        return rollout(self.__connection,self.action,self.__state,self.horizon)


def snapshot_pending(snapshot):
    root = ET.parse(snapshot).getroot()
    active = {v for lane in root.findall('lane') for entry in lane.findall('vehicles')
              for v in entry.get('value','').split()}
    # This contract has explicit timed departures, no flows/persons/stops/removals.
    now = float(root.attrib['time'])
    return sorted(v.attrib['id'] for v in root.findall('vehicle')
                  if float(v.attrib['depart']) < now and v.attrib['id'] not in active)


def restore(connection, command, snapshot, expected_hash, log):
    import hashlib
    if hashlib.sha256(Path(snapshot).read_bytes()).hexdigest()!=expected_hash:
        raise ValueError('saved-state hash mismatch')
    restore_simulator(connection,command,snapshot,log)
    state = Recorder(connection).state()
    # Native pending-emits cache is populated on the next step, not at loadState.
    state['pending_ids'] = snapshot_pending(snapshot)
    return state
