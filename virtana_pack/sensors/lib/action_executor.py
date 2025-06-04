import logging
import requests

from lib.auth_helper import AuthHelper
from lib.mongo_helper import MongoHelper
from lib.action_status_notifier import ActionStatusNotifier
from st2client.client import Client
from st2client.models import LiveAction

# Configure Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def process_queued_actions(config):
    """
    Main function to process queued actions.
    - Retrieves OAuth token.
    - Fetches queued actions from API.
    - Executes StackStorm actions.
    - Saves execution details to MongoDB.
    """
    logger.info("Starting queued action processing...")
    st2_client = Client()

    token = get_oauth_token(config)
    if not token:
        return False, {"error": "OAuth token retrieval failed"}

    actions_to_execute = fetch_queued_actions(config, token)
    if not actions_to_execute:
        logger.info("No queued actions found. Polling will continue.")
        return True, {"message": "No actions to process"}

    results, error_occurred = execute_actions(st2_client, config, actions_to_execute)

    return (False, results) if error_occurred else (True, results)


def get_oauth_token(config):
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


def fetch_queued_actions(config, token):
    """
    Fetch queued actions from the external API.
    """
    base_url = config.get("base_url")
    provider_id = config.get("provider_data", {}).get("providerId")

    if not base_url or not provider_id:
        logger.error("Missing required configurations: base_url or providerId.")
        return None

    request_url = f"{base_url}/api/actions/executions/queuedActions"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }
    query_params = {"providerId": provider_id}

    try:
        response = requests.get(request_url, headers=headers, params=query_params, verify=False, timeout=15)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        logger.error(f"Failed to fetch queued actions: {str(e)}")
        return None


def execute_actions(st2_client, config, actions_to_execute):
    """
    Iterates over queued actions, executes them, and saves results.
    """
    results = []
    error_occurred = False

    for request in actions_to_execute:
        action_execution_id = request.get("executionId")
        external_ref = request.get("externalUrl")
        action_params = request.get("actionParameters", [])

        if not external_ref:
            logger.error(f"Skipping action execution ID {action_execution_id}: Missing external ref.")
            error_occurred = True
            continue

        try:
            packname, actionname = external_ref.split('.')
        except ValueError:
            logger.error(f"Invalid external_ref format: {external_ref}")
            error_occurred = True
            continue

        param_dict = {param["key"]: param["value"] for param in action_params}

        logger.info(f"Executing StackStorm action: {packname}.{actionname} with params {param_dict}")

        execution_id, status, error = execute_stackstorm_action(st2_client, external_ref, param_dict)
        if execution_id:
            save_to_mongo(config, action_execution_id, execution_id, status)
            acknowledge(config, action_execution_id, "ACCEPTED")
            results.append({"action_execution_id": action_execution_id, "execution_id": execution_id, "status": status})

        else:
            error_occurred = True
            logger.info(
                f"Error occurred while executing StackStorm action: {packname}.{actionname} with params {param_dict}")
            result = {"result": str(error)}
            acknowledgeWithResult(config, action_execution_id, "FAILED", result)

    return results, error_occurred


def execute_stackstorm_action(st2_client, action_ref, parameters):
    """
    Executes a StackStorm action and returns execution ID & status.
    """
    try:
        live_action = LiveAction(action=action_ref, parameters=parameters)
        execution = st2_client.executions.create(live_action)
        logger.info(f"Executed StackStorm action: {action_ref}, Execution ID: {execution.id}")
        return execution.id, execution.status, None
    except Exception as e:
        logger.error(f"Failed to execute action {action_ref}: {str(e)}")
        return None, None, e


def save_to_mongo(config, action_execution_id, execution_id, status):
    """
    Saves execution details to MongoDB.
    """
    try:
        mongo_helper = MongoHelper(config)
        mongo_helper.save_execution(action_execution_id, execution_id, status)
        logger.info(f"Saved execution {execution_id} to MongoDB.")
    except Exception as e:
        logger.error(f"Failed to save execution to MongoDB: {str(e)}")


def acknowledge(config, action_execution_ids, status):
    """
    Acknowledge one or more action executions to Cloud.

    :param status: The acknowledgement status to send to Cloud.
    :param config: StackStorm configuration
    :param action_execution_ids: Single or list of action_execution_ids to acknowledge
    """
    try:
        action_status_notifier = ActionStatusNotifier(config)

        # Ensure it's a list to handle bulk processing
        if not isinstance(action_execution_ids, list):
            action_execution_ids = [action_execution_ids]

        action_status_notifier.acknowledge_execution_update(action_execution_ids, status)
        logger.info(f"Acknowledged action_execution_ids {action_execution_ids} to Cloud.")
    except Exception as e:
        logger.error(f"Failed to acknowledge action execution(s) to Cloud: {str(e)}")


def acknowledgeWithResult(config, action_execution_ids, status, result):
    """
    Acknowledge one or more action executions to Cloud.

    :param status: The acknowledgement status to send to Cloud.
    :param config: StackStorm configuration
    :param action_execution_ids: Single or list of action_execution_ids to acknowledge
    """
    try:
        action_status_notifier = ActionStatusNotifier(config)

        # Ensure it's a list to handle bulk processing
        if not isinstance(action_execution_ids, list):
            action_execution_ids = [action_execution_ids]

        action_status_notifier.acknowledge_execution_update_with_result(action_execution_ids, status, result)
        logger.info(f"Acknowledged action_execution_ids {action_execution_ids} to Cloud.")
    except Exception as e:
        logger.error(f"Failed to acknowledge action execution(s) to Cloud: {str(e)}")
