
import argparse
import boto3
import yaml
import time
import sys
from collections import deque

class StackPilot:
    """A tool for deploying and managing multi-tier AWS infrastructure using CloudFormation.

    StackPilot simplifies CloudFormation operations by allowing users to define their
    infrastructure in a simple YAML configuration file, supporting dependencies
    between stacks and dynamic parameter resolution.
    """

    def __init__(self, config_path):
        """Initializes the StackPilot with a given configuration file.

        Args:
            config_path (str): Path to the YAML configuration file.
        """
        self.config_path = config_path
        self.config = self._load_config()
        self.project_name = self.config.get('project_name', 'StackPilotProject')
        self.aws_region = self.config.get('aws_region')

        if not self.aws_region:
            raise ValueError("AWS region must be specified in the configuration file.")

        self.cf_client = boto3.client('cloudformation', region_name=self.aws_region)
        self.deployed_stacks_outputs = {}

    def _load_config(self):
        """Loads and parses the YAML configuration file.

        Returns:
            dict: Parsed YAML configuration.

        Raises:
            FileNotFoundError: If the configuration file does not exist.
            yaml.YAMLError: If the configuration file is malformed.
        """
        try:
            with open(self.config_path, 'r') as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            print(f"Error: Configuration file not found at {self.config_path}")
            sys.exit(1)
        except yaml.YAMLError as e:
            print(f"Error parsing YAML configuration file: {e}")
            sys.exit(1)

    def _resolve_parameters(self, stack_params):
        """Resolves CloudFormation parameters, including cross-stack references.

        Args:
            stack_params (dict): Dictionary of parameters from the YAML config.

        Returns:
            list: List of dictionaries formatted for Boto3 CloudFormation parameters.
        """
        resolved = []
        for key, value in stack_params.items():
            if isinstance(value, str) and value.startswith('!GetAtt '):
                parts = value.replace('!GetAtt ', '').split('.')
                if len(parts) != 3:
                    raise ValueError(f"Invalid !GetAtt format for {key}: {value}. Expected !GetAtt <stack_name>.Outputs.<output_name>")
                
                ref_stack_name = parts[0]
                output_name = parts[2]

                if ref_stack_name not in self.deployed_stacks_outputs:
                    # Attempt to fetch output from already deployed stacks or existing stacks
                    try:
                        response = self.cf_client.describe_stacks(StackName=ref_stack_name)
                        outputs = {o['OutputKey']: o['OutputValue'] for o in response['Stacks'][0].get('Outputs', [])}
                        self.deployed_stacks_outputs[ref_stack_name] = outputs
                    except self.cf_client.exceptions.ClientError as e:
                        if 'does not exist' in str(e):
                            raise ValueError(f"Dependency stack '{ref_stack_name}' not found or not yet deployed for parameter '{key}'.")
                        else:
                            raise e

                if output_name not in self.deployed_stacks_outputs.get(ref_stack_name, {}):
                    raise ValueError(f"Output '{output_name}' not found in stack '{ref_stack_name}' for parameter '{key}'.")
                
                resolved_value = self.deployed_stacks_outputs[ref_stack_name][output_name]
                resolved.append({'ParameterKey': key, 'ParameterValue': resolved_value})
            else:
                resolved.append({'ParameterKey': key, 'ParameterValue': str(value)})
        return resolved

    def _get_stack_template_body(self, template_path):
        """Reads the CloudFormation template body from a file.

        Args:
            template_path (str): Path to the CloudFormation template file.

        Returns:
            str: Content of the template file.

        Raises:
            FileNotFoundError: If the template file does not exist.
        """
        try:
            with open(template_path, 'r') as f:
                return f.read()
        except FileNotFoundError:
            print(f"Error: CloudFormation template not found at {template_path}")
            sys.exit(1)

    def _wait_for_stack_completion(self, stack_name, desired_status_prefix):
        """Waits for a CloudFormation stack to reach a desired completion status.

        Args:
            stack_name (str): The name of the CloudFormation stack.
            desired_status_prefix (str): The prefix of the desired status (e.g., 'CREATE_COMPLETE', 'UPDATE_COMPLETE').

        Returns:
            bool: True if the stack reached the desired status, False otherwise.
        """
        print(f"Waiting for stack '{stack_name}' to reach {desired_status_prefix}...")
        waiter = self.cf_client.get_waiter(f'stack_{desired_status_prefix.lower().replace("_complete", "_complete")}')
        try:
            waiter.wait(
                StackName=stack_name,
                WaiterConfig={
                    'Delay': 10,
                    'MaxAttempts': 120  # 120 attempts * 10 seconds delay = 20 minutes timeout
                }
            )
            print(f"Stack '{stack_name}' {desired_status_prefix} successfully.")
            return True
        except self.cf_client.exceptions.WaiterError as e:
            print(f"Error waiting for stack '{stack_name}' to complete: {e}")
            return False
        except self.cf_client.exceptions.ClientError as e:
            print(f"AWS Client Error for stack '{stack_name}': {e}")
            return False

    def _get_stack_status(self, stack_name):
        """Retrieves the current status of a CloudFormation stack.

        Args:
            stack_name (str): The name of the CloudFormation stack.

        Returns:
            str: The stack status (e.g., 'CREATE_COMPLETE', 'ROLLBACK_COMPLETE'), or None if not found.
        """
        try:
            response = self.cf_client.describe_stacks(StackName=stack_name)
            return response['Stacks'][0]['StackStatus']
        except self.cf_client.exceptions.ClientError as e:
            if 'does not exist' in str(e):
                return None
            raise e

    def _get_stack_outputs(self, stack_name):
        """Retrieves outputs from a CloudFormation stack.

        Args:
            stack_name (str): The name of the CloudFormation stack.

        Returns:
            dict: A dictionary of stack outputs, or an empty dictionary if no outputs or stack not found.
        """
        try:
            response = self.cf_client.describe_stacks(StackName=stack_name)
            return {output['OutputKey']: output['OutputValue'] for output in response['Stacks'][0].get('Outputs', [])}
        except self.cf_client.exceptions.ClientError as e:
            if 'does not exist' in str(e):
                return {}
            raise e

    def _build_dependency_graph(self):
        """Builds a dependency graph for the stacks and performs topological sort.

        Returns:
            list: A list of stack configurations in deployment order.

        Raises:
            ValueError: If a circular dependency is detected.
        """
        graph = {stack['name']: [] for stack in self.config['stacks']}
        in_degree = {stack['name']: 0 for stack in self.config['stacks']}
        stack_map = {stack['name']: stack for stack in self.config['stacks']}

        for stack in self.config['stacks']:
            for dep in stack.get('dependencies', []):
                if dep not in graph:
                    raise ValueError(f"Dependency '{dep}' for stack '{stack['name']}' not found in stack definitions.")
                graph[dep].append(stack['name'])
                in_degree[stack['name']] += 1

        queue = deque([stack_name for stack_name, degree in in_degree.items() if degree == 0])
        deployment_order = []

        while queue:
            current_stack_name = queue.popleft()
            deployment_order.append(stack_map[current_stack_name])

            for neighbor in graph[current_stack_name]:
                in_degree[neighbor] -= 1
                if in_degree[neighbor] == 0:
                    queue.append(neighbor)

        if len(deployment_order) != len(self.config['stacks']):
            raise ValueError("Circular dependency detected in stack configurations.")

        return deployment_order

    def deploy_stacks(self):
        """Deploys all stacks defined in the configuration file in the correct order.

        This method handles creation and updates of CloudFormation stacks,
        resolving cross-stack parameters and waiting for completion.
        """
        print(f"\n--- Deploying project '{self.project_name}' in region '{self.aws_region}' ---")
        try:
            deployment_order = self._build_dependency_graph()
        except ValueError as e:
            print(f"Error: {e}")
            sys.exit(1)

        for stack_config in deployment_order:
            stack_name = stack_config['name']
            template_path = stack_config['template_path']
            parameters = stack_config.get('parameters', {})
            tags = stack_config.get('tags', {})

            print(f"\nProcessing stack: {stack_name}")

            try:
                template_body = self._get_stack_template_body(template_path)
                resolved_parameters = self._resolve_parameters(parameters)
                cf_tags = [{'Key': k, 'Value': v} for k, v in tags.items()]
                cf_tags.append({'Key': 'StackPilotProject', 'Value': self.project_name})

                current_status = self._get_stack_status(stack_name)

                if current_status is None:
                    print(f"Creating stack '{stack_name}'...")
                    self.cf_client.create_stack(
                        StackName=stack_name,
                        TemplateBody=template_body,
                        Parameters=resolved_parameters,
                        Capabilities=['CAPABILITY_IAM', 'CAPABILITY_NAMED_IAM', 'CAPABILITY_AUTO_EXPAND'],
                        Tags=cf_tags
                    )
                    if not self._wait_for_stack_completion(stack_name, 'CREATE_COMPLETE'):
                        print(f"Stack '{stack_name}' creation failed or timed out.")
                        sys.exit(1)
                elif current_status.endswith('_COMPLETE') or current_status.endswith('_FAILED') or current_status.endswith('_ROLLBACK_COMPLETE'):
                    print(f"Stack '{stack_name}' already exists with status {current_status}. Attempting update...")
                    try:
                        self.cf_client.update_stack(
                            StackName=stack_name,
                            TemplateBody=template_body,
                            Parameters=resolved_parameters,
                            Capabilities=['CAPABILITY_IAM', 'CAPABILITY_NAMED_IAM', 'CAPABILITY_AUTO_EXPAND'],
                            Tags=cf_tags
                        )
                        if not self._wait_for_stack_completion(stack_name, 'UPDATE_COMPLETE'):
                            print(f"Stack '{stack_name}' update failed or timed out.")
                            sys.exit(1)
                    except self.cf_client.exceptions.ClientError as e:
                        if 'No updates are to be performed' in str(e):
                            print(f"Stack '{stack_name}': No updates to perform.")
                        else:
                            print(f"Error updating stack '{stack_name}': {e}")
                            sys.exit(1)
                else:
                    print(f"Stack '{stack_name}' is in an unexpected state: {current_status}. Skipping.")
                    continue

                # Store outputs for cross-stack referencing
                self.deployed_stacks_outputs[stack_name] = self._get_stack_outputs(stack_name)

            except Exception as e:
                print(f"An error occurred while processing stack '{stack_name}': {e}")
                sys.exit(1)
        print(f"\n--- Project '{self.project_name}' deployment complete ---")

    def delete_stacks(self):
        """Deletes all stacks defined in the configuration file in reverse dependency order.

        This method ensures that dependent stacks are deleted before their dependencies.
        """
        print(f"\n--- Deleting project '{self.project_name}' in region '{self.aws_region}' ---")
        try:
            deployment_order = self._build_dependency_graph()
            # Delete in reverse order of deployment
            deletion_order = list(reversed(deployment_order))
        except ValueError as e:
            print(f"Error: {e}")
            sys.exit(1)

        for stack_config in deletion_order:
            stack_name = stack_config['name']
            print(f"\nProcessing stack for deletion: {stack_name}")

            current_status = self._get_stack_status(stack_name)
            if current_status is None:
                print(f"Stack '{stack_name}' does not exist. Skipping deletion.")
                continue
            elif current_status.startswith('DELETE_'):
                print(f"Stack '{stack_name}' is already in a deletion state ({current_status}). Skipping.")
                continue

            try:
                print(f"Deleting stack '{stack_name}'...")
                self.cf_client.delete_stack(StackName=stack_name)
                if not self._wait_for_stack_completion(stack_name, 'DELETE_COMPLETE'):
                    print(f"Stack '{stack_name}' deletion failed or timed out.")
                    sys.exit(1)
            except Exception as e:
                print(f"An error occurred while deleting stack '{stack_name}': {e}")
                sys.exit(1)
        print(f"\n--- Project '{self.project_name}' deletion complete ---")

    def get_stack_status(self, stack_name):
        """Retrieves and prints the detailed status of a specific CloudFormation stack.

        Args:
            stack_name (str): The name of the CloudFormation stack.
        """
        print(f"\n--- Status for stack '{stack_name}' in region '{self.aws_region}' ---")
        try:
            response = self.cf_client.describe_stacks(StackName=stack_name)
            stack = response['Stacks'][0]
            print(f"Stack Name: {stack['StackName']}")
            print(f"Stack ID: {stack['StackId']}")
            print(f"Status: {stack['StackStatus']}")
            print(f"Creation Time: {stack['CreationTime']}")
            if 'LastUpdatedTime' in stack:
                print(f"Last Updated Time: {stack['LastUpdatedTime']}")
            if 'StackStatusReason' in stack:
                print(f"Status Reason: {stack['StackStatusReason']}")

            print("\nOutputs:")
            if stack.get('Outputs'):
                for output in stack['Outputs']:
                    print(f"  {output['OutputKey']}: {output['OutputValue']}")
            else:
                print("  No outputs.")

            print("\nParameters:")
            if stack.get('Parameters'):
                for param in stack['Parameters']:
                    print(f"  {param['ParameterKey']}: {param['ParameterValue']}")
            else:
                print("  No parameters.")

            print("\nTags:")
            if stack.get('Tags'):
                for tag in stack['Tags']:
                    print(f"  {tag['Key']}: {tag['Value']}")
            else:
                print("  No tags.")

        except self.cf_client.exceptions.ClientError as e:
            if 'does not exist' in str(e):
                print(f"Stack '{stack_name}' not found.")
            else:
                print(f"Error retrieving status for stack '{stack_name}': {e}")
        print(f"--- End status for stack '{stack_name}' ---")

    def list_stacks(self):
        """Lists all CloudFormation stacks managed by StackPilot in the configured region.

        It filters stacks by the 'StackPilotProject' tag.
        """
        print(f"\n--- Listing StackPilot managed stacks in region '{self.aws_region}' ---")
        try:
            paginator = self.cf_client.get_paginator('describe_stacks')
            response_iterator = paginator.paginate(
                StackStatusFilter=[
                    'CREATE_COMPLETE', 'CREATE_IN_PROGRESS', 'CREATE_FAILED',
                    'UPDATE_COMPLETE', 'UPDATE_IN_PROGRESS', 'UPDATE_ROLLBACK_COMPLETE', 'UPDATE_ROLLBACK_IN_PROGRESS', 'UPDATE_ROLLBACK_FAILED',
                    'DELETE_COMPLETE', 'DELETE_IN_PROGRESS', 'DELETE_FAILED',
                    'ROLLBACK_COMPLETE', 'ROLLBACK_IN_PROGRESS', 'ROLLBACK_FAILED'
                ]
            )
            found_stacks = []
            for page in response_iterator:
                for stack in page['Stacks']:
                    # Check if the stack has the project tag
                    if any(tag['Key'] == 'StackPilotProject' and tag['Value'] == self.project_name for tag in stack.get('Tags', [])):
                        found_stacks.append(stack)
            
            if found_stacks:
                print(f"Found {len(found_stacks)} stacks for project '{self.project_name}':")
                for stack in found_stacks:
                    print(f"  - {stack['StackName']} (Status: {stack['StackStatus']})")
            else:
                print(f"No StackPilot managed stacks found for project '{self.project_name}'.")

        except self.cf_client.exceptions.ClientError as e:
            print(f"Error listing stacks: {e}")
        print(f"--- End stack list ---")

