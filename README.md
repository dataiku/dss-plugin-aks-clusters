# Managed AKS clusters plugin

This plugin allows to dynamically create, manage and scale AKS clusters in DSS.

Requires DSS 6.0 or above.

For more details, please see [the DSS reference documentation](https://doc.dataiku.com/dss/latest/containers/aks/index.html).

## DSS sandbox AppArmor profile

For Ubuntu 24.04 nodes, select **Install DSS sandbox AppArmor profile at cluster creation** under **Cluster nodes** to enable the profile by default on each new cluster. The checkbox is off by default.

On a running cluster, open **Actions → Configure sandbox AppArmor profile** and select **Enable** or **Disable**. This requires DSS cluster use and update permissions. The action changes the running cluster only. Adding or resizing node pools preserves this choice. Recreating the cluster uses the checkbox again.

Before disabling, pause new sandbox submissions and wait for existing sandboxes to finish. The action checks for active pods requesting `dss-gvisor`, rolls out an unload command to the nodes, then deletes the DaemonSet. If cleanup fails, resolve the error and rerun **Disable**. Deleting the DaemonSet manually can leave the profile loaded.

The cluster credentials must allow managing a privileged DaemonSet in `kube-system` and listing pods across namespaces for the disable check. Nodes need access to the pinned BusyBox and pause images in [the manifest](resource/apparmor-daemonset.yaml). On each Linux node, including nodes added by autoscaling, a privileged init container mounts the host root read-only and the kernel security interface read-write. It uses the host's `apparmor_parser` to load `dss-gvisor`, then exits. Only an unprivileged pause container stays running.

The profile grants unprivileged user namespaces and otherwise uses AppArmor's unconfined mode. The node's `kernel.apparmor_restrict_unprivileged_userns` setting stays unchanged. Any workload allowed to select the profile can use it. Configure only the sandbox container to request it:

```yaml
securityContext:
  appArmorProfile:
    type: Localhost
    localhostProfile: dss-gvisor
```

Configure seccomp separately. The plugin waits for the DaemonSet rollout, but a sandbox scheduled on a newly autoscaled node may have to wait for the profile to load. To inspect the loader on each node, run `kubectl -n kube-system logs -l app=dss-apparmor -c load-profile --prefix`.

## License
Copyright (C) 2019-2026 Dataiku

Licensed under the Apache License, version 2.0
