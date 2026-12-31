# Full cluster shutdown and power-up

For a planned power outage. Powering the pis off with Longhorn volumes attached leaves them to crash recovery (Postgres replays its WAL, replicas may come back faulted and rebuild), and kubelet's graceful shutdown allows only 30s. So `task 24-shutdown` stops every workload that mounts a Longhorn volume, waits for the volumes to detach, and only then powers the nodes off, workers first.

ArgoCD self-heals every app, so the shutdown pauses it; `task 25-power-up` unpauses it, and ArgoCD restores every replica count from git, so nothing needs remembering.

## Shutdown (human step)

1. Stop every running Coder workspace, from the Coder UI or `coder stop <workspace>`. Nothing restores a workspace on power-up, so the shutdown refuses to run while one is up.
2. Preview: `task 24-shutdown`. It checks node and volume health, lists the workloads it will scale to 0, and stops at the confirmation.
3. Shut down: `task 24-shutdown -- -e confirm_shutdown=yes`
4. Wait for the green LEDs to stop, then cut power.

If the shutdown fails part-way, ArgoCD may be left paused with workloads at 0: fix the cause and re-run, or `task 25-power-up` to restore the cluster.

## Power-up (human step)

1. Power the switch and the pis; all at once is fine, pi1–pi3's kubelets retry until pi0's API is up.
2. `task 25-power-up`. It waits for the nodes, uncordons them, unpauses ArgoCD, and returns once every Application is `Healthy` and every volume `healthy`.
3. `root-app` has no automated sync: if the task reports it `OutOfSync` (changes merged while the cluster was down), review and sync it from the ArgoCD UI.

`task 25-power-up` is also the way back after an unplanned outage; every step is a no-op when already done.
