from __future__ import annotations

from .base import MCPConnector


class KubeClient(MCPConnector):
    def get_release_state(self, service: str, env: str, timeout_s: int = 10):
        return self.call("kube.get_release_state", {"service": service, "env": env}, timeout_s=timeout_s)
