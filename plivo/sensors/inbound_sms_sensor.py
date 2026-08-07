import plivo

from st2reactor.sensor.base import PollingSensor

TRIGGER_REF = "plivo.inbound_sms"
SEEN_KEY = "plivo.inbound_sms.seen_uuids"
LIST_LIMIT = 20
MAX_SEEN = 200


class InboundSMSSensor(PollingSensor):
    def __init__(self, sensor_service, config=None, poll_interval=60):
        super(InboundSMSSensor, self).__init__(
            sensor_service=sensor_service,
            config=config,
            poll_interval=poll_interval,
        )
        self.client = None
        self.logger = None

    def setup(self):
        self.logger = self.sensor_service.get_logger(name=self.__class__.__name__)
        self.client = plivo.RestClient(
            auth_id=self.config["auth_id"], auth_token=self.config["auth_token"]
        )

    def poll(self):
        seen = self._load_seen()
        try:
            messages = self.client.messages.list(limit=LIST_LIMIT)
        except Exception as e:
            self.logger.error("Failed listing Plivo messages: %s" % str(e))
            return

        new_seen = list(seen)
        for message in messages:
            direction = getattr(message, "message_direction", None)
            if direction != "inbound":
                continue

            message_uuid = getattr(message, "message_uuid", None)
            if not message_uuid or message_uuid in seen:
                continue

            payload = {
                "message_uuid": message_uuid,
                "from_number": getattr(message, "from_number", None),
                "to_number": getattr(message, "to_number", None),
                "message_state": getattr(message, "message_state", None),
                "message_type": getattr(message, "message_type", None),
                "message_time": getattr(message, "message_time", None),
            }
            self.sensor_service.dispatch(trigger=TRIGGER_REF, payload=payload)
            new_seen.append(message_uuid)

        self._save_seen(new_seen)

    def cleanup(self):
        pass

    def add_trigger(self, trigger):
        pass

    def update_trigger(self, trigger):
        pass

    def remove_trigger(self, trigger):
        pass

    def _load_seen(self):
        raw = self.sensor_service.get_value(name=SEEN_KEY, local=False)
        if not raw:
            return []
        return [item for item in raw.split(",") if item]

    def _save_seen(self, seen):
        trimmed = seen[-MAX_SEEN:]
        self.sensor_service.set_value(
            name=SEEN_KEY, value=",".join(trimmed), local=False
        )
