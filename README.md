# Managed AKS clusters plugin

This plugin allows to dynamically create, manage and scale AKS clusters in DSS.

Requires DSS 6.0 or above.

For more details, please see [the DSS reference documentation](https://doc.dataiku.com/dss/latest/containers/aks/index.html).

## DSS sandbox AppArmor profile

For clusters using Ubuntu 24.04 nodes, select **Install DSS sandbox AppArmor profile** under **Cluster nodes**. This option is off by default. It requires permission to deploy a privileged DaemonSet in `kube-system` and access to the pinned BusyBox and pause images in [the manifest](resource/apparmor-daemonset.yaml).

The plugin applies the DaemonSet when creating the cluster and adding a node pool. On each Linux node, including nodes added by autoscaling, a privileged init container mounts the host root read-only and the kernel security interface read-write. It uses the host's `apparmor_parser` to load `dss-gvisor`, then exits. Only an unprivileged pause container stays running.

The profile grants unprivileged user namespaces and otherwise uses AppArmor's unconfined mode. The node's `kernel.apparmor_restrict_unprivileged_userns` setting stays unchanged. Any workload allowed to select the profile can use it. Configure only the sandbox container to request it:

```yaml
securityContext:
  appArmorProfile:
    type: Localhost
    localhostProfile: dss-gvisor
```

Configure seccomp separately. The plugin waits for the DaemonSet rollout, but a sandbox scheduled on a newly autoscaled node may have to wait for the profile to load. To inspect the loader on each node, run `kubectl -n kube-system logs -l app=dss-apparmor -c load-profile --prefix`.

Clearing the checkbox stops future plugin deployments. It does not remove an existing DaemonSet or unload profiles already in the kernel.

## License
Copyright (C) 2019-2026 Dataiku

Licensed under the Apache License, version 2.0
