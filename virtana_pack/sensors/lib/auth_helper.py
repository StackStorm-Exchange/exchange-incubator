import requests


class AuthHelper:
    def __init__(self, config):

        self.client_id = config.get("client_id")
        self.client_secret = config.get("client_secret")

        # Construct API endpoint
        self.base_url = config.get('base_url')
        self.auth_url = "/authorization/oauth/token"
        self.request_url = f"{self.base_url}{self.auth_url}"

    def get_oauth_token(self):
        """Fetches a new OAuth token for each request"""
        params = {"override_token": "true"}

        payload = {
            "grant_type": "client_credentials",
            "client_id": self.client_id,
            "client_secret": self.client_secret
        }
        headers = {"Content-Type": "application/x-www-form-urlencoded"}

        try:
            response = requests.post(self.request_url, params=params, data=payload, headers=headers, verify=False, timeout=15)
            response.raise_for_status()
            data = response.json()

            return data.get("keycloak_access_token")

        except requests.exceptions.RequestException as e:
            raise Exception(f"OAuth token request failed: {str(e)}")
