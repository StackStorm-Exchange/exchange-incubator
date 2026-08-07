import plivo

from st2common.runners.base_action import Action


class LookupNumberAction(Action):
    def __init__(self, config):
        super(LookupNumberAction, self).__init__(config=config)
        self.client = plivo.RestClient(
            auth_id=self.config["auth_id"], auth_token=self.config["auth_token"]
        )

    def run(self, number, type="carrier"):
        try:
            response = self.client.lookup.get(number, type)
        except Exception as e:
            error_msg = "Failed looking up %s: %s" % (number, str(e))
            self.logger.error(error_msg)
            raise Exception(error_msg)

        result = {
            "phone_number": getattr(response, "phone_number", None),
            "country": getattr(response, "country", None),
            "format": getattr(response, "format", None),
            "carrier": getattr(response, "carrier", None),
            "resource_uri": getattr(response, "resource_uri", None),
            "api_id": getattr(response, "api_id", None),
        }
        self.logger.info("Lookup succeeded for %s" % number)
        return result
