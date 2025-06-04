from st2common.runners.base_action import Action

class EchoAlertAction(Action):
    def run(self, text):
        self.logger.info(f"Echo alert received: {text}")
        return text
