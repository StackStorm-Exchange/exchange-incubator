import requests
from st2common.runners.base_action import Action


class ListIncidents(Action):
    def run(self, status="all", limit=25):
        api_url = self.config.get("api_url", "https://flowtriq.com").rstrip("/")
        api_key = self.config.get("api_key")

        if not api_key:
            raise ValueError("api_key is required in the pack configuration")

        url = "{}/api/v1/incidents".format(api_url)
        headers = {
            "Authorization": "Bearer {}".format(api_key),
            "Accept": "application/json",
        }
        params = {"limit": limit}
        if status and status != "all":
            params["status"] = status

        response = requests.get(url, headers=headers, params=params, timeout=30)
        response.raise_for_status()

        return (True, response.json())
