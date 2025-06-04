import logging
from lib.mongo_helper import MongoHelper
from lib.action_status_notifier import ActionStatusNotifier

# Configure Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")
logger = logging.getLogger(__name__)


def update_and_cleanup_executions(config):
    """
    Fetch execution records, send status updates, and remove completed executions from MongoDB.
    """
    mongo_helper = MongoHelper(config)
    status_notifier = ActionStatusNotifier(config)

    try:
        execution_records = mongo_helper.get_all_executions()
        if not execution_records:
            logger.info("No execution records found.")
            return True, "No executions to process."  # Changed False to True

        execution_ids = [record["execution_id"] for record in execution_records if "execution_id" in record]
        if not execution_ids:
            logger.info("No valid execution IDs found.")
            return True, "No valid execution IDs."  # Changed False to True

        logger.info(f"Updating statuses for {len(execution_ids)} executions...")
        success, completed_execution_ids = status_notifier.send_execution_update(execution_ids)

        if not success:
            logger.error(f"Failed to update execution statuses: {completed_execution_ids}")
            return False, completed_execution_ids

        if completed_execution_ids:
            deleted_count = mongo_helper.delete_executions_by_ids(completed_execution_ids)
            logger.info(f"Deleted {deleted_count} completed executions.")
        else:
            logger.info("No completed executions to delete.")
            return True, "No completed executions to delete."  # Ensure success when nothing to delete

        return True, "Execution processing completed."

    except Exception as e:
        logger.error(f"Error in execution processing: {str(e)}")
        return False, str(e)
