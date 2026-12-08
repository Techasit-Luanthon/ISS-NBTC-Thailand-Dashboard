import os

import requests


DEFAULT_SEVEN_G_SIM_URL = "http://127.0.0.1:8080"


def get_seven_g_sim_url():
    return os.getenv("SEVEN_G_SIM_URL", DEFAULT_SEVEN_G_SIM_URL).rstrip("/")


class SevenGSimulatorClient:
    def __init__(self, base_url=None, timeout=5):
        self.base_url = (base_url or get_seven_g_sim_url()).rstrip("/")
        self.timeout = timeout

    def create_cell(self, cell_id, config=None):
        response = requests.post(
            f"{self.base_url}/v1/cells",
            json={"cell_id": cell_id, "config": config or {}},
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()

    def attach_ue(self, cell_id, ue_id):
        response = requests.post(
            f"{self.base_url}/v1/cells/{cell_id}/attach",
            json={"ue_id": ue_id},
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()

    def status(self):
        response = requests.get(
            f"{self.base_url}/v1/status",
            timeout=self.timeout,
        )
        response.raise_for_status()
        return response.json()
