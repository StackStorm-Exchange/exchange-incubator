import json
from http.server import HTTPServer, BaseHTTPRequestHandler
import threading

from st2reactor.sensor.base import Sensor


class FlowtriqWebhookSensor(Sensor):
    """
    Sensor that starts a lightweight HTTP server to receive Flowtriq DDoS
    webhook alerts and dispatches them as StackStorm triggers.

    Configure the listen address and port via the pack config:
      sensor_host: 0.0.0.0
      sensor_port: 6900
    """

    TRIGGER_DETECTED = "flowtriq.incident.detected"
    TRIGGER_RESOLVED = "flowtriq.incident.resolved"

    def __init__(self, sensor_service, config=None):
        super(FlowtriqWebhookSensor, self).__init__(
            sensor_service=sensor_service, config=config
        )
        self._logger = self._sensor_service.get_logger(__name__)
        self._host = self._config.get("sensor_host", "0.0.0.0")
        self._port = int(self._config.get("sensor_port", 6900))
        self._server = None

    def setup(self):
        self._logger.info(
            "[FlowtriqWebhookSensor] Setting up on %s:%d", self._host, self._port
        )

    def run(self):
        sensor = self

        class _Handler(BaseHTTPRequestHandler):
            def do_POST(self):  # noqa: N802
                content_length = int(self.headers.get("Content-Length", 0))
                raw = self.rfile.read(content_length)

                try:
                    data = json.loads(raw)
                except (json.JSONDecodeError, ValueError):
                    self.send_response(400)
                    self.end_headers()
                    self.wfile.write(b'{"error": "invalid JSON"}')
                    return

                sensor._process_webhook(data)

                self.send_response(202)
                self.end_headers()
                self.wfile.write(b'{"status": "accepted"}')

            def log_message(self, fmt, *args):
                sensor._logger.debug(fmt, *args)

        self._server = HTTPServer((self._host, self._port), _Handler)
        self._logger.info(
            "[FlowtriqWebhookSensor] Listening on %s:%d", self._host, self._port
        )
        self._server.serve_forever()

    def cleanup(self):
        if self._server:
            self._server.shutdown()
            self._logger.info("[FlowtriqWebhookSensor] Server shut down")

    def add_trigger(self, trigger):
        pass

    def update_trigger(self, trigger):
        pass

    def remove_trigger(self, trigger):
        pass

    # ------------------------------------------------------------------ #

    def _process_webhook(self, data):
        """Parse a Flowtriq webhook payload and dispatch the right trigger."""
        source = data.get("source", "")
        if source != "flowtriq":
            self._logger.warning(
                "[FlowtriqWebhookSensor] Ignoring payload with source=%s", source
            )
            return

        event_type = data.get("event_type", "")
        incident = data.get("incident", {})
        node = data.get("node", {})

        payload = {
            "incident_id": incident.get("id"),
            "title": incident.get("title"),
            "severity": incident.get("severity"),
            "attack_family": incident.get("attack_family"),
            "peak_pps": incident.get("peak_pps"),
            "peak_bps": incident.get("peak_bps"),
            "source_ip_count": incident.get("source_ip_count"),
            "duration_seconds": incident.get("duration_seconds"),
            "status": incident.get("status"),
            "started_at": incident.get("started_at"),
            "resolved_at": incident.get("resolved_at"),
            "dashboard_url": incident.get("dashboard_url"),
            "description": incident.get("description"),
            "node_name": node.get("name"),
            "node_ip_address": node.get("ip_address"),
        }

        if event_type == "incident.resolved":
            trigger = self.TRIGGER_RESOLVED
        else:
            trigger = self.TRIGGER_DETECTED

        self._logger.info(
            "[FlowtriqWebhookSensor] Dispatching %s for incident %s",
            trigger,
            payload.get("incident_id"),
        )
        self._sensor_service.dispatch(trigger=trigger, payload=payload)
