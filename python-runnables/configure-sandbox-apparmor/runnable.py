import dataiku
from dataiku.runnables import Runnable

from dku_kube.apparmor_utils import ensure_apparmor_daemonset, remove_apparmor_daemonset


class MyRunnable(Runnable):
    def __init__(self, project_key, config, plugin_config):
        self.config = config

    def get_progress_target(self):
        return None

    def run(self, progress_callback):
        settings = dataiku.api_client().get_cluster(self.config["clusterId"]).get_settings()
        cluster = settings.get_raw()
        if cluster.get("state") != "RUNNING" or not cluster.get("type", "").startswith("pycluster_aks-clusters_"):
            raise ValueError("Select a running AKS cluster.")
        cluster_data = settings.get_plugin_data()
        if not cluster_data or not cluster_data.get("kube_config_path"):
            raise ValueError("No kubeconfig available for this cluster.")

        action = self.config.get("action")
        if action == "enable":
            ensure_apparmor_daemonset(cluster_data["kube_config_path"])
            return "Enabled the DSS sandbox AppArmor profile on this cluster."
        if action == "disable":
            if not remove_apparmor_daemonset(cluster_data["kube_config_path"]):
                return "The DSS sandbox AppArmor DaemonSet is already absent."
            return "Disabled the DSS sandbox AppArmor profile on this cluster."
        raise ValueError("Select Enable or Disable.")
