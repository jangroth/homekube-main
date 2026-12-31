#!/usr/bin/env python3
"""Print, as JSON, the top-level owner of every live pod that mounts a Longhorn volume."""
import json
import subprocess
import sys

KUBECONFIG = sys.argv[1]
TRACKING = 'argocd.argoproj.io/tracking-id'


def kubectl(*args):
    out = subprocess.run(
        ['kubectl', '--kubeconfig', KUBECONFIG, *args, '-o', 'json'],
        check=True, capture_output=True, text=True,
    ).stdout
    return json.loads(out)


def key(obj):
    return (obj['metadata']['namespace'], obj['metadata']['name'])


def controller(obj):
    refs = obj['metadata'].get('ownerReferences') or []
    return next((r for r in refs if r.get('controller')), None)


claims = {
    (pv['spec']['claimRef']['namespace'], pv['spec']['claimRef']['name'])
    for pv in kubectl('get', 'pv')['items']
    if pv['spec'].get('csi', {}).get('driver') == 'driver.longhorn.io'
    and pv['spec'].get('claimRef')
}
replicasets = {key(rs): rs for rs in kubectl('get', 'replicasets', '-A')['items']}
statefulsets = {key(s): s for s in kubectl('get', 'statefulsets', '-A')['items']}

targets = {}
for pod in kubectl('get', 'pods', '-A')['items']:
    if pod['status'].get('phase') not in ('Pending', 'Running'):
        continue
    ns = pod['metadata']['namespace']
    if not any(
        (ns, v['persistentVolumeClaim']['claimName']) in claims
        for v in pod['spec'].get('volumes', []) if 'persistentVolumeClaim' in v
    ):
        continue

    obj, kind = pod, 'Pod'
    # Climb ReplicaSet -> Deployment, StatefulSet -> operator CR (e.g. Prometheus)
    while (ref := controller(obj)) is not None:
        kind = ref['kind']
        cached = {'ReplicaSet': replicasets, 'StatefulSet': statefulsets}.get(kind, {})
        if (ns, ref['name']) in cached:
            obj = cached[(ns, ref['name'])]
        else:
            group = ref['apiVersion'].rpartition('/')[0]
            obj = kubectl('get', f'{kind}.{group}' if group else kind, ref['name'], '-n', ns)

    name = obj['metadata']['name']
    policy = obj.get('spec', {}).get('persistentVolumeClaimRetentionPolicy') or {}
    targets[(ns, kind, name)] = {
        'namespace': ns,
        'kind': kind,
        'name': name,
        'pod': pod['metadata']['name'],
        'tracked': TRACKING in (obj['metadata'].get('annotations') or {}),
        'retain': policy.get('whenScaled', 'Retain') == 'Retain',
    }

json.dump(sorted(targets.values(), key=lambda t: (t['namespace'], t['name'])), sys.stdout)
