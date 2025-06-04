import logging
import requests

from lib.auth_helper import AuthHelper
from lib.list_actions import list_actions

# Configure Loggingx
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def create_action_definitions(config):
    """
    Main function to create action definitions.
    """

    logger.info("Starting create action definitions execution")

    base_url = config.get("base_url")
    if not base_url:
        logger.error("Base URL is missing in configuration.")
        return False, {"error": "Base URL not found in configuration"}

    request_url = f"{base_url}/api/actions/providers"
    logger.info(f"Request URL: {request_url}")

    # Fetch action definitions
    action_definitions = _fetch_action_definitions(config)
    if action_definitions is None:
        return False, {"error": "Failed to fetch action definitions"}

    # Retrieve OAuth token
    token = _get_auth_token(config)
    if token is None:
        return False, {"error": "OAuth token retrieval failed"}

    # Send request
    response = _send_request(request_url, action_definitions, token)

    return True, response if isinstance(response, dict) else {"response": response}


def _fetch_action_definitions(config):
    """
    Fetch action definitions using the list_actions function.
    """
    try:
        actions_response = list_actions(config)
        if not actions_response:
            logger.error("Failed to fetch action definitions.")
            return None
        return actions_response
    except Exception as e:
        logger.error("Error fetching action definitions.", exc_info=True)
        return None


def _get_auth_token(config):
    """
    Retrieve OAuth token using AuthHelper.
    """
    try:
        auth_helper = AuthHelper(config)
        token = auth_helper.get_oauth_token()
        if not token:
            logger.error("OAuth token retrieval failed.")
            return None
        logger.debug(f"Retrieved OAuth token: {token[:30]}... (truncated for security)")
        return token
    except Exception as e:
        logger.error("Error retrieving OAuth token.", exc_info=True)
        return None


def _send_request(url, data, token):
    """
    Send a PUT request to the API endpoint.
    """
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    try:
        response = requests.put(url, json=data, headers=headers, verify=False, timeout=15)
        response.raise_for_status()
        logger.info("Request successful.")

        if "application/json" in response.headers.get("Content-Type", ""):
            return response.json()
        return response.text
    except requests.exceptions.RequestException as e:
        logger.error(f"Request failed: {str(e)}", exc_info=True)
        return {"error": str(e)}
