"""Run one bounded OpenCode task; never retry automatically."""
import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time

ROOT = Path(__file__).resolve().parents[1]


def source_hashes():
    paths = [ROOT / 'AGENTS.md', ROOT / 'pyproject.toml', ROOT / 'Dockerfile']
    for directory in ('csc', 'experiments', 'tests', 'deployments', 'configs', 'research/operational'):
        paths.extend(path for path in (ROOT / directory).rglob('*')
                     if path.is_file() and path.suffix in ('.py', '.md', '.yaml', '.yml', '.json', '.toml'))
    return {str(path.relative_to(ROOT)): hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(set(paths)) if path.is_file()}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--task', required=True)
    parser.add_argument('--timeout', type=int, default=900)
    parser.add_argument('--execute', action='store_true', help='Without this, print the task command only')
    args = parser.parse_args()
    task = (ROOT / args.task).resolve()
    task.relative_to(ROOT / 'research' / 'operational')
    if not task.is_file() or not 30 <= args.timeout <= 1800:
        parser.error('Task must exist under research/operational; timeout must be 30..1800')
    executable = shutil.which('opencode.cmd' if os.name == 'nt' else 'opencode')
    if not executable:
        parser.error('OpenCode is not installed')
    command = [executable, 'run', '--format', 'json', '--file', str(task),
               'Follow research/operational/START_HERE.md and the attached task. Use Ponytail full. Implement only the assigned task.']
    if not args.execute:
        print(json.dumps({'command': command, 'timeout_seconds': args.timeout, 'executed': False}, indent=2))
        return
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    output = ROOT / 'results' / 'operational-agent' / stamp
    output.mkdir(parents=True, exist_ok=False)
    (output / 'source-before.json').write_text(json.dumps(source_hashes(), indent=2), encoding='utf-8')
    (output / 'task.md').write_bytes(task.read_bytes())
    (output / 'instructions.md').write_bytes((ROOT / 'research/operational/START_HERE.md').read_bytes())
    for name, git_args in [('status-before.txt', ['status', '--short']), ('diff-before.patch', ['diff', '--binary'])]:
        with (output / name).open('wb') as stream:
            subprocess.run(['git', *git_args], cwd=ROOT, stdout=stream, check=True)
    start = time.monotonic()
    status = 'finished'
    with (output / 'agent.jsonl').open('wb') as stream:
        process = subprocess.Popen(command, cwd=ROOT, stdout=stream, stderr=subprocess.STDOUT,
                                   start_new_session=os.name != 'nt')
        try:
            code = process.wait(timeout=args.timeout)
        except subprocess.TimeoutExpired:
            status = 'timeout'
            if os.name == 'nt':
                subprocess.run(['taskkill', '/PID', str(process.pid), '/T', '/F'], check=True, timeout=15, stdout=stream, stderr=stream)
            else:
                os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=15)
            code = 124
    record = {'status': status, 'exit_code': code, 'elapsed_seconds': time.monotonic()-start,
              'task': str(task.relative_to(ROOT)), 'task_sha256': hashlib.sha256(task.read_bytes()).hexdigest(),
              'head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
              'note': 'Agent exit zero is not acceptance evidence. Inspect its named acceptance result.'}
    (output / 'source-after.json').write_text(json.dumps(source_hashes(), indent=2), encoding='utf-8')
    record['artifact_sha256'] = {path.name: hashlib.sha256(path.read_bytes()).hexdigest()
                                 for path in sorted(output.iterdir()) if path.is_file()}
    (output / 'manifest.json').write_text(json.dumps(record, indent=2), encoding='utf-8')
    print(json.dumps({'output': str(output), **record}, indent=2))
    raise SystemExit(code)


if __name__ == '__main__':
    main()
