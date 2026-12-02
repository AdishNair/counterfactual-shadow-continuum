"""Bounded in-cluster reference campaign for CSC cloud replica ranking.

This is deliberately separate from the faculty demo protocol.  It sends
requests from a disposable in-cluster Job to a ClusterIP Service, so a host
port-forward cannot pin all observations to one backend.  It never changes the
authoritative faculty deployment and it labels model utility and measured
service utility as different objectives.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import subprocess
import time
from uuid import uuid4

from csc import faculty_demo as model
from experiments.sumo_o5 import seal, sha, write

ROOT = Path(__file__).resolve().parents[1]
PROTOCOL = ROOT / 'research/operational/cloud-replica-ranking-protocol-20261202-v1.json'
OWNER = 'csc-cloud-ranking'
LABEL = 'app.kubernetes.io/managed-by'
IMAGE_RE = re.compile(r'^[^\s@]+@sha256:[0-9a-f]{64}$')
SERVICE = 'reference'
PORT = 8090


def now():
    return datetime.now(timezone.utc).isoformat()


def command(argv, *, stdin=None, timeout=60, check=True):
    result = subprocess.run(argv, input=stdin, capture_output=True, text=True,
                            cwd=ROOT, timeout=timeout, check=False)
    if check and result.returncode:
        raise RuntimeError(f'{argv[:4]} exited {result.returncode}: {result.stderr[-1200:]}')
    return result


def kube(context):
    return ['kubectl', '--context', context, '--request-timeout=20s']


def json_command(argv, **kwargs):
    return json.loads(command(argv, **kwargs).stdout)


def digest(payload, iterations):
    value = payload.encode('ascii')
    for _ in range(iterations):
        value = hashlib.sha256(value).digest()
    return value.hex()


def workload(seed, warmup, measured, iterations):
    values = []
    for index in range(warmup + measured):
        text = f'cloud-ranking:{seed}:{index}'
        values.append({'request_id': f'cloud-rank-{seed}-{index:04d}',
                       'payload': text + ':' + hashlib.sha256(text.encode()).hexdigest(),
                       'iterations': iterations})
    return values[:warmup], values[warmup:]


def nearest_rank(values, quantile=.95):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(quantile * len(ordered)) - 1)]


def summarize(attempts, replicas, wall_seconds):
    successful = [attempt for attempt in attempts if attempt.get('success')]
    return {'attempted': len(attempts), 'successful': len(successful),
            'errors': len(attempts) - len(successful),
            'success_rate': len(successful) / len(attempts) if attempts else 0.0,
            'p95_ms_all_attempts': nearest_rank([attempt['elapsed_ms'] for attempt in attempts]),
            'mean_ms_all_attempts': sum(attempt['elapsed_ms'] for attempt in attempts) / len(attempts) if attempts else None,
            'backend_instances': sorted({attempt.get('response', {}).get('instance') for attempt in successful
                                         if attempt.get('response', {}).get('instance')}),
            'replica_seconds': replicas * wall_seconds,
            # The declared measured objective favours completed work and lower
            # replica occupation. It is not CSC's queue-model utility.
            'measured_service_utility': -((len(attempts) - len(successful)) + .1 * replicas * wall_seconds)}


def service_objects(namespace, image, replicas):
    labels = {'app': SERVICE, LABEL: OWNER}
    template = {'metadata': {'labels': labels}, 'spec': {
        'automountServiceAccountToken': False,
        'securityContext': {'runAsNonRoot': True, 'runAsUser': 10001, 'runAsGroup': 10001,
                            'seccompProfile': {'type': 'RuntimeDefault'}},
        'containers': [{'name': SERVICE, 'image': image, 'imagePullPolicy': 'IfNotPresent',
                        'command': ['python', '-m', 'csc.cloud_pilot', '--port', str(PORT)],
                        'env': [{'name': 'CSC_PILOT_BRANCH', 'value': 'production'}],
                        'ports': [{'name': 'http', 'containerPort': PORT}],
                        'resources': {'requests': {'cpu': '25m', 'memory': '24Mi'},
                                      'limits': {'cpu': '500m', 'memory': '96Mi'}},
                        'readinessProbe': {'httpGet': {'path': '/healthz', 'port': 'http'},
                                           'periodSeconds': 2, 'timeoutSeconds': 1, 'failureThreshold': 15},
                        'securityContext': {'allowPrivilegeEscalation': False,
                                            'readOnlyRootFilesystem': True,
                                            'capabilities': {'drop': ['ALL']}}}]}}
    return [
        {'apiVersion': 'apps/v1', 'kind': 'Deployment',
         'metadata': {'name': SERVICE, 'namespace': namespace, 'labels': labels},
         'spec': {'replicas': replicas, 'selector': {'matchLabels': {'app': SERVICE}}, 'template': template}},
        {'apiVersion': 'v1', 'kind': 'Service',
         'metadata': {'name': SERVICE, 'namespace': namespace, 'labels': labels},
         'spec': {'type': 'ClusterIP', 'selector': {'app': SERVICE},
                  'ports': [{'name': 'http', 'port': PORT, 'targetPort': 'http'}]}}
    ]


LOAD_GENERATOR = r'''import concurrent.futures,hashlib,json,os,time,urllib.request
target=os.environ['TARGET']; warmup=json.loads(os.environ['WARMUP']); measured=json.loads(os.environ['MEASURED']); concurrency=int(os.environ['CONCURRENCY']); deadline=float(os.environ['DEADLINE'])
def run(item):
 start=time.time(); clock=time.perf_counter(); status=None; response=None; error=None
 try:
  body=json.dumps(item,separators=(',',':')).encode(); req=urllib.request.Request(target,body,{'Content-Type':'application/json'})
  with urllib.request.urlopen(req,timeout=deadline) as reply: status=reply.status; response=json.loads(reply.read(4096))
  value=item['payload'].encode()
  for _ in range(item['iterations']): value=hashlib.sha256(value).digest()
  if status != 200 or response.get('request_id') != item['request_id'] or response.get('digest') != value.hex() or response.get('branch') != 'production' or not response.get('instance'): raise ValueError('response identity/digest mismatch')
 except Exception as exc: error=type(exc).__name__+': '+str(exc)
 return {'request':item,'started_at':start,'finished_at':time.time(),'elapsed_ms':(time.perf_counter()-clock)*1000,'http_status':status,'success':error is None,'response':response,'error':error}
for item in warmup: run(item)
started=time.perf_counter()
with concurrent.futures.ThreadPoolExecutor(max_workers=concurrency) as pool: attempts=list(pool.map(run,measured))
print(json.dumps({'schema':'csc-cloud-ranking-loadgen/1','wall_seconds':time.perf_counter()-started,'attempts':attempts},separators=(',',':')))
'''


def job_object(namespace, name, image, warmup, measured, concurrency, deadline):
    labels = {'app': 'load-generator', LABEL: OWNER}
    encoded = __import__('base64').b64encode(LOAD_GENERATOR.encode()).decode()
    return {'apiVersion': 'batch/v1', 'kind': 'Job',
            'metadata': {'name': name, 'namespace': namespace, 'labels': labels},
            'spec': {'backoffLimit': 0, 'activeDeadlineSeconds': 180,
                     'template': {'metadata': {'labels': labels}, 'spec': {
                         'restartPolicy': 'Never', 'automountServiceAccountToken': False,
                         'securityContext': {'runAsNonRoot': True, 'runAsUser': 10001, 'runAsGroup': 10001,
                                             'seccompProfile': {'type': 'RuntimeDefault'}},
                         'containers': [{'name': 'load-generator', 'image': image, 'imagePullPolicy': 'IfNotPresent',
                                         'command': ['python', '-c', f"import base64;exec(base64.b64decode('{encoded}'))"],
                                         'env': [{'name': 'TARGET', 'value': f'http://{SERVICE}:{PORT}/v1/work'},
                                                 {'name': 'WARMUP', 'value': json.dumps(warmup, separators=(',', ':'))},
                                                 {'name': 'MEASURED', 'value': json.dumps(measured, separators=(',', ':'))},
                                                 {'name': 'CONCURRENCY', 'value': str(concurrency)},
                                                 {'name': 'DEADLINE', 'value': str(deadline)}],
                                         'resources': {'requests': {'cpu': '25m', 'memory': '24Mi'},
                                                       'limits': {'cpu': '500m', 'memory': '96Mi'}},
                                         'securityContext': {'allowPrivilegeEscalation': False,
                                                             'readOnlyRootFilesystem': True,
                                                             'capabilities': {'drop': ['ALL']}}}]}}}}


def ready_replicas(k, namespace):
    deployment = json_command(k + ['-n', namespace, 'get', 'deployment', SERVICE, '-o', 'json'])
    pods = json_command(k + ['-n', namespace, 'get', 'pods', '-l', 'app=reference', '-o', 'json'])['items']
    ready = sum(any(x.get('type') == 'Ready' and x.get('status') == 'True'
                    for x in pod.get('status', {}).get('conditions', [])) for pod in pods)
    return deployment, pods, ready


def model_ranking(run_id):
    prepared = model.prepare(run_id)
    branches = {request['branch']['branch_id']: model.worker(request)
                for request in prepared['worker_requests'] if request['branch']['role'] != 'PRODUCTION'}
    compared = model.compare({'prepared': prepared, 'branches': branches})
    values = {item['action']: item['utility'] for item in compared['predictions']}
    values[prepared['production']['branch']['action']] = compared['production']['utility']
    return {'prepared': prepared, 'comparison': compared, 'utility_by_action': values,
            'best_action': max(values, key=values.get)}


def load_protocol(path=PROTOCOL):
    value = json.loads(Path(path).read_text(encoding='utf-8'))
    required = {'schema', 'context', 'image', 'seed', 'replicas', 'warmup_requests',
                'measured_requests', 'iterations', 'concurrency', 'deadline_seconds',
                'source_sha256', 'objective'}
    if set(value) != required or value['schema'] != 'csc-cloud-replica-ranking/1':
        raise ValueError('malformed ranking protocol')
    if not IMAGE_RE.fullmatch(value['image']) or value['replicas'] != [1, 2, 3]:
        raise ValueError('invalid frozen image or action set')
    if sha(ROOT / 'experiments/cloud_replica_ranking.py') != value['source_sha256']:
        raise ValueError('ranking runner source hash differs from frozen protocol')
    return value


def run(context, image):
    protocol = load_protocol()
    if context != protocol['context'] or image != protocol['image']:
        raise ValueError('context or image differs from frozen ranking protocol')
    listed = command(['kubectl', 'config', 'get-contexts', context, '-o', 'name']).stdout.strip()
    if listed != context:
        raise RuntimeError('declared Kubernetes context is unavailable')
    k = kube(context)
    run_id = f'cloud-ranking-{uuid4().hex[:10]}'
    namespace = f'csc-cloud-ranking-{uuid4().hex[:8]}'
    out = ROOT / 'results' / f'csc-cloud-replica-ranking-{uuid4().hex[:10]}'
    out.mkdir(parents=True, exist_ok=False)
    status, failure = 'failed', None
    result = {'status': 'running', 'run_id': run_id, 'namespace': namespace, 'protocol': protocol,
              'started_at': now(), 'trials': [], 'cleanup': 'pending'}
    try:
        namespace_object = {'apiVersion': 'v1', 'kind': 'Namespace',
                            'metadata': {'name': namespace, 'labels': {LABEL: OWNER,
                                                                         'pod-security.kubernetes.io/enforce': 'restricted'}}}
        command(k + ['create', '-f', '-'], stdin=json.dumps(namespace_object))
        warmup, measured = workload(protocol['seed'], protocol['warmup_requests'],
                                    protocol['measured_requests'], protocol['iterations'])
        result['workload'] = {'warmup': warmup, 'measured': measured}
        ranking = model_ranking(run_id)
        result['model_ranking'] = ranking
        deployment, service = service_objects(namespace, image, 1)
        command(k + ['create', '-f', '-'], stdin=json.dumps({'apiVersion': 'v1', 'kind': 'List',
                                                             'items': [deployment, service]}))
        for replicas in protocol['replicas']:
            if replicas != 1:
                command(k + ['-n', namespace, 'scale', f'deployment/{SERVICE}', f'--replicas={replicas}'])
            command(k + ['-n', namespace, 'rollout', 'status', f'deployment/{SERVICE}', '--timeout=90s'], timeout=100)
            deployment_record, pods, ready = ready_replicas(k, namespace)
            if ready != replicas:
                raise RuntimeError('reference readiness invariant failed')
            job_name = f'load-{replicas}'
            job = job_object(namespace, job_name, image, warmup, measured,
                             protocol['concurrency'], protocol['deadline_seconds'])
            command(k + ['create', '-f', '-'], stdin=json.dumps(job))
            command(k + ['-n', namespace, 'wait', '--for=condition=complete', f'job/{job_name}', '--timeout=190s'], timeout=200)
            log = command(k + ['-n', namespace, 'logs', f'job/{job_name}', '--container', 'load-generator']).stdout
            raw = json.loads(log)
            summary = summarize(raw['attempts'], replicas, raw['wall_seconds'])
            result['trials'].append({'replicas': replicas, 'deployment': deployment_record, 'pods': pods,
                                     'ready_replicas': ready, 'job': job, 'raw': raw, 'summary': summary})
        utilities = {f'replicas-{trial["replicas"]}': trial['summary']['measured_service_utility']
                     for trial in result['trials']}
        observed_best = max(utilities, key=utilities.get)
        result['measured_ranking'] = {'utility_by_action': utilities, 'best_action': observed_best,
                                      'model_best_action': ranking['best_action'],
                                      'top_action_agreement': observed_best == ranking['best_action'],
                                      'backend_distribution_sufficient': {
                                          str(trial['replicas']): len(trial['summary']['backend_instances']) >= min(2, trial['replicas'])
                                          for trial in result['trials']}}
        result.update(status='complete', finished_at=now())
        status = 'passed'
    except Exception as exc:
        failure = {'class': type(exc).__name__, 'reason': str(exc)}
        result.update(status='failed', finished_at=now(), failure=failure)
        raise
    finally:
        try:
            events = command(k + ['-n', namespace, 'get', 'events', '-o', 'json'], check=False).stdout
            result['events'] = json.loads(events) if events.strip() else {'items': []}
            command(k + ['delete', 'namespace', namespace, '--wait=true', '--timeout=90s'], timeout=100)
            result['cleanup'] = 'passed'
        except Exception as exc:
            result['cleanup'] = f'failed: {type(exc).__name__}: {exc}'
            status = 'failed'
        write(out / 'result.json', result)
        write(out / 'environment.json', {'captured_at': now(), 'context': context, 'image': image,
                                         'runner_sha256': sha(ROOT / 'experiments/cloud_replica_ranking.py'),
                                         'protocol_sha256': sha(PROTOCOL)})
        seal(out, status, failure)
    print(out)
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('preview', 'run'))
    parser.add_argument('--context')
    parser.add_argument('--image')
    args = parser.parse_args()
    protocol = load_protocol()
    if args.command == 'preview':
        print(json.dumps({'protocol': protocol,
                          'workload': workload(protocol['seed'], protocol['warmup_requests'],
                                               protocol['measured_requests'], protocol['iterations'])}, indent=2))
    else:
        if args.context != protocol['context'] or args.image != protocol['image']:
            parser.error('run requires the frozen --context and --image')
        run(args.context, args.image)


if __name__ == '__main__':
    main()
