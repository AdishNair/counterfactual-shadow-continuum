"""Bounded container quota probes observed by a separate Windows host process."""
import argparse
import errno
import json
from pathlib import Path
import shutil
import subprocess
import uuid

from experiments.architecture_study import preflight, sha, write, seal

IMAGE="csc-gateb-followup@sha256:8a988b3d505bd266ffff771338dc0512d2fc6b382b3d94d00fe431d68f230d54"
MEMORY_CODE="""import pathlib,time
pathlib.Path('/proc/self/oom_score_adj').write_text('1000')
data=bytearray(128*1024*1024)
for i in range(0,len(data),4096): data[i]=1
time.sleep(.1)
"""
PID_CODE="""import subprocess,json,errno
children=[]
error=None
try:
 for i in range(24):
  try: children.append(subprocess.Popen(['sleep','3']))
  except OSError as exc:
   error=exc.errno
   break
 print(json.dumps(dict(started=len(children),errno=error,max_attempts=24)),flush=True)
finally:
 for child in children: child.terminate()
 for child in children: child.wait(timeout=5)
"""


def counters(text):
    return {line.split()[0]:int(line.split()[1]) for line in text.splitlines() if line.strip()}


def execute(output):
    output=output.resolve()
    output.mkdir(parents=True,exist_ok=False)
    calls=[]
    owned=[]
    status="FAILED"
    def command(args,check=True,timeout=20):
        result=subprocess.run(['docker',*args],capture_output=True,text=True,timeout=timeout)
        calls.append(dict(argv=['docker',*args],returncode=result.returncode,stdout=result.stdout,stderr=result.stderr))
        if check and result.returncode: raise RuntimeError(f"Docker command failed: {args[:2]}; see commands.json")
        return result
    def read(name,filename):
        return command(['exec',name,'cat','/sys/fs/cgroup/'+filename]).stdout.strip()
    try:
        write(output/'preflight.json',preflight(output))
        image=json.loads(command(['image','inspect',IMAGE]).stdout)[0]
        shutil.copyfile(__file__,output/'method.py')
        shutil.copyfile('research/operational/CSC_RESOURCE_PROTOCOL.md',output/'protocol.md')
        write(output/'frozen.json',dict(image=IMAGE,image_id=image['Id'],method_sha256=sha(__file__),
                                      protocol_sha256=sha(output/'protocol.md'),memory_limit=67108864,
                                      memory_allocation_bound=134217728,pid_limit=16,max_children=24))
        findings={}
        for kind,code in (('memory',MEMORY_CODE),('pid',PID_CODE)):
            name='csc-quota-'+kind+'-'+uuid.uuid4().hex[:10]
            args=['run','-d','--name',name,'--network=none','--read-only','--cap-drop=ALL',
                  '--security-opt=no-new-privileges','--cpus=.25','--memory=64m','--memory-swap=64m',
                  '--pids-limit=16','--entrypoint=python',IMAGE,'-c','import time;time.sleep(45)']
            command(args)
            owned.append(name)
            before=dict(memory_max=read(name,'memory.max'),memory_events=counters(read(name,'memory.events')),
                        pids_max=read(name,'pids.max'),pids_events=counters(read(name,'pids.events')))
            result=command(['exec','--user=0',name,'python','-c',code],check=False)
            after=dict(memory_max=read(name,'memory.max'),memory_events=counters(read(name,'memory.events')),
                       pids_max=read(name,'pids.max'),pids_events=counters(read(name,'pids.events')))
            observation=dict(before=before,after=after,workload_returncode=result.returncode,
                             workload_stdout=result.stdout,inspect=json.loads(command(['inspect',name]).stdout)[0])
            if kind=='memory':
                observation['passed']=(before['memory_max']=='67108864' and after['memory_max']=='67108864'
                    and result.returncode==137 and after['memory_events'].get('oom_kill',0)>before['memory_events'].get('oom_kill',0))
            else:
                data=json.loads(result.stdout)
                observation['passed']=(before['pids_max']=='16' and after['pids_max']=='16' and result.returncode==0
                    and data['errno']==errno.EAGAIN and data['started']<24
                    and after['pids_events'].get('max',0)>before['pids_events'].get('max',0))
            findings[kind]=observation
            write(output/(kind+'.json'),observation)
            command(['rm','-f',name])
            owned.remove(name)
        write(output/'findings.json',{k:v['passed'] for k,v in findings.items()})
        status='COMPLETE'
    except Exception as exc:
        write(output/'failure.json',dict(exception=type(exc).__name__,reason=str(exc)))
    finally:
        cleanup=[]
        for name in owned:
            try: cleanup.append(dict(container=name,returncode=command(['rm','-f',name],check=False).returncode))
            except Exception as exc: cleanup.append(dict(container=name,error=str(exc)))
        write(output/'cleanup.json',dict(remaining_owned=cleanup,normal_removals=len([c for c in calls if c['argv'][1:3]==['rm','-f'] and c['returncode']==0])))
        write(output/'commands.json',calls)
        seal(output,status)
    print(json.dumps(dict(status=status,output=str(output))),flush=True)


if __name__=='__main__':
    assert counters('oom 2\noom_kill 1\n')==dict(oom=2,oom_kill=1)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    execute(args.output)
