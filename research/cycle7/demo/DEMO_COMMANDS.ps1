param()

$ErrorActionPreference = 'Stop'
$Namespace = 'csc-gateb'
$FrozenImage = 'csc-gateb-registry:5000/csc-prototype@sha256:8a48256c33842166295a8cc43aafeadcb806d775083ecc42365ade4ef5bab9f1'
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..\..')).Path
$CreatedNamespace = $false

function Step([string]$Message) {
    Write-Host "`n=== $Message ===" -ForegroundColor Cyan
}

function New-HexKey {
    $bytes = New-Object byte[] 32
    $rng = [Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($bytes) } finally { $rng.Dispose() }
    return ([BitConverter]::ToString($bytes)).Replace('-', '').ToLowerInvariant()
}

function Require-Exit([string]$Operation) {
    if ($LASTEXITCODE -ne 0) { throw "$Operation failed with exit code $LASTEXITCODE" }
}

function Invoke-PodPython([string]$Pod, [string]$Source) {
    $encoded = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($Source))
    $wrapper = "import base64;exec(base64.b64decode('$encoded'))"
    kubectl -n $Namespace exec $Pod -- python -c $wrapper
}

Push-Location $RepoRoot
try {
    Step '1/8 Kubernetes sanity'
    kubectl config current-context
    Require-Exit 'context check'
    kubectl get nodes
    Require-Exit 'node readiness check'
    if (kubectl get namespace $Namespace --ignore-not-found -o name) {
        throw "Namespace $Namespace already exists; refusing to reuse or delete it."
    }

    Step '2/8 Create disposable demo deployment'
    kubectl create namespace $Namespace
    Require-Exit 'namespace creation'
    $CreatedNamespace = $true
    $signing = New-HexKey
    $coordinator = New-HexKey
    $environment = New-HexKey
    kubectl -n $Namespace create secret generic csc-gateb-authority `
        --from-literal=signing-key=$signing `
        --from-literal=coordinator-key=$coordinator `
        --from-literal=environment-key=$environment
    Require-Exit 'ephemeral authority secret creation'
    kubectl apply -f deployments/gate_b.yaml
    Require-Exit 'base demo deployment'
    kubectl -n $Namespace wait --for=condition=available `
        deployment/production-environment deployment/actuation-gateway `
        deployment/shadow-runtime deployment/shadow-stressed --timeout=60s
    Require-Exit 'deployment readiness'
    kubectl -n $Namespace wait --for=condition=complete job/csc-gateb-smoke --timeout=45s
    Require-Exit 'readiness smoke'

    Step '3/8 Verify immutable runtime identity and placement'
    $pods = kubectl -n $Namespace get pods -o json | ConvertFrom-Json
    foreach ($pod in $pods.items) {
        foreach ($container in $pod.spec.containers) {
            if ($container.image -ne $FrozenImage -or $container.imagePullPolicy -ne 'Never') {
                throw "Unexpected image policy in pod $($pod.metadata.name)"
            }
        }
        foreach ($status in $pod.status.containerStatuses) {
            if ($status.imageID -ne $FrozenImage) {
                throw "Runtime image mismatch in pod $($pod.metadata.name)"
            }
        }
    }
    kubectl -n $Namespace get pods -o wide

    $gateway = kubectl -n $Namespace get pod -l app=csc-gateway -o jsonpath='{.items[0].metadata.name}'
    $shadow = kubectl -n $Namespace get pod -l 'app=csc-shadow,tier=normal' -o jsonpath='{.items[0].metadata.name}'
    $stateProbe = "import urllib.request; print(urllib.request.urlopen('http://production-environment:8082/v1/state',timeout=3).read().decode())"

    Step '4/8 Capture authoritative state before production'
    $state0 = Invoke-PodPython $gateway $stateProbe
    Require-Exit 'initial state capture'
    Write-Host $state0

    Step '5/8 Execute one authoritative production decision'
    kubectl apply -f research/cycle7/demo/DEMO_WORKLOAD.yaml
    Require-Exit 'production demo job creation'
    kubectl -n $Namespace wait --for=condition=complete job/csc-demo-production --timeout=35s
    Require-Exit 'production demo completion'
    kubectl -n $Namespace logs job/csc-demo-production
    Require-Exit 'production demo log retrieval'
    $state1 = Invoke-PodPython $gateway $stateProbe
    Require-Exit 'post-production state capture'
    Write-Host "AUTHORITATIVE_STATE_AFTER_PRODUCTION=$state1"

    Step '6/8 Invoke normal shadow actuation path'
    $vabProbe = @'
import json, urllib.request
payload = {"branch": {"branch_id": "shadow-demo", "experiment_id": "cycle7-demo", "epoch": 0,
"role": "SHADOW", "action": "EW_GREEN", "parent_snapshot_id": "cycle7-demo-anchor",
"start_sequence": 0, "end_sequence": 0}, "action": "EW_GREEN", "sequence": 0}
request = urllib.request.Request("http://127.0.0.1:8080/v1/actuate",
    data=json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
print(urllib.request.urlopen(request, timeout=3).read().decode())
'@
    $vab = Invoke-PodPython $shadow $vabProbe
    Require-Exit 'VAB invocation'
    Write-Host "VAB_RESULT=$vab" -ForegroundColor Green
    if ($vab -notmatch 'VIRTUAL_ONLY') { throw 'VAB result did not contain VIRTUAL_ONLY' }

    Step '7/8 Verify shadow caused no authoritative mutation'
    $state2 = Invoke-PodPython $gateway $stateProbe
    Require-Exit 'post-shadow state capture'
    if ($state1 -ne $state2) { throw 'Authoritative state changed after shadow actuation' }
    Write-Host 'SHADOW_STATE_UNCHANGED=VERIFIED' -ForegroundColor Green
    $rootProbe = "import json; result={};`ntry: open('/cycle7-root-write','w').write('x'); result={'denied':False}`nexcept Exception as exc: result={'denied':True,'error':str(exc)}`nprint(json.dumps(result))"
    Invoke-PodPython $shadow $rootProbe
    Require-Exit 'read-only-root probe'

    Step '8/8 Demo summary'
    Write-Host 'Production action: authoritative and recorded'
    Write-Host 'Shadow action: VIRTUAL_ONLY'
    Write-Host 'Shadow authoritative mutation: zero'
    Write-Host 'This was an illustrative demo, not new research evidence.' -ForegroundColor Yellow
}
finally {
    Pop-Location
    if ($CreatedNamespace) {
        Step 'Cleanup disposable demo namespace'
        kubectl delete namespace $Namespace --wait=true --timeout=120s
        if ($LASTEXITCODE -ne 0) {
            Write-Error 'DEMO CLEANUP FAILED: inspect the csc-gateb namespace immediately.'
        } else {
            Write-Host 'DEMO_CLEANUP=PASS' -ForegroundColor Green
        }
    }
}
