"""Advisory-only episode-calibrated differential-error gate; no actuator API."""
from dataclasses import asdict, dataclass
from decimal import Decimal, ROUND_CEILING
import hashlib
import math
from pathlib import Path

from .contracts import digest

VERSION = 'episode-max-optimism-v1'


def worker_contract(config):
    """Conservative first-party source/config binding, frozen before calibration."""
    root=Path(__file__).resolve().parent
    source={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.glob('*.py'))}
    return dict(model_id=digest(dict(source=source,config=asdict(config))),
                utility_id=digest(dict(source=source['compare.py'],queue_weight=config.queue_weight,
                    wait_weight=config.wait_weight,switch_weight=config.switch_weight,domain_id=config.domain_id)),
                action_contract_id=f'{config.domain_id}:H{config.horizon_ticks}')


def number(value):
    return type(value) in (int,float) and abs(value) <= 1e100 and math.isfinite(value)


def identity(value):
    return isinstance(value,str) and len(value)==64 and all(c in '0123456789abcdef' for c in value)


@dataclass(frozen=True, slots=True)
class EpisodeResiduals:
    episode_id: str
    completed_at: float
    optimistic_errors: tuple


@dataclass(frozen=True, slots=True)
class Calibration:
    version: str
    model_id: str
    utility_id: str
    action_contract_id: str
    population_id: str
    alpha: float
    fitted_at: float
    episodes: tuple
    scores: tuple
    rank: int
    bound: float | None
    source_hash: str
    scale_id: str = 'unit-scale-v1'

    @property
    def calibration_id(self):
        return digest(asdict(self))


def calibrate(episodes, *, model_id, utility_id, action_contract_id, population_id,
              alpha, fitted_at, source_hash, scale_id='unit-scale-v1'):
    """Offline labeled simulator episodes only; no update from production residuals."""
    if (not number(alpha) or not 0 < alpha < 1 or not number(fitted_at) or
            not identity(source_hash) or not all(isinstance(v,str) and v for v in
            (model_id,utility_id,action_contract_id,population_id,scale_id))):
        raise ValueError('invalid calibration configuration')
    episodes=tuple(episodes)
    if not episodes or len({e.episode_id for e in episodes})!=len(episodes):
        raise ValueError('calibration requires unique independent episode identities')
    for e in episodes:
        if (not e.episode_id or not number(e.completed_at) or e.completed_at>=fitted_at or
                not e.optimistic_errors or not all(number(v) for v in e.optimistic_errors)):
            raise ValueError('invalid or unavailable labeled episode')
    scores=tuple(max(e.optimistic_errors) for e in episodes)
    rank=int((Decimal(len(scores)+1)*(1-Decimal(str(alpha)))).to_integral_value(rounding=ROUND_CEILING))
    bound=None if rank>len(scores) else max(0.,sorted(scores)[rank-1])
    return Calibration(VERSION,model_id,utility_id,action_contract_id,population_id,float(alpha),
                       fitted_at,tuple(e.episode_id for e in episodes),scores,rank,bound,source_hash,scale_id)


@dataclass(frozen=True, slots=True)
class Prediction:
    branch_id: str
    action: str
    role: str
    utility: float
    anchor_hash: str
    model_id: str
    utility_id: str
    available_at: float
    status: str
    provenance: str
    integrity_verified: bool
    result_hash: str
    error_scale: float = 1.


@dataclass(frozen=True, slots=True)
class PastMirror:
    observation_id: str
    window_end: float
    available_at: float
    residual: float


@dataclass(frozen=True, slots=True)
class AdviceEvidence:
    decision_id: str
    anchor_hash: str
    anchored_at: float
    advice_at: float
    expires_at: float
    production_action: str
    requested_actions: tuple
    model_id: str
    utility_id: str
    action_contract_id: str
    population_id: str
    predictions: tuple
    past_mirrors: tuple = ()
    scale_id: str = 'unit-scale-v1'

    @classmethod
    def from_dict(cls, value):
        # Exact constructor fields reject realized outcomes, future inputs and labels.
        value=dict(value)
        value['predictions']=tuple(Prediction(**p) for p in value['predictions'])
        value['past_mirrors']=tuple(PastMirror(**p) for p in value.get('past_mirrors',()))
        value['requested_actions']=tuple(value['requested_actions'])
        return cls(**value)


