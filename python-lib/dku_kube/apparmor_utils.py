import logging
import os

from .kubectl_command import KubeCommandException, run_with_timeout


def ensure_apparmor_daemonset(kube_config_path):
    """Load the sandbox profile on current and future Linux nodes."""
    manifest = os.path.join(os.environ["DKU_CUSTOM_RESOURCE_FOLDER"], "apparmor-daemonset.yaml")
    kubectl = ["kubectl", "--kubeconfig", kube_config_path, "-n", "kube-system"]
    logging.info("Applying the DSS sandbox AppArmor DaemonSet")
    try:
        run_with_timeout(kubectl + ["apply", "-f", manifest], timeout=30)
        run_with_timeout(kubectl + ["rollout", "status", "daemonset/dss-apparmor", "--timeout=180s"],
                         timeout=190)
    except KubeCommandException as e:
        raise RuntimeError("Failed to deploy the DSS sandbox AppArmor DaemonSet: %s" %
                           (e.err.strip() or e.out.strip())) from e
