import requests
import logging

from st2client.client import Client
from lib.auth_helper import AuthHelper
from lib.mongo_helper import MongoHelper
from datetime import datetime

# Configure Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


class ActionStatusNotifier:
    def __init__(self, config):
        self.config = config
        self.st2_client = Client()
        self.auth_helper = AuthHelper(config)
        self.mongo_helper = MongoHelper(config)
        self.base_url = config.get('base_url')
        self.update_url = f"{self.base_url}/api/actions/executions/status"

    def _get_auth_headers(self):
        token = self.auth_helper.get_oauth_token()
        if not token:
            logger.error("Failed to retrieve OAuth token.")
            return None
        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json"
        }

    def _send_request(self, payloads):
        try:
            headers = self._get_auth_headers()
            if not headers:
                return False, {"error": "OAuth token retrieval failed"}

            if not isinstance(payloads, list):
                payloads = [payloads]  # Ensure payloads is a list for bulk processing

            response = requests.post(self.update_url, json=payloads, headers=headers, verify=False, timeout=15)
            response.raise_for_status()

            logger.info(f"Request sent successfully: {response.json()}")
            return True, response.json()

        except requests.exceptions.RequestException as req_err:
            logger.error(f"Request error: {str(req_err)}")
            return False, str(req_err)

        except Exception as e:
            logger.error(f"Unexpected error: {str(e)}")
            return False, str(e)

    def send_execution_update(self, execution_ids):
        if not isinstance(execution_ids, list):
            execution_ids = [execution_ids]

        payloads = []
        completed_statuses = {"SUCCEEDED", "FAILED", "CANCELED"}  # StackStorm completed statuses
        completed_execution_ids = []  # To store completed execution IDs
        for execution_id in execution_ids:
            record = self.mongo_helper.find_execution_by_id(execution_id)
            if not record:
                logger.error(f"No matching record found for execution_id: {execution_id}")
                continue

            action_execution_id = record.get("action_execution_id", "Unknown")
            execution = self.st2_client.executions.get_by_id(execution_id)
            if not execution:
                logger.error(f"No execution details found for execution_id: {execution_id}")
                continue

            # Check if execution is in a completed state
            if execution.status.upper() in completed_statuses:
                completed_execution_ids.append(execution_id)

            payloads.append({
                "action_execution_id": action_execution_id,
                "external_execution_id": execution_id,
                "status": execution.status,
                "end_timestamp": getattr(execution, "end_timestamp", "No end_timestamp available"),
                "log": getattr(execution, "log", "No log available"),
                "result": getattr(execution, "result", "No result available")
            })
        if payloads:
            success, _ = self._send_request(payloads)
            return success, completed_execution_ids
        else:
            logger.warning("[WARNING] No valid executions found for update.")
            return False, []

    def acknowledge_execution_update(self, action_execution_ids, status):
        if not isinstance(action_execution_ids, list):
            action_execution_ids = [action_execution_ids]

        payloads = [{"action_execution_id": aid, "status": status} for aid in action_execution_ids]
        return self._send_request(payloads)

    def acknowledge_execution_update_with_result(self, action_execution_ids, status, result):
        """
        Acknowledges the update of action executions with status, result, and end timestamp.

        :param action_execution_ids: A single ID or list of action execution IDs.
        :param status: The status of the execution (e.g., "succeeded", "failed").
        :param result: A result object, typically a dict with execution outcome or error.
        """
        if not isinstance(action_execution_ids, list):
            action_execution_ids = [action_execution_ids]

        # StackStorm-style ISO 8601 timestamp with milliseconds and UTC 'Z'
        end_timestamp = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"

        payloads = [
            {
                "action_execution_id": action_id,
                "status": status,
                "result": result,
                "end_timestamp": end_timestamp
            }
            for action_id in action_execution_ids
        ]

        return self._send_request(payloads)