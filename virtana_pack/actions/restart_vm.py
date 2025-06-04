import ansible_runner
from st2common.runners.base_action import Action


class RestartVMAction(Action):
    def run(self, vcenter_hostname, vm_name):
        try:
            # Validate both parameters are provided as strings
            if not vcenter_hostname or not isinstance(vcenter_hostname, str):
                raise ValueError("vcenter_hostname must be a non-empty string.")

            if not vm_name or not isinstance(vm_name, str):
                raise ValueError("vm_name must be a non-empty string.")

            # Retrieve credentials from stackstorm datastore
            vcenter_username = self.action_service.get_value('vcenter.username', decrypt=True, local=False)
            vcenter_password = self.action_service.get_value('vcenter.password', decrypt=True, local=False)

            if not vcenter_username or not vcenter_password:
                raise Exception("vCenter credentials are missing in the datastore.")

            # Prepare the extra variables for the Ansible playbook
            extra_vars = {
                "vcenter_hostname": vcenter_hostname,
                "vcenter_username": vcenter_username,
                "vcenter_password": vcenter_password,
                "vm_name": vm_name,
                "validate_certs": False
            }

            # Path to the Ansible playbook
            playbook_path = '/opt/stackstorm/packs/virtana_pack/ansible/restart_vm.yml'

            # Run the Ansible playbook using the provided credentials and parameters
            runner = ansible_runner.run(
                private_data_dir='.',
                playbook=playbook_path,
                extravars=extra_vars
            )

            # Check the result of the playbook execution
            if runner.status == "failed":
                raise Exception(f"Ansible playbook failed with status: {runner.status}")

            # Return the result of the operation
            return {
                "status": "VM restarted successfully",
                "vm_name": vm_name,
                "vcenter": vcenter_hostname,
                "ansible_result": runner.stats
            }

        except Exception as e:
            # Raise exception
            raise
