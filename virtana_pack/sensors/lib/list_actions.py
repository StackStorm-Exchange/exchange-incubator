import json
import logging

from st2client.client import Client

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def list_actions(config, pack_name=None):
    """
    Fetches and filters StackStorm actions based on the given pack name and config filters.
    """
    logger.info("Starting list_actions execution.")

    client = Client()
    provider_id, package_filters, tag_filters = get_provider_details(config)

    packs_to_fetch = [pack_name] if pack_name else package_filters

    logger.info(f"Fetching actions for packs: {packs_to_fetch if packs_to_fetch else 'ALL PACKS'}")
    logger.info(f"Filtering actions with tags: {tag_filters if tag_filters else 'NO TAG FILTERING'}")

    try:
        filtered_actions = []

        if packs_to_fetch:
            for pack in packs_to_fetch:
                actions = fetch_actions(client, pack)
                filtered_actions.extend(filter_actions(actions, tag_filters))
        else:
            all_actions = fetch_actions(client)
            filtered_actions = filter_actions(all_actions, tag_filters)

        logger.info(f"Total filtered actions: {len(filtered_actions)}")
        response = format_action_response(filtered_actions, provider_id)

        result_json = json.dumps(response, indent=2)
        logger.info(f"Final Response: {result_json}")

        return response
    except Exception as e:
        logger.error(f"Unexpected error in list_actions: {str(e)}", exc_info=True)
        return {"error": "Failed to fetch actions", "details": str(e)}


def get_provider_details(config):
    """
    Extracts provider ID and filtering criteria from the configuration.
    """
    provider_data = config.get("provider_data", {})
    provider_id = provider_data.get("providerId", "")
    if not provider_id:
        logger.warning("Provider ID not found in config, defaulting to empty providerId.")

    filter_criteria = provider_data.get("actionsFilterCriteria", {})
    package_filters = _parse_csv(filter_criteria.get("packageName", ""))
    tag_filters = _parse_csv(filter_criteria.get("tagName", ""))

    return provider_id, package_filters, tag_filters


def fetch_actions(client, pack_name=None):
    """
    Fetches actions from StackStorm based on the provided pack name.
    """
    try:
        return client.actions.query(pack=pack_name) if pack_name else client.actions.query()
    except Exception as e:
        logger.error(f"StackStorm API error while fetching actions for pack '{pack_name}': {str(e)}")
        return []


def filter_actions(actions, tag_filters):
    """
    Filters actions based on the specified tag filters.
    """
    if not tag_filters:
        return actions  # No filtering needed

    return [
        action for action in actions
        if any(tag.get("name") in tag_filters for tag in action.tags)
    ]


def format_action_response(filtered_actions, provider_id):
    """
    Formats the filtered actions into a structured response.
    """
    action_defs = [
        {
            "type": action.name,
            "name": action.name,
            "description": action.description,
            "uid": action.uid,
            "enabled": action.enabled,
            "externalRef": action.ref,
            "parameters": [
                {
                    "key": param_key,
                    "type": param_details.get("type", "string"),
                    "value": param_details.get("value", ""),
                    "displayName": param_details.get("display_name", param_key),
                    "required": param_details.get("required", False),
                    "defaultValue": param_details.get("default", ""),
                    "description": param_details.get("description", "")
                }
                for param_key, param_details in action.parameters.items()
            ],
            "metadata": {
                "tags": [tag["name"] for tag in action.tags],
                "pack": action.pack,
                "runner_type": action.runner_type,
                "notify": action.notify
            }
        }
        for action in filtered_actions
    ]

    return {
        "id": provider_id,
        "providerName": provider_id,
        "providerType": "STACKSTORM",
        "actionDefs": action_defs,
        "isRemote": "true"
    }


def _parse_csv(value):
    """Helper function to split comma-separated values into a list."""
    return [v.strip() for v in value.split(",") if v.strip()]
