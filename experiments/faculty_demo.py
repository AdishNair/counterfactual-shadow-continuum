"""Host-side, loopback-only faculty demonstration. Cluster credentials stay on the host."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
import http.client
import json
import math
import os
from pathlib import Path
import re
import socket
import subprocess
import tempfile
import time
from uuid import uuid4

from csc import faculty_demo as csc_demo
from experiments.sumo_o5 import seal, sha, write

ROOT = Path(__file__).resolve().parents[1]
COMPOSE = ['docker', 'compose', '-f', 'deployments/faculty-compose.yaml']
KUBE = ['kubectl', '--context', 'docker-desktop', '--request-timeout=15s']
NAMESPACE, NODE = 'csc-faculty', 'desktop-worker'
IMAGE = 'csc-faculty:local-20261119'
REMOTE_IMAGE = re.compile(r'^[^\s@]+@sha256:[0-9a-f]{64}$')
DATA = Path(tempfile.gettempdir()) / 'csc-faculty-console-20261119'
MODULE = ['python', '-m', 'csc.faculty_demo']

OWNER = 'csc-faculty-demo'
MANAGED_BY = 'app.kubernetes.io/managed-by'
CLOUD_NAMESPACE = 'csc-faculty-live'
REFERENCE_NAMESPACE = 'csc-faculty-reference'
AUTHORITATIVE = 'authoritative'
REFERENCE = 'reference'
PILOT_PORT = 8090
PILOT_BRANCH = 'production'
PILOT_COMMAND = ['python', '-m', 'csc.cloud_pilot', '--port', '8090']
SCENARIOS = ('rehearsal', 'normal', 'fault', 'live')
REFERENCE_SCENARIOS = ('rehearsal', 'normal')

SPEC_FILE = ROOT / 'research/operational/faculty-demo-run-spec-20261202-v1.json'
SPEC_SCHEMA = 'csc-faculty-run-spec/1'
PAYLOAD_SCHEME = 'csc-faculty-sha256-seed-index-v1'
SOURCE_HASHES = {
    'csc/cloud_pilot.py': 'a52213a16a815d7848d61d5e10de485268a1f6a6c6e5c83e8865d89cb154697b',
    'csc/faculty_demo.py': 'e0a32280e09076e72023ca0988ecaedcb277b8e654ee40f1a57ab016396f96e4',
    'deployments/Dockerfile.faculty': 'a55c13c07fc29a3d3b201029f588547db5eeb0ff40008c315351f4686ca63edc',
}
HASH32 = re.compile(r'[0-9a-f]{64}')
SPEC_SHAPE = {
    'schema': 'str', 'protocol': 'str', 'protocol_version': 'int', 'packet': 'int', 'created': 'str',
    'sources': {name: 'hash' for name in SOURCE_HASHES},
    'image': 'image',
    'cluster': {'context': 'str', 'node': {'ocpu': 'int', 'memory_gb': 'int', 'architecture': 'str'}},
    'workload': {'seed': 'int', 'replica_configurations': 'int_list', 'production_replicas': 'int',
                 'warmup_requests': 'int', 'measured_requests': 'int', 'iterations': 'int',
                 'concurrency': 'int', 'deadline_seconds': 'int', 'payload_scheme': 'str',
                 'same_sequence_all_replicas': 'bool', 'errors_in_denominator': 'bool'},
    'metrics': {'queue_utility': {'name': 'str', 'version': 'str', 'formula': 'str', 'unit': 'str',
                                  'source': 'str'},
                'measured_http': {'name': 'str', 'unit': 'str', 'denominator': 'str', 'report': 'str'}},
    'budget': {'rehearsal': 'int', 'recorded_normal_run': 'int', 'recorded_fault_run': 'int',
               'live_demonstration': 'int'},
    'safety': {'available_bytes_floor': 'int', 'startup_reserve_bytes': 'int'},
}
SHAPES = {'str': lambda v: isinstance(v, str), 'int': lambda v: type(v) is int,
          'bool': lambda v: type(v) is bool,
          'hash': lambda v: isinstance(v, str) and bool(HASH32.fullmatch(v)),
          'image': lambda v: isinstance(v, str) and bool(REMOTE_IMAGE.fullmatch(v)),
          'int_list': lambda v: isinstance(v, list) and all(type(i) is int for i in v)}
RUN_SPEC = {
    'schema': SPEC_SCHEMA, 'protocol': 'csc-faculty-demo-execution-contract', 'protocol_version': 1,
    'packet': 1,
    'image': 'ghcr.io/adishnair/csc-faculty@sha256:'
             '321de5d66bb44343aef3cb42e63804a675fcf0ea0bd782037fba86395c6d9caf',
    'cluster': {'context': 'csc-oci', 'node': {'ocpu': 1, 'memory_gb': 6, 'architecture': 'arm64'}},
    'workload': {'seed': 20261202, 'replica_configurations': [1, 2, 3], 'production_replicas': 2,
                 'warmup_requests': 5, 'measured_requests': 30, 'iterations': 50000,
                 'concurrency': 4, 'deadline_seconds': 3, 'payload_scheme': PAYLOAD_SCHEME,
                 'same_sequence_all_replicas': True, 'errors_in_denominator': True},
    'metrics': {'queue_utility': {'version': 'cloud-sla-queue-resource-v1', 'unit': 'model cost units',
                                  'formula': '-(sla_violations + rejected_requests + final_queue + '
                                             '0.1 * replica_seconds)'},
                'measured_http': {'unit': 'seconds',
                                  'denominator': 'attempted_requests_including_errors'}},
    'budget': {'rehearsal': 1, 'recorded_normal_run': 1, 'recorded_fault_run': 1, 'live_demonstration': 1},
    'safety': {'available_bytes_floor': 2147483648, 'startup_reserve_bytes': 402653184},
}


def _shape(value, shape, where):
    if isinstance(shape, dict):
        if not isinstance(value, dict) or set(value) != set(shape):
            raise ValueError(f'unknown or missing fields: {where}')
        for key, child in shape.items():
            _shape(value[key], child, f'{where}.{key}')
    elif not SHAPES[shape](value):
        raise ValueError(f'invalid value: {where}')


def _fixed(value, expected, where):
    if value != expected:
        raise ValueError(f'invalid {where}')
    return value


def spec_path():
    if not SPEC_FILE.is_file():
        raise FileNotFoundError(f'run specification not found: {SPEC_FILE}')
    return SPEC_FILE


def validate_spec(spec):
    _shape(spec, SPEC_SHAPE, 'spec')
    for key in RUN_SPEC:
        if key != 'metrics':
            _fixed(spec[key], RUN_SPEC[key], key)
    queue, http = spec['metrics']['queue_utility'], spec['metrics']['measured_http']
    _fixed(queue['version'], RUN_SPEC['metrics']['queue_utility']['version'], 'queue utility version')
    _fixed(queue['unit'], RUN_SPEC['metrics']['queue_utility']['unit'], 'queue utility unit')
    _fixed(queue['formula'], RUN_SPEC['metrics']['queue_utility']['formula'], 'queue utility formula')
    _fixed(http['unit'], RUN_SPEC['metrics']['measured_http']['unit'], 'measured HTTP unit')
    _fixed(http['denominator'], RUN_SPEC['metrics']['measured_http']['denominator'],
           'measured HTTP denominator')
    return spec


def verify_sources(spec):
    for name, expected in spec['sources'].items():
        if SOURCE_HASHES.get(name) != expected:
            raise ValueError(f'source hash does not match frozen value: {name}')
        if sha(ROOT / name) != expected:
            raise ValueError(f'source file hash mismatch: {name}')
    return spec


def request_payload(seed, index):
    digest = hashlib.sha256(f'csc-faculty:{seed}:{index}'.encode('ascii')).hexdigest()
    payload = f'csc-faculty-{seed}-{index:04d}-{digest}'
    if not payload.isascii():
        raise ValueError('non-ASCII request payload')
    return payload


def request_id(seed, index):
    return f'faculty-{seed}-{index:04d}'


def request_sequence(spec, replica_count):
    # The replica count is validated but must never alter the request sequence.
    workload = spec['workload']
    if replica_count not in workload['replica_configurations']:
        raise ValueError(f'unknown replica configuration: {replica_count}')
    records = [dict(request_id=request_id(workload['seed'], index),
                    payload=request_payload(workload['seed'], index),
                    iterations=workload['iterations'])
               for index in range(workload['warmup_requests'] + workload['measured_requests'])]
    identifiers = [record['request_id'] for record in records]
    if len(identifiers) != len(set(identifiers)):
        raise ValueError('duplicate request id')
    if not all(record['payload'].isascii() for record in records):
        raise ValueError('non-ASCII request payload')
    return records


def materialize_workload(spec):
    sequences = [request_sequence(spec, count) for count in spec['workload']['replica_configurations']]
    if any(sequence != sequences[0] for sequence in sequences[1:]):
        raise ValueError('request sequence varies by replica configuration')
    split = spec['workload']['warmup_requests']
    return dict(seed=spec['workload']['seed'], iterations=spec['workload']['iterations'],
                concurrency=spec['workload']['concurrency'],
                deadline_seconds=spec['workload']['deadline_seconds'],
                warmup=sequences[0][:split], measured=sequences[0][split:])


def load_spec(path=None):
    target = Path(path) if path is not None else spec_path()
    spec = json.loads(target.read_text(encoding='utf-8'))
    validate_spec(spec)
    verify_sources(spec)
    materialize_workload(spec)
    return spec


def remote_kube(context):
    return ['kubectl', '--context', context, '--request-timeout=15s']


def validate_remote_image(image):
    if not isinstance(image, str) or not REMOTE_IMAGE.fullmatch(image):
        raise ValueError(f'remote image must be a digest-pinned registry reference: {image}')
    return image


def preflight(context, image):
    validate_remote_image(image)
    available = command(['kubectl', 'config', 'get-contexts', context, '-o', 'name']).stdout.strip()
    if available != context:
        raise RuntimeError(f'kubectl context unavailable: {context}')


def cloud_kube(context):
    return ['kubectl', '--context', context, '--request-timeout=20s']


def owned_namespace(kube, name, *, create=True):
    raw = command(kube + ['get', 'namespace', name, '--ignore-not-found', '-o', 'json']).stdout.strip()
    if raw:
        namespace = json.loads(raw)
        if namespace.get('metadata', {}).get('labels', {}).get(MANAGED_BY) != OWNER:
            raise RuntimeError(f'refusing to modify unowned namespace: {name}')
        return namespace
    if not create:
        return None
    namespace = {'apiVersion': 'v1', 'kind': 'Namespace',
                 'metadata': {'name': name, 'labels': {MANAGED_BY: OWNER,
                                                      'pod-security.kubernetes.io/enforce': 'restricted'}}}
    command(kube + ['create', '-f', '-'], stdin=json.dumps(namespace))
    return namespace


def workload_objects(namespace, name, image, replicas):
    labels = {'app': name, MANAGED_BY: OWNER}
    pod = {
        'metadata': {'labels': labels},
        'spec': {
            'automountServiceAccountToken': False,
            'securityContext': {'runAsNonRoot': True, 'runAsUser': 10001, 'runAsGroup': 10001,
                                'seccompProfile': {'type': 'RuntimeDefault'}},
            'containers': [{
                'name': name, 'image': image, 'imagePullPolicy': 'IfNotPresent',
                'command': PILOT_COMMAND, 'ports': [{'name': 'http', 'containerPort': PILOT_PORT}],
                'env': [{'name': 'CSC_PILOT_BRANCH', 'value': PILOT_BRANCH}],
                'resources': {'requests': {'cpu': '25m', 'memory': '24Mi'},
                              'limits': {'cpu': '500m', 'memory': '96Mi'}},
                'readinessProbe': {'httpGet': {'path': '/healthz', 'port': 'http'},
                                   'periodSeconds': 2, 'timeoutSeconds': 1, 'failureThreshold': 15},
                'securityContext': {'allowPrivilegeEscalation': False, 'readOnlyRootFilesystem': True,
                                    'capabilities': {'drop': ['ALL']}}
            }]
        }
    }
    deployment = {
        'apiVersion': 'apps/v1', 'kind': 'Deployment',
        'metadata': {'name': name, 'namespace': namespace, 'labels': labels},
        'spec': {'replicas': replicas, 'selector': {'matchLabels': {'app': name}},
                 'template': pod}
    }
    service = {
        'apiVersion': 'v1', 'kind': 'Service',
        'metadata': {'name': name, 'namespace': namespace, 'labels': labels},
        'spec': {'type': 'ClusterIP', 'selector': {'app': name},
                 'ports': [{'name': 'http', 'port': PILOT_PORT, 'targetPort': 'http'}]}
    }
    return deployment, service


def _validate_live_deployment(deployment, image, replicas):
    spec = deployment.get('spec', {})
    containers = spec.get('template', {}).get('spec', {}).get('containers', [])
    if (spec.get('replicas') != replicas or len(containers) != 1 or
            containers[0].get('image') != image or containers[0].get('command') != PILOT_COMMAND or
            containers[0].get('env') != [{'name': 'CSC_PILOT_BRANCH', 'value': PILOT_BRANCH}]):
        raise RuntimeError('existing authoritative deployment differs from the frozen setup')


def ensure_authoritative(kube, image, replicas):
    owned_namespace(kube, CLOUD_NAMESPACE)
    raw = command(kube + ['-n', CLOUD_NAMESPACE, 'get', 'deployment', AUTHORITATIVE,
                          '--ignore-not-found', '-o', 'json']).stdout.strip()
    deployment, service = workload_objects(CLOUD_NAMESPACE, AUTHORITATIVE, image, replicas)
    if raw:
        existing = json.loads(raw)
        if existing.get('metadata', {}).get('labels', {}).get(MANAGED_BY) != OWNER:
            raise RuntimeError('refusing to reuse unowned authoritative deployment')
        _validate_live_deployment(existing, image, replicas)
        service_raw = command(kube + ['-n', CLOUD_NAMESPACE, 'get', 'service', AUTHORITATIVE,
                                      '--ignore-not-found', '-o', 'json']).stdout.strip()
        if not service_raw or json.loads(service_raw).get('metadata', {}).get('labels', {}).get(MANAGED_BY) != OWNER:
            raise RuntimeError('authoritative service is absent or unowned')
    else:
        command(kube + ['create', '-f', '-'], stdin=json.dumps({'apiVersion': 'v1', 'kind': 'List',
                                                                'items': [deployment, service]}))
    command(kube + ['-n', CLOUD_NAMESPACE, 'rollout', 'status',
                    f'deployment/{AUTHORITATIVE}', '--timeout=90s'], timeout=100)
    return capture_workload(kube, CLOUD_NAMESPACE, AUTHORITATIVE)


def capture_workload(kube, namespace, name):
    deployment = json_command(kube + ['-n', namespace, 'get', 'deployment', name, '-o', 'json'])
    service = json_command(kube + ['-n', namespace, 'get', 'service', name, '-o', 'json'])
    pods = json_command(kube + ['-n', namespace, 'get', 'pods', '-l', f'app={name}', '-o', 'json'])['items']
    ready = sum(1 for pod in pods if all(condition.get('status') == 'True'
                                         for condition in pod.get('status', {}).get('conditions', [])
                                         if condition.get('type') == 'Ready') and
                any(condition.get('type') == 'Ready' for condition in pod.get('status', {}).get('conditions', [])))
    return {'deployment': deployment, 'service': service, 'pods': pods, 'ready_replicas': ready,
            'image_ids': sorted({status.get('imageID') for pod in pods
                                 for status in pod.get('status', {}).get('containerStatuses', [])
                                 if status.get('imageID')})}


def _free_port():
    with socket.socket() as probe:
        probe.bind(('127.0.0.1', 0))
        return probe.getsockname()[1]


@contextmanager
def port_forward(kube, namespace, service):
    port = _free_port()
    process = subprocess.Popen(kube + ['-n', namespace, 'port-forward', '--address', '127.0.0.1',
                                      f'service/{service}', f'{port}:{PILOT_PORT}'], cwd=ROOT,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    try:
        deadline = time.monotonic() + 15
        while time.monotonic() < deadline:
            if process.poll() is not None:
                _, error = process.communicate(timeout=1)
                raise RuntimeError(f'kubectl port-forward failed: {error[-600:]}')
            try:
                with socket.create_connection(('127.0.0.1', port), timeout=.2):
                    break
            except OSError:
                time.sleep(.1)
        else:
            raise RuntimeError('kubectl port-forward did not become ready')
        yield port
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)


def expected_digest(payload, iterations):
    value = payload.encode('ascii')
    for _ in range(iterations):
        value = hashlib.sha256(value).digest()
    return value.hex()


def http_work(port, request, branch=PILOT_BRANCH, deadline=3):
    started, clock = now(), time.perf_counter()
    status = None
    response = None
    error = None
    try:
        connection = http.client.HTTPConnection('127.0.0.1', port, timeout=deadline)
        connection.request('POST', '/v1/work', body=json.dumps(request, separators=(',', ':')),
                           headers={'Content-Type': 'application/json'})
        reply = connection.getresponse()
        status = reply.status
        response = json.loads(reply.read(4096))
        connection.close()
        if status != 200:
            raise RuntimeError(f'HTTP {status}')
        if (response.get('request_id') != request['request_id'] or
                response.get('digest') != expected_digest(request['payload'], request['iterations']) or
                response.get('branch') != branch or not response.get('instance')):
            raise RuntimeError('work response identity or digest mismatch')
    except Exception as exc:
        error = f'{type(exc).__name__}: {exc}'
    elapsed = (time.perf_counter() - clock) * 1000
    return {'request': request, 'started_at': started, 'finished_at': now(),
            'elapsed_ms': elapsed, 'http_status': status, 'success': error is None,
            'response': response, 'error': error}


def forwarded_http_work(kube, namespace, service, request, *, deadline):
    # A port-forward is transport plumbing, not part of the measured service
    # interval. Keep each tunnel single-use: some remote API proxies stop
    # accepting new streams on a reused kubectl port-forward connection.
    with port_forward(kube, namespace, service) as port:
        return http_work(port, request, deadline=deadline)


def service_probe(kube, namespace, service, request, decision_id, expected_replicas):
    with port_forward(kube, namespace, service) as port:
        attempt = http_work(port, request)
    state = capture_workload(kube, namespace, service)
    attempt.update(decision_id=decision_id, ready_replicas=state['ready_replicas'])
    if not attempt['success'] or state['ready_replicas'] != expected_replicas:
        raise RuntimeError('authoritative service probe or replica invariant failed')
    return attempt


def nearest_rank_p95(values):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[max(0, math.ceil(.95 * len(ordered)) - 1)]


def reference_trials(kube, image, spec, workload):
    owned_namespace(kube, REFERENCE_NAMESPACE)
    results = {'replica_configurations': [], 'cleanup': 'pending'}
    try:
        deployment, service = workload_objects(REFERENCE_NAMESPACE, REFERENCE, image, 1)
        command(kube + ['create', '-f', '-'], stdin=json.dumps({'apiVersion': 'v1', 'kind': 'List',
                                                                'items': [deployment, service]}))
        for replicas in spec['workload']['replica_configurations']:
            if replicas != 1:
                command(kube + ['-n', REFERENCE_NAMESPACE, 'scale', f'deployment/{REFERENCE}',
                                f'--replicas={replicas}'])
            command(kube + ['-n', REFERENCE_NAMESPACE, 'rollout', 'status',
                            f'deployment/{REFERENCE}', '--timeout=90s'], timeout=100)
            state = capture_workload(kube, REFERENCE_NAMESPACE, REFERENCE)
            if state['ready_replicas'] != replicas:
                raise RuntimeError('reference ready replica count mismatch')
            warmup = [forwarded_http_work(kube, REFERENCE_NAMESPACE, REFERENCE, item,
                                          deadline=spec['workload']['deadline_seconds'])
                      for item in workload['warmup']]
            with ThreadPoolExecutor(max_workers=spec['workload']['concurrency']) as pool:
                measured = list(pool.map(lambda item: forwarded_http_work(
                    kube, REFERENCE_NAMESPACE, REFERENCE, item,
                    deadline=spec['workload']['deadline_seconds']), workload['measured']))
            successful = sum(item['success'] for item in measured)
            results['replica_configurations'].append({
                'replicas': replicas, 'ready_replicas': state['ready_replicas'],
                'workload': state, 'warmup_attempts': warmup, 'measured_attempts': measured,
                'summary': {'attempted': len(measured), 'successful': successful,
                            'errors': len(measured) - successful,
                            'success_rate': successful / len(measured),
                            'p95_ms_all_attempts': nearest_rank_p95([item['elapsed_ms'] for item in measured])}
            })
        return results
    finally:
        try:
            events = command(kube + ['-n', REFERENCE_NAMESPACE, 'get', 'events', '-o', 'json'],
                             check=False).stdout
            results['events'] = json.loads(events) if events.strip() else {'items': []}
            command(kube + ['delete', 'namespace', REFERENCE_NAMESPACE, '--wait=true', '--timeout=60s'],
                    timeout=70)
            results['cleanup'] = 'passed'
        except Exception as exc:
            results['cleanup'] = f'failed: {type(exc).__name__}: {exc}'


def cloud_environment(kube, context, image, spec):
    nodes = json_command(kube + ['get', 'nodes', '-o', 'json'])['items']
    return {'captured_at': now(), 'context': context, 'image': image,
            'protocol_sha256': sha(SPEC_FILE), 'source_sha256': spec['sources'],
            'nodes': [{'name': n['metadata']['name'], 'uid': n['metadata']['uid'],
                       'architecture': n['status']['nodeInfo']['architecture'],
                       'kernel': n['status']['nodeInfo']['kernelVersion'],
                       'capacity': n['status'].get('capacity', {}),
                       'allocatable': n['status'].get('allocatable', {})} for n in nodes]}


def now():
    return datetime.now(timezone.utc).isoformat()


def command(argv, *, stdin=None, timeout=30, check=True):
    env = dict(os.environ, CSC_FACULTY_DATA=str(DATA))
    result = subprocess.run(argv, input=stdin, capture_output=True, encoding='utf-8', errors='replace',
                            cwd=ROOT, env=env, timeout=timeout)
    if check and result.returncode:
        raise RuntimeError(f'{argv[:3]} exited {result.returncode}: {result.stderr[-1200:]}')
    return result


def json_command(argv, **options):
    return json.loads(command(argv, **options).stdout)


def from_archive(directory):
    path = ROOT / 'results' / directory
    manifest = json.loads((path / 'manifest.json').read_text(encoding='utf-8'))
    report = path / 'report.json'
    if manifest['status'] != 'passed' or sha(report) != manifest['sha256']['report.json']:
        raise ValueError(f'research report failed archive verification: {directory}')
    return dict(experiment=directory, report_sha256=sha(report), report=json.loads(report.read_text(encoding='utf-8')))


def research():
    return {
        'independent': from_archive('csc-regime-residual-analysis-20261118-v2'),
        'development': from_archive('csc-episode-harm-20261118-v2'),
    }


def publish(data):
    DATA.mkdir(exist_ok=True)
    data['updated_at'] = now()
    target = DATA / 'latest.json'
    pending = DATA / f'.{uuid4().hex}.json'
    write(pending, data)
    pending.replace(target)


def up(build=False):
    DATA.mkdir(exist_ok=True)
    if build:
        command(['docker', 'build', '-t', IMAGE, '-f', 'deployments/Dockerfile.faculty', '.'], timeout=240)
    command(COMPOSE + ['up', '-d', '--wait', 'console', 'production'], timeout=90)
    refresh()


def refresh():
    latest = DATA / 'latest.json'
    data = (json.loads(latest.read_text(encoding='utf-8')) if latest.is_file()
            else dict(status='ready', research=research(), infrastructure={}))
    data['infrastructure']['containers'] = containers()
    if data.get('mode') == 'kubernetes' and data.get('run_id'):
        try:
            context = data.get('infrastructure', {}).get('context')
            pods = [pod_record(p) for p in kube_items('pods', data['run_id'], context)]
            jobs = kube_items('jobs', data['run_id'], context)
        except RuntimeError:
            pods, jobs = [], []
        data['infrastructure']['pods'] = pods
        data['infrastructure']['jobs'] = [dict(name=j['metadata']['name'], namespace=NAMESPACE,
                                              status=j.get('status', {})) for j in jobs]
    publish(data)


def containers():
    identifiers = command(COMPOSE + ['ps', '-aq']).stdout.splitlines()
    if not identifiers:
        return []
    values = json_command(['docker', 'inspect', *identifiers])
    return [dict(id=r['Id'][:12], name=r['Name'].lstrip('/'), image=r['Config']['Image'],
                 status=r['State']['Status'], started_at=r['State']['StartedAt'],
                 health=r['State'].get('Health', {}).get('Status'), restart_count=r['RestartCount'])
            for r in values]


def cluster(context=None, image=None):
    kube = KUBE if context is None else remote_kube(context)
    if context is None:
        current = command(['kubectl', 'config', 'current-context']).stdout.strip()
        if current != 'docker-desktop':
            raise RuntimeError('faculty demo requires the Docker Desktop context')
    else:
        # Validate the named context and immutable image before touching the cluster.
        preflight(context, image)
    existing = command(kube + ['get', 'ns', NAMESPACE, '--ignore-not-found', '-o', 'json']).stdout
    if existing and json.loads(existing)['metadata']['labels'].get('app.kubernetes.io/managed-by') != 'csc-faculty-demo':
        raise RuntimeError('refusing to modify an unowned namespace')
    command(kube + ['apply', '-f', 'deployments/faculty-kubernetes.json'])
    if context is not None:
        return image
    image_id = command(['docker', 'image', 'inspect', IMAGE, '--format', '{{.Id}}']).stdout.strip()
    # Import the actual built image into the chosen Kubernetes worker's runtime.
    with tempfile.TemporaryDirectory(prefix='csc-faculty-import-') as tmp:
        archive = Path(tmp) / 'image.tar'
        command(['docker', 'save', '-o', str(archive), IMAGE], timeout=120)
        with archive.open('rb') as payload:
            result = subprocess.run(['docker', 'exec', '-i', NODE, 'ctr', '-n', 'k8s.io', 'images', 'import', '-'],
                                    stdin=payload, capture_output=True, timeout=120)
        if result.returncode:
            raise RuntimeError(result.stderr.decode('utf-8', errors='replace')[-1200:])
    return image_id


def job_spec(name, run, request, image=None):
    remote = image is not None
    pod = dict(restartPolicy='Never', serviceAccountName='shadow', automountServiceAccountToken=False,
               securityContext={'runAsNonRoot': True, 'runAsUser': 10001,
                                'seccompProfile': {'type': 'RuntimeDefault'}},
               containers=[dict(name='shadow', image=image or IMAGE,
                                imagePullPolicy='IfNotPresent' if remote else 'Never',
                                command=MODULE + ['worker'],
                                env=[dict(name='CSC_WORKER_REQUEST', value=json.dumps(request, separators=(',', ':')))],
                                resources=dict(requests={'memory': '24Mi', 'cpu': '25m'},
                                               limits={'memory': '96Mi', 'cpu': '500m'}),
                                securityContext=dict(allowPrivilegeEscalation=False, readOnlyRootFilesystem=True,
                                                     capabilities={'drop': ['ALL']}))])
    if not remote:
        pod['nodeSelector'] = {'kubernetes.io/hostname': NODE}
    return dict(apiVersion='batch/v1', kind='Job',
                metadata=dict(name=name, namespace=NAMESPACE, labels={'csc-demo-run': run}),
                spec=dict(backoffLimit=0, activeDeadlineSeconds=45,
                          template=dict(metadata=dict(labels={'csc-demo-run': run}), spec=pod)))


def kube_items(kind, run, context=None):
    kube = KUBE if context is None else remote_kube(context)
    return json_command(kube + ['-n', NAMESPACE, 'get', kind, '-l', f'csc-demo-run={run}', '-o', 'json'])['items']


def pod_record(pod):
    state = pod['status']
    cs = next(iter(state.get('containerStatuses', [])), {})
    lifecycle = cs.get('state', {})
    ended = lifecycle.get('terminated', {})
    return dict(name=pod['metadata']['name'], job=pod['metadata']['labels'].get('job-name'),
                uid=pod['metadata']['uid'], namespace=NAMESPACE, node=pod['spec'].get('nodeName'),
                phase=state.get('phase'), start_time=state.get('startTime'), lifecycle=lifecycle,
                restart_count=cs.get('restartCount'), image_id=cs.get('imageID'),
                started_at=ended.get('startedAt') or lifecycle.get('running', {}).get('startedAt'),
                finished_at=ended.get('finishedAt'))


def kube_worker(name, run, request, data, out, context=None, image=None):
    kube = KUBE if context is None else remote_kube(context)
    spec = job_spec(name, run, request, image=image)
    write(out / f'{name}-job.json', spec)
    command(kube + ['create', '-f', '-'], stdin=json.dumps(spec))
    expires = time.monotonic() + 58
    previous = None
    record = next(r for r in data['branches'] if r['job'] == name)
    while time.monotonic() < expires:
        pods = [pod_record(p) for p in kube_items('pods', run, context)]
        jobs = kube_items('jobs', run, context)
        data['infrastructure']['pods'] = pods
        data['infrastructure']['jobs'] = [dict(name=j['metadata']['name'], namespace=NAMESPACE,
                                              status=j.get('status', {})) for j in jobs]
        pod = next((p for p in pods if p['job'] == name), None)
        state = pod['phase'] if pod else 'Job created'
        if state != previous:
            data['events'].append(dict(at=now(), branch_id=record['branch_id'], job=name, status=state))
            previous = state
        record.update(status=state, pod=pod['name'] if pod else None, timestamps=pod)
        publish(data)
        if state in ('Succeeded', 'Failed'):
            logs = command(kube + ['-n', NAMESPACE, 'logs', pod['name']], check=False)
            (out / f'{name}.log').write_text(logs.stdout + logs.stderr, encoding='utf-8')
            events = json_command(kube + ['-n', NAMESPACE, 'get', 'events', '--field-selector',
                                          f"involvedObject.uid={pod['uid']}", '-o', 'json'])['items']
            data['infrastructure']['events'].extend(dict(reason=e.get('reason'), message=e.get('message'),
                                                        pod=pod['name'], time=e.get('lastTimestamp')) for e in events)
            if state == 'Failed':
                record['error'] = logs.stdout.strip()[-500:] or pod['lifecycle'].get('terminated', {}).get('reason')
            return json.loads(logs.stdout) if state == 'Succeeded' and logs.returncode == 0 else None
        time.sleep(.6)
    record['status'] = 'Observation deadline'
    return None


PROBE = """import hashlib
from csc.cloud_pilot_coordinator import submit
import json
request={'request_id':'faculty-probe','payload':'live-csc-probe','iterations':1}
print(json.dumps(submit('production','http://production:8090/v1/work',request,
   hashlib.sha256(request['payload'].encode()).hexdigest(),3)))
