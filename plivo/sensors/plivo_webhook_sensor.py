import base64
import hashlib
import hmac

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from st2reactor.sensor.base import Sensor

INBOUND_SMS_TRIGGER = "plivo.inbound_sms"
INBOUND_CALL_TRIGGER = "plivo.inbound_call"

DEFAULT_HOST = "0.0.0.0"
DEFAULT_PORT = 5000
DEFAULT_PATH = "/plivo/inbound"
DEFAULT_ANSWER_XML = (
    "<Response><Speak>Thank you for calling. "
    "Your call is being handled by StackStorm.</Speak></Response>"
)
SIGNATURE_HEADERS = ("X-Plivo-Signature-Ma-V3", "X-Plivo-Signature-V3")
NONCE_HEADER = "X-Plivo-Signature-V3-Nonce"


def compute_signature(auth_token, url, params, nonce):
    if params:
        joined = "".join("%s%s" % (key, params[key]) for key in sorted(params))
        base = url + "?" + joined + "." + nonce
    else:
        base = url + "." + nonce
    digest = hmac.new(
        auth_token.encode("utf-8"), base.encode("utf-8"), hashlib.sha256
    ).digest()
    return base64.b64encode(digest).decode("utf-8")


def is_signature_valid(auth_token, url, params, nonce, signature):
    if not signature or not nonce:
        return False
    expected = compute_signature(auth_token, url, params, nonce)
    return hmac.compare_digest(expected, signature)


def flatten_params(raw):
    return {key: values[0] for key, values in raw.items() if values}


def classify(params):
    if "MessageUUID" in params or "Text" in params:
        return INBOUND_SMS_TRIGGER
    if "CallUUID" in params:
        return INBOUND_CALL_TRIGGER
    return None


def make_handler(sensor):
    class PlivoWebhookHandler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            sensor.logger.debug("plivo webhook: " + fmt % args)

        def _reply(self, status, body, content_type="text/plain"):
            encoded = body.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(encoded)))
            self.end_headers()
            self.wfile.write(encoded)

        def do_GET(self):
            self._reply(200, "plivo webhook sensor ok")

        def do_POST(self):
            if urlparse(self.path).path != sensor.path:
                self._reply(404, "not found")
                return

            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length).decode("utf-8") if length else ""
            params = flatten_params(parse_qs(body, keep_blank_values=True))

            if sensor.validate_signature:
                signature = None
                for header in SIGNATURE_HEADERS:
                    if self.headers.get(header):
                        signature = self.headers.get(header)
                        break
                nonce = self.headers.get(NONCE_HEADER)
                if not is_signature_valid(
                    sensor.auth_token, sensor.public_url, params, nonce, signature
                ):
                    sensor.logger.warning(
                        "Rejected Plivo webhook with invalid signature from %s"
                        % self.client_address[0]
                    )
                    self._reply(403, "invalid signature")
                    return

            trigger = classify(params)
            if trigger is None:
                self._reply(200, "ignored")
                return

            sensor.sensor_service.dispatch(trigger=trigger, payload=params)
            sensor.logger.info("Dispatched %s for %s" % (trigger, params.get("From")))

            if trigger == INBOUND_CALL_TRIGGER:
                self._reply(200, sensor.answer_xml, content_type="text/xml")
            else:
                self._reply(200, "<Response></Response>", content_type="text/xml")

    return PlivoWebhookHandler


class PlivoWebhookSensor(Sensor):
    def __init__(self, sensor_service, config=None):
        super(PlivoWebhookSensor, self).__init__(
            sensor_service=sensor_service, config=config
        )
        self.logger = None
        self.server = None
        self.host = None
        self.port = None
        self.path = None
        self.public_url = None
        self.auth_token = None
        self.validate_signature = True
        self.answer_xml = DEFAULT_ANSWER_XML

    def setup(self):
        self.logger = self.sensor_service.get_logger(name=self.__class__.__name__)
        self.host = self.config.get("webhook_host", DEFAULT_HOST)
        self.port = int(self.config.get("webhook_port", DEFAULT_PORT))
        self.path = self.config.get("webhook_path", DEFAULT_PATH)
        self.public_url = self.config.get("webhook_public_url")
        self.auth_token = self.config.get("auth_token")
        self.validate_signature = self.config.get("validate_signature", True)
        self.answer_xml = self.config.get("call_answer_xml", DEFAULT_ANSWER_XML)

        if self.validate_signature and not self.public_url:
            raise ValueError(
                "webhook_public_url is required when validate_signature is true; "
                "it must equal the exact URL configured on your Plivo number"
            )

    def run(self):
        self.server = ThreadingHTTPServer((self.host, self.port), make_handler(self))
        self.logger.info(
            "Plivo webhook sensor listening on %s:%s%s"
            % (self.host, self.port, self.path)
        )
        self.server.serve_forever()

    def cleanup(self):
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()

    def add_trigger(self, trigger):
        pass

    def update_trigger(self, trigger):
        pass

    def remove_trigger(self, trigger):
        pass
