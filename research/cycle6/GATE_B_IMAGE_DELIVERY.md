# Cycle 6 Gate B image-delivery diagnostic

**Status:** Historical blocker, subsequently bypassed by deterministic preload
of the exact frozen OCI image into all three node containerd stores.

Docker Desktop's documented kind mode uses separate containerd node image
stores, with the Desktop containerd image store enabled. The immutable local
CSC image was present in the Desktop store as
`sha256:8a48256c33842166295a8cc43aafeadcb806d775083ecc42365ade4ef5bab9f1`,
but was not present in the three node stores.

Two bounded disposable delivery attempts were made. First, a digest-qualified
host registry reference was intercepted by the Docker Desktop
`registry-mirror:1273` and returned HTTP 500. Second, the same image was
pushed unchanged to an ephemeral registry attached directly to Docker's
existing `kind` network. A node-network request for its OCI manifest returned
HTTP 200 and the exact digest, but Kubernetes CRI again intercepted the image
pull at `registry-mirror:1273` and returned HTTP 500 before the registry was
contacted. The namespace and registry were removed.

The failure is therefore the Docker Desktop kind registry-mirror path, not an
ambiguous tag or a content mismatch. No supported per-node loading mechanism is
exposed by this environment without changing Docker Desktop/cluster settings.
The mirror attempted HTTPS against the temporary HTTP registry. The later Gate B
attempt used node preload plus the exact digest-qualified reference and
`imagePullPolicy: Never`, so registry behavior was outside its runtime path.
Runtime image identity was verified during the successful non-evidentiary smoke.
