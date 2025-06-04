import logging

from lib.create_action_definitions import create_action_definitions
from lib.disable_sensor import disable_sensor
from st2reactor.sensor.base import PollingSensor

# Configure Logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class SetupSensor(PollingSensor):
    def __init__(self, sensor_service, config=None, poll_interval=20):
        super(SetupSensor, self).__init__(sensor_service=sensor_service,
                                          config=config,
                                          poll_interval=poll_interval)

        self.pack_name = config.get("pack_name", "virtana_pack")
        self.sensor_name = self.__class__.__name__

    def setup(self):
        """Called when the sensor starts."""
        logger.info(f"Setup sensor '{self.sensor_name}' for '{self.pack_name}' is initialized.")

    def poll(self):
        """Runs every 20 seconds and calls create_action_definitions()."""
        success, response = create_action_definitions(self.config)

        if success:
            logger.info("Action definitions updated successfully.")
        else:
            logger.error(f"Failed to update action definitions: {response}")

        # Call disable_sensor using the class name as the sensor name
        disable_success, disable_message = disable_sensor(self.sensor_name, self.pack_name)

        if disable_success:
            logger.info(f"Sensor '{self.sensor_name}' disabled successfully.")
        else:
            logger.error(f"Failed to disable sensor '{self.sensor_name}': {disable_message}")

    def cleanup(self):
        """Called when the sensor stops."""
        logger.info("Cleaning up SetupSensor")

    def add_trigger(self, trigger):
        """Called when a trigger is added."""
        logger.info(f"Trigger added: {trigger}")

    def update_trigger(self, trigger):
        """Called when an existing trigger is updated."""
        logger.info(f"Trigger updated: {trigger}")

    def remove_trigger(self, trigger):
        """Called when a trigger is removed."""
        logger.info(f"Trigger removed: {trigger}")