"""


def production_probe():
    return json_command(COMPOSE + ['exec', '-T', 'console', 'python', '-c', PROBE])


def run(mode, fault=False, context=None, image=None):
    if mode == 'kubernetes' and ((context is None) != (image is None)):
        raise ValueError('remote mode requires both --context and --image')
    remote = mode == 'kubernetes' and context is not None
    if remote:
        validate_remote_image(image)
    run_id = f'faculty-{uuid4().hex[:10]}'
    out = ROOT / 'results' / f'csc-{run_id}'
    out.mkdir(parents=True, exist_ok=False)
    data = dict(status='running', mode=mode, run_id=run_id, scenario='isolated worker fault' if fault else 'normal decision',
                infrastructure=dict(namespace=NAMESPACE if mode == 'kubernetes' else None,
                                    context=context if remote else None,
                                    image=None, containers=containers(), jobs=[], pods=[], events=[]),
                branches=[], events=[], research=research(), history=[])
    latest = DATA / 'latest.json'
    if latest.is_file():
        prior = json.loads(latest.read_text(encoding='utf-8'))
        data['history'] = prior.get('history', [])[-4:]
        if prior.get('run_id'):
            data['history'].append({k: prior.get(k) for k in
                                    ('run_id', 'status', 'mode', 'scenario', 'updated_at',
                                     'production', 'branches', 'advice', 'events', 'infrastructure')})
    publish(data)
    status = 'failed'
    try:
        data['infrastructure']['image'] = (cluster(context, image) if mode == 'kubernetes' else command(
            ['docker', 'image', 'inspect', IMAGE, '--format', '{{.Id}}']).stdout.strip())
        data['infrastructure']['service'] = dict(before=production_probe())
        # Persist the authoritative lab output in the production container's private tmpfs.
        path = f'/tmp/{run_id}.json'
        code = ('import pathlib,subprocess,sys; p=pathlib.Path(sys.argv[1]); '
                'r=subprocess.check_output([sys.executable,"-m","csc.faculty_demo","prepare",sys.argv[2]]); '
                'p.write_bytes(r); sys.stdout.buffer.write(r)')
        prepared = json_command(COMPOSE + ['exec', '-T', 'production', 'python', '-c', code, path, run_id])
        write(out / 'prepared.json', prepared)
        requests = [request for request in prepared['worker_requests'] if request['branch']['role'] != 'PRODUCTION']
        production = prepared['production']
        data['production'] = dict(branch_id=production['branch']['branch_id'], action=production['branch']['action'],
                                  anchor_id=production['branch']['parent_snapshot_id'],
                                  observed_at=now(),
                                  watermark=production['snapshot_before']['input_sequence_watermark'],
                                  before=production['snapshot_before'], after=production['snapshot_after'],
                                  metrics=production['metrics'], utility=production['utility'],
                                  audit=production['gateway_audit'] + production['world_audit'])
        by_id = {}
        for i, request in enumerate(requests):
            branch = request['branch']
            name = f'{run_id}-{i}'
            item = dict(branch_id=branch['branch_id'], role=branch['role'], action=branch['action'], status='Created',
                        namespace=NAMESPACE if mode == 'kubernetes' else None, job=name if mode == 'kubernetes' else None)
            data['branches'].append(item)
            data['events'].append(dict(at=now(), branch_id=item['branch_id'], status='Created'))
            publish(data)
            if fault and i == len(requests) - 1:
                request = dict(request, fault='crash')
            if mode == 'kubernetes':
                result = kube_worker(name, run_id, request, data, out, context, image)
            else:
                # Keep the disposable container until explicit cleanup so inspect and logs remain available.
                payload = command(COMPOSE + ['run', '--name', name, '--no-deps', '-T', 'worker'],
                                  stdin=json.dumps(request), timeout=45, check=False)
                (out / f'{name}.log').write_text(payload.stdout + payload.stderr, encoding='utf-8')
                state = json_command(['docker', 'inspect', name])[0]
                item['container_id'] = state['Id'][:12]
                item['timestamps'] = {'started_at': state['State']['StartedAt'], 'finished_at': state['State']['FinishedAt']}
                result = json.loads(payload.stdout) if payload.returncode == 0 else None
                if result is None:
                    item['error'] = payload.stdout.strip()[-500:] or payload.stderr.strip()[-500:]
            by_id[item['branch_id']] = result
            item['status'] = 'Completed' if result is not None else 'Failed'
            data['events'].append(dict(at=now(), branch_id=item['branch_id'], status=item['status']))
            publish(data)
        write(out / 'worker-results.json', by_id)
        checked = command(COMPOSE + ['exec', '-T', 'console', *MODULE, 'compare'],
                          stdin=json.dumps(dict(prepared=prepared, branches=by_id)), check=False)
        compared = json.loads(checked.stdout)
        write(out / 'comparison.json', compared)
        if checked.returncode:
            if not fault or 'missing worker evidence' not in compared.get('error', ''):
                raise RuntimeError(compared.get('error', 'worker comparison failed'))
            for branch in data['branches']:
                branch['evidence'] = 'Missing' if by_id[branch['branch_id']] is None else 'Withheld: incomplete set'
            data['advice'] = dict(decision='ABSTAIN', reason=compared['error'], method='Cloud evidence completeness')
        else:
            results = {r['branch_id']: r for r in compared['predictions']}
            for branch in data['branches']:
                prediction = results[branch['branch_id']]
                branch.update(prediction, advantage=prediction['advantage_vs_mirror'], evidence='Admitted')
            data['advice'] = dict(compared['advisory'], method='Cloud evidence completeness',
                                  best_action=compared['best_candidate']['action'])
        after = json_command(COMPOSE + ['exec', '-T', 'production', 'cat', path])
        data['production']['unchanged'] = after == prepared
        data['infrastructure']['service']['after'] = production_probe()
        data['infrastructure']['containers'] = containers()
        if not data['production']['unchanged'] or data['advice']['decision'].lower() != 'abstain':
            raise RuntimeError('production or advisory invariant failed')
        if not all(stage['success'] for stage in data['infrastructure']['service'].values()):
            raise RuntimeError('production HTTP integrity probe failed')
        if sum(result is None for result in by_id.values()) != int(fault):
            raise RuntimeError('failure count does not match the declared scenario')
        data['status'] = 'complete'
        status = 'passed'
    except Exception as exc:
        data.update(status='failed', error=str(exc))
        data['advice'] = dict(decision='ABSTAIN', reason='Invalid or incomplete execution evidence',
                              method='Cloud evidence completeness')
        raise
    finally:
        publish(data)
        write(out / 'demo.json', data)
        seal(out, status)
    print(out)


def cloud_run(scenario, context, image, live_request_id=None, progress=None):
    def report(stage, **details):
        if progress is not None:
            progress(stage, details)
    if scenario not in SCENARIOS:
        raise ValueError('unknown cloud scenario')
    if (scenario == 'live') != (live_request_id is not None):
        raise ValueError('--request-id is required only for the live scenario')
    if live_request_id is not None:
        from csc.cloud_pilot import validate_work
        validate_work({'request_id': live_request_id, 'payload': 'faculty-live-request', 'iterations': 1})

    report('VALIDATING_FROZEN_TARGET', context=context, image=image)
    # Frozen inputs are checked before any Kubernetes mutation.
    spec = load_spec()
    _fixed(context, spec['cluster']['context'], 'cloud context')
    _fixed(image, spec['image'], 'cloud image')
    preflight(context, image)
    workload = materialize_workload(spec)
    kube = cloud_kube(context)
    run_id = f'cloud-{scenario}-{uuid4().hex[:10]}'
    out = ROOT / 'results' / f'csc-faculty-cloud-{scenario}-{uuid4().hex[:10]}'
    out.mkdir(parents=True, exist_ok=False)
    artifacts = {'run-spec.json': spec}
    status, failure = 'failed', None
    demo = {'schema_version': 1, 'status': 'running', 'scenario': scenario, 'run_id': run_id,
            'decision_id': run_id, 'started_at': now(), 'context': context, 'image': image,
            'advice': {'decision': 'ABSTAIN', 'reason': 'Cloud-domain advice is not calibrated'}}
    reference = {'status': 'not_applicable', 'reason': f'{scenario} does not include reference trials'}
    authoritative = {}
    before = {}
    after = {}
    prepared = {}
    worker_results = {}
    comparison = {}
    try:
        artifacts['environment.json'] = cloud_environment(kube, context, image, spec)
        report('ENVIRONMENT_CAPTURED', namespace=CLOUD_NAMESPACE)
        authoritative = ensure_authoritative(kube, image, spec['workload']['production_replicas'])
        report('AUTHORITATIVE_SERVICE_READY', service=AUTHORITATIVE,
               replicas=spec['workload']['production_replicas'])
        artifacts['authoritative.json'] = authoritative
        cluster(context, image)  # Create/validate the isolated, credential-free worker namespace.
        report('SHADOW_NAMESPACE_READY', namespace=NAMESPACE)

        before_id = live_request_id if scenario == 'live' else f'{run_id}-before'
        before_request = {'request_id': before_id, 'payload': f'{run_id}:authoritative:before', 'iterations': 1}
        before = service_probe(kube, CLOUD_NAMESPACE, AUTHORITATIVE, before_request, run_id,
                               spec['workload']['production_replicas'])
        artifacts['service-before.json'] = before
        report('PRODUCTION_REQUEST_CONFIRMED', decision_id=run_id)

        prepared = csc_demo.prepare(run_id)
        artifacts['prepared.json'] = prepared
        requests = [request for request in prepared['worker_requests']
                    if request['branch']['role'] != 'PRODUCTION']
        report('ANCHOR_CAPTURED', anchor_id=prepared['anchor']['snapshot_id'],
               branches=[{'branch_id': request['branch']['branch_id'],
                          'role': request['branch']['role'], 'action': request['branch']['action']}
                         for request in requests])
        runner_data = {'branches': [], 'events': [],
                       'infrastructure': {'jobs': [], 'pods': [], 'events': []}}
        by_id = {}
        for index, request in enumerate(requests):
            branch = request['branch']
            name = f'{run_id}-{index}'
            runner_data['branches'].append({'branch_id': branch['branch_id'], 'role': branch['role'],
                                            'action': branch['action'], 'status': 'Created',
                                            'namespace': NAMESPACE, 'job': name})
            runner_data['events'].append({'at': now(), 'branch_id': branch['branch_id'], 'status': 'Created'})
            report('SHADOW_JOB_RUNNING', branch_id=branch['branch_id'], role=branch['role'],
                   action=branch['action'], job=name, kubernetes_run_id=run_id)
            if scenario == 'fault' and index == len(requests) - 1:
                request = dict(request, fault='crash')
            result = kube_worker(name, run_id, request, runner_data, out, context, image)
            by_id[branch['branch_id']] = result
            report('SHADOW_JOB_FINISHED', branch_id=branch['branch_id'], role=branch['role'],
                   action=branch['action'], job=name, status='COMPLETED' if result is not None else 'FAILED')
        worker_results = {'branches': by_id, 'runtime': runner_data}
        artifacts['worker-results.json'] = worker_results

        try:
            comparison = csc_demo.compare({'prepared': prepared, 'branches': by_id})
            if scenario == 'fault':
                raise RuntimeError('fault scenario unexpectedly produced complete comparison evidence')
        except ValueError as exc:
            comparison = {'schema_version': 1, 'status': 'REFUSED', 'error': str(exc)}
            if scenario != 'fault' or 'missing worker evidence' not in str(exc):
                raise
        artifacts['comparison.json'] = comparison
        report('COMPARISON_COMPLETE', status=comparison['status'])

        if scenario in REFERENCE_SCENARIOS:
            reference = reference_trials(kube, image, spec, workload)
            reference['status'] = 'complete'
            if reference['cleanup'] != 'passed':
                raise RuntimeError('reference namespace cleanup failed')
        artifacts['reference-results.json'] = reference

        after_request = {'request_id': f'{run_id}-after',
                         'payload': f'{run_id}:authoritative:after', 'iterations': 1}
        after = service_probe(kube, CLOUD_NAMESPACE, AUTHORITATIVE, after_request, run_id,
                              spec['workload']['production_replicas'])
        artifacts['service-after.json'] = after
        final_authoritative = capture_workload(kube, CLOUD_NAMESPACE, AUTHORITATIVE)
        if (authoritative['deployment']['metadata']['uid'] != final_authoritative['deployment']['metadata']['uid'] or
                final_authoritative['deployment']['spec']['replicas'] != spec['workload']['production_replicas'] or
                before['decision_id'] != run_id or after['decision_id'] != run_id or
                demo['advice']['decision'] != 'ABSTAIN'):
            raise RuntimeError('authoritative identity, replica, decision, or abstention invariant failed')
        demo.update(status='complete', finished_at=now(), production_decision_preserved=True,
                    authoritative_before_uid=authoritative['deployment']['metadata']['uid'],
                    authoritative_after_uid=final_authoritative['deployment']['metadata']['uid'],
                    reference_status=reference.get('status'), comparison_status=comparison.get('status'))
        status = 'passed'
        report('PRODUCTION_CONTINUITY_CONFIRMED', service=AUTHORITATIVE)
    except Exception as exc:
        failure = {'class': type(exc).__name__, 'reason': str(exc)}
        demo.update(status='failed', finished_at=now(), failure=failure)
        raise
    finally:
        artifacts.setdefault('environment.json', {'context': context, 'image': image, 'capture': 'failed'})
        artifacts.setdefault('authoritative.json', authoritative)
        artifacts.setdefault('service-before.json', before)
        artifacts.setdefault('prepared.json', prepared)
        artifacts.setdefault('worker-results.json', worker_results)
        artifacts.setdefault('comparison.json', comparison)
        artifacts.setdefault('service-after.json', after)
        artifacts.setdefault('reference-results.json', reference)
        artifacts['demo.json'] = demo
        for name, value in artifacts.items():
            path = out / name
            if not path.exists():
                write(path, value)
        seal(out, status, failure)
    print(out)
    return out


def down(context=None):
    command(COMPOSE + ['down', '--remove-orphans'])
    kube = KUBE if context is None else remote_kube(context)
    if context is not None or command(['kubectl', 'config', 'current-context'], check=False).stdout.strip() == 'docker-desktop':
        for name in (NAMESPACE, CLOUD_NAMESPACE, REFERENCE_NAMESPACE):
            ns = command(kube + ['get', 'ns', name, '--ignore-not-found', '-o', 'json']).stdout
            if ns and json.loads(ns)['metadata']['labels'].get(MANAGED_BY) == OWNER:
                command(kube + ['delete', 'ns', name, '--wait=false'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=('spec', 'up', 'run', 'cloud', 'status', 'down'))
    parser.add_argument('--build', action='store_true')
    parser.add_argument('--mode', choices=('docker', 'kubernetes'), default='docker')
    parser.add_argument('--fault', action='store_true')
    parser.add_argument('--context', help='explicit kubectl context for remote Kubernetes execution')
    parser.add_argument('--image', help='digest-pinned registry image for remote Kubernetes execution')
    parser.add_argument('--scenario', choices=SCENARIOS)
    parser.add_argument('--request-id', help='faculty-supplied ASCII request ID for a live run')
    args = parser.parse_args()
    if args.command == 'cloud':
        if not (args.context and args.image and args.scenario):
            parser.error('cloud requires --scenario, --context and --image')
        if (args.scenario == 'live') != (args.request_id is not None):
            parser.error('--request-id is required only for cloud --scenario live')
        if args.build or args.fault or args.mode != 'docker':
            parser.error('--build/--fault/--mode are not valid with cloud')
    elif args.command == 'run' and (args.context or args.image):
        if args.mode != 'kubernetes':
            parser.error('--context/--image are only valid with --mode kubernetes')
        if not (args.context and args.image):
            parser.error('remote mode requires both --context and --image')
    elif args.command == 'down':
        if args.image:
            parser.error('--image is not valid with down')
    elif args.context or args.image or args.scenario or args.request_id:
        parser.error('--context/--image are only valid with run or down')
    if args.command == 'spec':
        # Validation and preview only: never touches Docker or Kubernetes.
        spec = load_spec()
        print(json.dumps(dict(spec=spec, workload=materialize_workload(spec)), sort_keys=True))
    elif args.command == 'up':
        up(args.build)
    elif args.command == 'run':
        run(args.mode, args.fault, args.context, args.image)
    elif args.command == 'cloud':
        cloud_run(args.scenario, args.context, args.image, args.request_id)
    elif args.command == 'status':
        refresh()
    else:
        down(args.context)


if __name__ == '__main__':
    main()
