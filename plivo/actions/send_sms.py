import plivo

from st2common.runners.base_action import Action


class SendSMSAction(Action):
    def __init__(self, config):
        super(SendSMSAction, self).__init__(config=config)
        self.client = plivo.RestClient(
            auth_id=self.config["auth_id"], auth_token=self.config["auth_token"]
        )

    def run(
        self, src, dst, text, url=None, method="POST", type="sms", log="true", media_urls=None
    ):
        try:
            response = self.client.messages.create(
                src=src,
                dst=dst,
                text=text,
                type_=type,
                url=url,
                method=method,
                log=log,
                media_urls=media_urls,
            )
        except Exception as e:
            error_msg = "Failed sending SMS to %s: %s" % (dst, str(e))
            self.logger.error(error_msg)
            raise Exception(error_msg)

        message_uuid = getattr(response, "message_uuid", None)
        api_id = getattr(response, "api_id", None)
        self.logger.info("SMS queued to %s, message_uuid=%s" % (dst, message_uuid))
        return {
            "message": getattr(response, "message", None),
            "message_uuid": message_uuid,
            "api_id": api_id,
        }
