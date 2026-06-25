import requests
from st2common.runners.base_action import Action


class GetIncident(Action):
    def run(self, incident_id):
        api_url = self.config.get("api_url", "https://flowtriq.com").rstrip("/")
        api_key = self.config.get("api_key")

        if not api_key:
            raise ValueError("api_key is required in the pack configuration")

        url = "{}/api/v1/incidents/{}".format(api_url, incident_id)
        headers = {
            "Authorization": "Bearer {}".format(api_key),
            "Accept": "application/json",
        }

        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()

        return (True, response.json())
