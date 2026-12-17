import json
import logging
import os
import subprocess

import yaml


DAEMONSET = "daemonset/dss-apparmor"


def _kubectl(kube_config_path, args, stdin=None, timeout=30):
    cmd = ["kubectl", "--kubeconfig", kube_config_path] + args
    result = subprocess.run(cmd, input=stdin, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            universal_newlines=True, timeout=timeout)
    if result.returncode:
        raise RuntimeError("Sandbox AppArmor configuration failed: %s" %
                           (result.stderr.strip() or result.stdout.strip()))
    return result.stdout


def _rollout(kube_config_path, action):
    manifest = os.path.join(os.environ["DKU_CUSTOM_RESOURCE_FOLDER"], "apparmor-daemonset.yaml")
    with open(manifest) as f:
        daemonset = yaml.safe_load(f)

    # Changing the pod template reruns the init container on every node, including
    # when disabling a cluster that still has the original install-only manifest.
    loader = daemonset["spec"]["template"]["spec"]["initContainers"][0]
    loader["env"] = [{"name": "PROFILE_ACTION", "value": action}]
    logging.info("Rolling out DSS sandbox AppArmor action: %s", action)
    _kubectl(kube_config_path, ["apply", "-f", "-"], stdin=json.dumps(daemonset))
    _kubectl(kube_config_path, ["-n", "kube-system", "rollout", "status", DAEMONSET, "--timeout=180s"],
             timeout=190)


def ensure_apparmor_daemonset(kube_config_path):
    """Load the sandbox profile on current and future Linux nodes."""
    _rollout(kube_config_path, "enable")


def remove_apparmor_daemonset(kube_config_path):
    """Unload the profile before deleting the DaemonSet. Leave failed rollouts retryable."""
    existing = _kubectl(kube_config_path, ["-n", "kube-system", "get", DAEMONSET, "--ignore-not-found", "-o", "name"])
    if not existing.strip():
        return False

    # Check pod and container security contexts, including init and ephemeral containers.
    profiles = _kubectl(kube_config_path, [
        "get", "pods", "--all-namespaces", "--field-selector=status.phase!=Succeeded,status.phase!=Failed",
        "-o", "jsonpath={.items[*].spec..appArmorProfile.localhostProfile}",
    ])
    if "dss-gvisor" in profiles.split():
        raise RuntimeError("Pods still request dss-gvisor. Stop sandbox submissions and wait for them to finish.")

    _rollout(kube_config_path, "disable")
    _kubectl(kube_config_path, ["-n", "kube-system", "delete", DAEMONSET, "--wait=true", "--timeout=180s"],
             timeout=190)
    return True
