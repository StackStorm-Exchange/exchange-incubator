import logging
from st2reactor.sensor.base import PollingSensor
from lib.update_and_cleanup_executions import update_and_cleanup_executions

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class ActionStatusPolling(PollingSensor):
    def __init__(self, sensor_service, config=None, poll_interval=30):
        super(ActionStatusPolling, self).__init__(sensor_service=sensor_service,
                                                     config=config,
                                                     poll_interval=poll_interval)
        self.pack_name = config.get("pack_name", "virtana_pack")
        self.sensor_name = self.__class__.__name__

    def setup(self):
        """Called when the sensor starts."""
        logger.info(f"Sensor '{self.sensor_name}' for '{self.pack_name}' is initialized.")

    def poll(self):
        """Runs at defined intervals and calls process_queued_actions()."""
        logger.info("Polling for queued actions statuses...")
        success, results = update_and_cleanup_executions(self.config)

        if success:
            logger.info(f"Processed queued actions successfully: {results}")
        else:
            logger.error(f"Failed to process queued actions: {results}")

    def cleanup(self):
        """Called when the sensor stops."""
        logger.info("Cleaning up ActionStatusPolling")

    def add_trigger(self, trigger):
        """Called when a trigger is added."""
        logger.info(f"Trigger added: {trigger}")

    def update_trigger(self, trigger):
        """Called when an existing trigger is updated."""
        logger.info(f"Trigger updated: {trigger}")

    def remove_trigger(self, trigger):
        """Called when a trigger is removed."""
        logger.info(f"Trigger removed: {trigger}")