def main():
    """Main function to parse arguments and execute StackPilot commands."""
    parser = argparse.ArgumentParser(
        description='StackPilot: Deploy multi-tier AWS infrastructure using simple YAML configuration files with CloudFormation backend.'
    )
    parser.add_argument(
        '-c', '--config', 
        type=str, 
        required=True, 
        help='Path to the YAML configuration file (e.g., stackpilot_config.yaml)'
    )

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Deploy command
    deploy_parser = subparsers.add_parser('deploy', help='Deploy or update CloudFormation stacks.')

    # Delete command
    delete_parser = subparsers.add_parser('delete', help='Delete CloudFormation stacks.')

    # Status command
    status_parser = subparsers.add_parser('status', help='Get the status of a specific CloudFormation stack.')
    status_parser.add_argument(
        '-s', '--stack-name', 
        type=str, 
        required=True, 
        help='Name of the CloudFormation stack to get status for.'
    )

    # List command
    list_parser = subparsers.add_parser('list', help='List all StackPilot managed CloudFormation stacks.')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    try:
        pilot = StackPilot(args.config)

        if args.command == 'deploy':
            pilot.deploy_stacks()
        elif args.command == 'delete':
            pilot.delete_stacks()
        elif args.command == 'status':
            pilot.get_stack_status(args.stack_name)
        elif args.command == 'list':
            pilot.list_stacks()

    except ValueError as e:
        print(f"Configuration Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()


      """
        print(f"\n--- Listing StackPilot managed stacks in region \'{self.aws_region}\' ---")
        try:
            paginator = self.cf_client.get_paginator(\'describe_stacks\')
            response_iterator = paginator.paginate(
                StackStatusFilter=[
                    \'CREATE_COMPLETE\', \'CREATE_IN_PROGRESS\', \'CREATE_FAILED\',
                    \'UPDATE_COMPLETE\', \'UPDATE_IN_PROGRESS\', \'UPDATE_ROLLBACK_COMPLETE\', \'UPDATE_ROLLBACK_IN_PROGRESS\', \'UPDATE_ROLLBACK_FAILED\',
                    \'DELETE_COMPLETE\', \'DELETE_IN_PROGRESS\', \'DELETE_FAILED\',
                    \'ROLLBACK_COMPLETE\', \'ROLLBACK_IN_PROGRESS\', \'ROLLBACK_FAILED\'
                ]
            )
            found_stacks = []
            for page in response_iterator:
                for stack in page[\'Stacks\']:
                    # Check if the stack has the project tag
                    if any(tag[\'Key\'] == \'StackPilotProject\' and tag[\'Value\'] == self.project_name for tag in stack.get(\'Tags\', [])):
                        found_stacks.append(stack)
            
            if found_stacks:
                print(f"Found {len(found_stacks)} stacks for project \'{self.project_name}\':")
                for stack in found_stacks:
                    print(f"  - {stack[\'StackName\']} (Status: {stack[\'StackStatus\']})")
            else:
                print(f"No StackPilot managed stacks found for project \'{self.project_name}\'.")

        except self.cf_client.exceptions.ClientError as e:
            print(f"Error listing stacks: {e}")
        print(f"--- End stack list ---")

def main():
    """Main function to parse arguments and execute StackPilot commands."""
    parser = argparse.ArgumentParser(
        description=\'StackPilot: Deploy multi-tier AWS infrastructure using simple YAML configuration files with CloudFormation backend.\'
    )
    parser.add_argument(
        \'-c\', \'--config\', 
        type=str, 
        required=True, 
        help=\'Path to the YAML configuration file (e.g., stackpilot_config.yaml)\'
    )

    subparsers = parser.add_subparsers(dest=\'command\', help=\'Available commands\')

    # Deploy command
    deploy_parser = subparsers.add_parser(\'deploy\', help=\'Deploy or update CloudFormation stacks.\')

    # Delete command
    delete_parser = subparsers.add_parser(\'delete\', help=\'Delete CloudFormation stacks.\')

    # Status command
    status_parser = subparsers.add_parser(\'status\', help=\'Get the status of a specific CloudFormation stack.\')
    status_parser.add_argument(
        \'-s\', \'--stack-name\', 
        type=str, 
        required=True, 
        help=\'Name of the CloudFormation stack to get status for.\'
    )

    # List command
    list_parser = subparsers.add_parser(\'list\', help=\'List all StackPilot managed CloudFormation stacks.\')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    try:
        pilot = StackPilot(args.config)

        if args.command == \'deploy\':
            pilot.deploy_stacks()
        elif args.command == \'delete\':
            pilot.delete_stacks()
        elif args.command == \'status\':
            pilot.get_stack_status(args.stack_name)
        elif args.command == \'list\':
            pilot.list_stacks()

    except ValueError as e:
        print(f"Configuration Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        sys.exit(1)

if __name__ == \'__main__\':
    main()