def advise(evidence, calibration):
    """Trusted admission supplies integrity flags; this function cannot verify an OS sandbox."""
    e,c=evidence,calibration
    reasons=[]
    try:evidence_hash=digest(asdict(e))
    except (TypeError,ValueError,OverflowError):
        evidence_hash=None
        reasons.append('invalid_evidence_serialization')
    if (c.version!=VERSION or not number(c.alpha) or not 0<c.alpha<1 or not c.scores or
            not all(number(v) for v in c.scores) or len(c.episodes)!=len(c.scores) or
            len(set(c.episodes))!=len(c.episodes) or not identity(c.source_hash) or
            c.rank!=int((Decimal(len(c.scores)+1)*(1-Decimal(str(c.alpha)))).to_integral_value(rounding=ROUND_CEILING)) or
            c.bound!=(None if c.rank>len(c.scores) else max(0.,sorted(c.scores)[c.rank-1]))):
        raise ValueError('invalid calibration artifact')
    if not identity(e.anchor_hash) or not e.decision_id:
        reasons.append('invalid_anchor_identity')
    times_valid=all(number(t) for t in (e.anchored_at,e.advice_at,e.expires_at,c.fitted_at))
    if (not times_valid or
            not c.fitted_at < e.anchored_at <= e.advice_at <= e.expires_at):
        reasons.append('expired_or_unavailable_evidence')
    if any(getattr(e,k)!=getattr(c,k) for k in ('model_id','utility_id','action_contract_id','population_id','scale_id')):
        reasons.append('calibration_contract_mismatch')
    actions=e.requested_actions
    if (len(actions)<2 or len(set(actions))!=len(actions) or e.production_action not in actions or
            any(not isinstance(a,str) or not a for a in actions)):
        reasons.append('invalid_requested_set')
    if (len(e.predictions)!=len(actions) or {p.action for p in e.predictions}!=set(actions) or
            len({p.branch_id for p in e.predictions})!=len(e.predictions)):
        reasons.append('incomplete_requested_set')
    for p in e.predictions:
        if (p.anchor_hash!=e.anchor_hash or p.model_id!=e.model_id or p.utility_id!=e.utility_id or
                p.provenance!='ESTIMATED' or p.status!='REPORTED' or p.integrity_verified is not True or
                not identity(p.result_hash) or not p.branch_id or not number(p.utility) or
                not number(p.error_scale) or p.error_scale<=0 or (c.scale_id=='unit-scale-v1' and p.error_scale!=1) or
                not number(p.available_at) or not times_valid or not e.anchored_at<=p.available_at<=e.advice_at or
                p.role!=('MIRROR' if p.action==e.production_action else 'SHADOW')):
            reasons.append('invalid_prediction_evidence')
    for h in e.past_mirrors:
        if (not h.observation_id or not times_valid or not all(number(t) for t in (h.window_end,h.available_at,h.residual)) or
                not h.window_end<=h.available_at<e.anchored_at):
            reasons.append('unavailable_mirror_history')
    if c.bound is None:reasons.append('insufficient_calibration_episodes')
    candidates=[]
    if not reasons:
        production=next(p for p in e.predictions if p.action==e.production_action)
        for p in e.predictions:
            if p.action==e.production_action:continue
            advantage=p.utility-production.utility
            bound=c.bound*p.error_scale
            candidates.append(dict(action=p.action,predicted_advantage=advantage,bound=bound,
                                   lower_advantage=advantage-bound,passes=advantage>bound))
    eligible=[p for p in candidates if p['passes']]
    chosen=max(eligible,key=lambda p:p['lower_advantage']) if eligible else None
    if not chosen and not reasons:reasons.append('advantage_does_not_clear_bound')
    return dict(schema_version=1,decision_id=e.decision_id,anchor_hash=e.anchor_hash,
        decision='ADVISE' if chosen else 'ABSTAIN',proposed_action=chosen['action'] if chosen else None,
        retain_production_action=e.production_action,automatic_actuation=False,
        calibration_id=c.calibration_id,calibration_version=c.version,alpha=c.alpha,
        independent_calibration_episodes=len(c.episodes),evidence_hash=evidence_hash,
        evidence_valid=not any(r not in ('insufficient_calibration_episodes','advantage_does_not_clear_bound') for r in reasons),
        reasons=sorted(set(reasons)),candidates=candidates,
        assumptions='simultaneous episode target under exchangeable labeled simulator episodes; no arbitrary-shift or per-advice harm guarantee',
        mirror_history_used_directly=False,error_scale_id=c.scale_id)


def admitted_evidence(*, manager, anchor, branches, events, results, calibration,
                      anchored_at, available_at, advice_at, expires_at):
    """Project validated worker estimates into a strict online feature allowlist."""
    from .compare import utility
    if calibration.scale_id!='unit-scale-v1' or any(getattr(calibration,k)!=v for k,v in worker_contract(manager.config).items()):
        raise ValueError('calibration does not match executing worker/utility source and configuration')
    planned={b.branch_id:b for b in branches if b.role!='PRODUCTION'}
    predictions=[]
    for result in results:
        if result is None:continue
        branch=planned.get(result.get('branch_id'))
        if branch is None:raise ValueError('unplanned advisory evidence')
        verified=True
        try:
            manager.validate_worker_result(dict(branch=asdict(branch),anchor=anchor.envelope(),
                events=[asdict(e) for e in events]),result)
            value=utility(result['metrics'],manager.config)
        except (KeyError,TypeError,ValueError,OverflowError):
            verified=False;value=0.
        try:result_hash=digest(result)
        except (TypeError,ValueError,OverflowError):
            result_hash='0'*64;verified=False
        predictions.append(Prediction(branch.branch_id,branch.action,branch.role,value,
            result.get('anchor_hash',''),calibration.model_id,calibration.utility_id,available_at,
            result.get('status','MISSING'),result.get('provenance',''),verified,result_hash))
    production=next(b for b in branches if b.role=='PRODUCTION')
    return AdviceEvidence(production.branch_id,anchor.snapshot_id,anchored_at,advice_at,expires_at,
        production.action,tuple(b.action for b in branches if b.role!='MIRROR'),calibration.model_id,
        calibration.utility_id,calibration.action_contract_id,calibration.population_id,tuple(predictions))
