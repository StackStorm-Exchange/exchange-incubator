import logging
from st2client.client import Client

# Configure Logger
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def disable_sensor(sensor_name, pack_name):
    """
    Disables the given sensor inside StackStorm using the Client.

    :param sensor_name: Name of the sensor to disable.
    :param pack_name: Pack name where the sensor belongs.
    :return: Tuple (success: bool, message: str)
    """
    logger.info(f"Received request to disable sensor '{sensor_name}' in pack '{pack_name}'.")

    try:
        client = Client()
        sensors = client.sensors.query(pack=pack_name, name=sensor_name)

        if not sensors:
            logger.warning(f"Sensor '{sensor_name}' not found in pack '{pack_name}'.")
            return False, f"Sensor '{sensor_name}' not found."

        sensor = sensors[0]
        if not sensor.enabled:
            logger.info(f"Sensor '{sensor_name}' is already disabled.")
            return True, f"Sensor '{sensor_name}' is already disabled."

        sensor.enabled = False
        client.sensors.update(sensor)
        logger.info(f"Sensor '{sensor_name}' disabled successfully.")
        return True, f"Sensor '{sensor_name}' disabled successfully."

    except Exception as e:
        logger.error(f"Unexpected error while disabling sensor '{sensor_name}': {str(e)}", exc_info=True)
        return False, f"Unexpected error: {str(e)}"
