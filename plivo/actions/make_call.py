import plivo

from st2common.runners.base_action import Action


class MakeCallAction(Action):
    def __init__(self, config):
        super(MakeCallAction, self).__init__(config=config)
        self.client = plivo.RestClient(
            auth_id=self.config["auth_id"], auth_token=self.config["auth_token"]
        )

    def run(
        self,
        from_number,
        to_number,
        answer_url,
        answer_method="POST",
        hangup_url=None,
        hangup_method="POST",
        ring_timeout=120,
    ):
        try:
            response = self.client.calls.create(
                from_=from_number,
                to_=to_number,
                answer_url=answer_url,
                answer_method=answer_method,
                hangup_url=hangup_url,
                hangup_method=hangup_method,
                ring_timeout=ring_timeout,
            )
        except Exception as e:
            error_msg = "Failed placing call to %s: %s" % (to_number, str(e))
            self.logger.error(error_msg)
            raise Exception(error_msg)

        request_uuid = getattr(response, "request_uuid", None)
        api_id = getattr(response, "api_id", None)
        self.logger.info("Call fired to %s, request_uuid=%s" % (to_number, request_uuid))
        return {
            "message": getattr(response, "message", None),
            "request_uuid": request_uuid,
            "api_id": api_id,
        }
