
import argparse
import logging
import json
import time
from datetime import datetime

import boto3
from botocore.exceptions import ClientError

# Configure logging
logging.basicConfig(level=logging.INFO, format=\'%(asctime)s - %(levelname)s - %(message)s\')

class TaskOrchestrator:
    """
    A multi-step workflow automation engine for AWS services using AWS Step Functions.

    This class provides a command-line interface (CLI) to manage and execute
    complex workflows defined as AWS Step Functions State Machines. It abstracts
    away the underlying AWS API calls, offering a simplified way to:

    - Create, update, and delete Step Functions State Machines.
    - Start and monitor workflow executions.
    - List existing State Machines and their executions.

    The orchestrator handles dependency management (inherent in Step Functions),
    provides basic retry logic (via Step Functions configuration), and supports
    notification mechanisms (via integration with SNS or other services within workflows).
    """

    def __init__(self, region_name=\'us-east-1\'):
        """
        Initializes the TaskOrchestrator with AWS service clients for Step Functions, Lambda, SQS, and SNS.

        Args:
            region_name (str): The AWS region to operate in. Defaults to 'us-east-1'.
        """
        self.region_name = region_name
        self.sfn_client = boto3.client(\'stepfunctions\', region_name=self.region_name)
        # Initialize other clients for potential future enhancements or direct integration
        self.lambda_client = boto3.client(\'lambda\', region_name=self.region_name)
        self.sqs_client = boto3.client(\'sqs\', region_name=self.region_name)
        self.sns_client = boto3.client(\'sns\', region_name=self.region_name)
        logging.info(f"TaskOrchestrator initialized for region: {self.region_name}")

    def _load_workflow_definition(self, workflow_file):
        """
        Loads a workflow definition from a JSON file.

        This private helper method reads a JSON file expected to contain an
        AWS Step Functions Amazon States Language (ASL) definition.

        Args:
            workflow_file (str): The absolute or relative path to the JSON workflow definition file.

        Returns:
            dict: The loaded workflow definition as a Python dictionary.

        Raises:
            FileNotFoundError: If the specified workflow file does not exist.
            json.JSONDecodeError: If the content of the workflow file is not valid JSON.
            Exception: For any other unexpected errors during file reading.
        """
        try:
            with open(workflow_file, \'r\') as f:
                workflow_definition = json.load(f)
            logging.debug(f"Successfully loaded workflow definition from {workflow_file}")
            return workflow_definition
        except FileNotFoundError:
            logging.error(f"Error: Workflow definition file not found at [1m{workflow_file}[0m. Please ensure the path is correct.")
            raise
        except json.JSONDecodeError as e:
            logging.error(f"Error: Invalid JSON format in workflow definition file [1m{workflow_file}[0m: {e}")
            raise
        except Exception as e:
            logging.error(f"An unexpected error occurred while loading workflow definition from [1m{workflow_file}[0m: {e}")
            raise

    def create_state_machine(self, name, definition_file, role_arn):
        """
        Creates a new AWS Step Functions State Machine.

        If a State Machine with the given name already exists, it attempts to update it.
        This provides an idempotent way to ensure the State Machine exists with the
        specified definition and role.

        Args:
            name (str): The desired name for the new State Machine.
            definition_file (str): Path to the JSON file containing the Step Functions ASL definition.
            role_arn (str): The Amazon Resource Name (ARN) of the IAM role that Step Functions
                            will assume to execute the State Machine. This role must have
                            permissions to invoke the resources used in the workflow.

        Returns:
            dict: The response from the `create_state_machine` or `update_state_machine` API call,
                  containing details like `stateMachineArn`.

        Raises:
            ClientError: If an AWS-specific error occurs during the API call, other than
                         `StateMachineAlreadyExists` which is handled internally.
            Exception: For other unexpected errors.
        """
        try:
            definition = self._load_workflow_definition(definition_file)
            response = self.sfn_client.create_state_machine(
                name=name,
                definition=json.dumps(definition),
                roleArn=role_arn,
                type=\'STANDARD\' # Assuming standard workflows, can be made configurable
            )
            logging.info(f"State Machine \'{name}\' created successfully. ARN: [1m{response[\'stateMachineArn\']}[0m")
            return response
        except ClientError as e:
            if e.response[\'Error\'][\'Code\'] == \'StateMachineAlreadyExists\':
                logging.warning(f"State Machine \'{name}\' already exists. Attempting to update it.")
                return self.update_state_machine(name, definition_file, role_arn)
            else:
                logging.error(f"AWS Client Error creating State Machine \'{name}\'": {e}")
                raise
        except Exception as e:
            logging.error(f"An unexpected error occurred while creating State Machine \'{name}\'": {e}")
            raise

    def update_state_machine(self, name, definition_file, role_arn):
        """
        Updates an existing AWS Step Functions State Machine.

        This method retrieves the ARN of an existing State Machine by its name
        and then updates its definition and/or IAM role.

        Args:
            name (str): The name of the State Machine to update.
            definition_file (str): Path to the JSON file containing the updated Step Functions ASL definition.
            role_arn (str): The updated ARN of the IAM role for the State Machine.

        Returns:
            dict: The response from the `update_state_machine` API call.

        Raises:
            ValueError: If the State Machine with the given name is not found.
            ClientError: If an AWS-specific error occurs during the API call.
            Exception: For other unexpected errors.
        """
        try:
            state_machine_arn = self.get_state_machine_arn(name)
            if not state_machine_arn:
                logging.error(f"Error: State Machine \'{name}\' not found. Cannot update.")
                raise ValueError(f"State Machine \'{name}\' not found for update.")

            definition = self._load_workflow_definition(definition_file)
            response = self.sfn_client.update_state_machine(
                stateMachineArn=state_machine_arn,
                definition=json.dumps(definition),
                roleArn=role_arn
            )
            logging.info(f"State Machine \'{name}\' updated successfully. ARN: [1m{response[\'stateMachineArn\']}[0m")
            return response
        except ClientError as e:
            logging.error(f"AWS Client Error updating State Machine \'{name}\'": {e}")
            raise
        except Exception as e:
            logging.error(f"An unexpected error occurred while updating State Machine \'{name}\'": {e}")
            raise

    def delete_state_machine(self, name):
        """
        Deletes an AWS Step Functions State Machine.

        This operation is irreversible. It first attempts to find the State Machine
        by name and then proceeds with deletion.

        Args:
            name (str): The name of the State Machine to delete.

        Returns:
            dict: The response from the `delete_state_machine` API call, or an empty dict
                  if the State Machine was not found and thus not deleted.

        Raises:
            ClientError: If an AWS-specific error occurs during the API call.
            Exception: For other unexpected errors.
        """
        try:
            state_machine_arn = self.get_state_machine_arn(name)
            if not state_machine_arn:
                logging.warning(f"State Machine \'{name}\' not found. No action taken.")
                return {}

            response = self.sfn_client.delete_state_machine(
                stateMachineArn=state_machine_arn
            )
            logging.info(f"State Machine \'{name}\' (ARN: [1m{state_machine_arn}[0m) deleted successfully.")
            return response
        except ClientError as e:
            logging.error(f"AWS Client Error deleting State Machine \'{name}\'": {e}")
            raise
        except Exception as e:
            logging.error(f"An unexpected error occurred while deleting State Machine \'{name}\'": {e}")
            raise

    def get_state_machine_arn(self, name):
        """
        Retrieves the ARN (Amazon Resource Name) of a Step Functions State Machine by its name.

        This is a helper method used internally to resolve a State Machine's ARN
        from its human-readable name, which is often required for other API calls.

        Args:
            name (str): The name of the State Machine.

        Returns:
            str or None: The ARN of the State Machine if found, otherwise `None`.

        Raises:
            ClientError: If an AWS-specific error occurs during the API call.
            Exception: For other unexpected errors.
        """
        try:
            # Step Functions API does not have a direct get_state_machine_by_name. List and filter.
            response = self.sfn_client.list_state_machines()
            for sm in response.get(\'stateMachines\', []):
                if sm[\'name\'] == name:
                    return sm[\'stateMachineArn\']
            return None
        except ClientError as e:
            logging.error(f"AWS Client Error listing State Machines to find \'{name}\'": {e}")
            raise
        except Exception as e:
            logging.error(f"An unexpected error occurred while getting ARN for State Machine \'{name}\'": {e}")
            raise

    def start_workflow_execution(self, state_machine_name, input_data=None, execution_name=None):
        """
        Starts an execution of an AWS Step Functions State Machine.

        Args:
            state_machine_name (str): The name of the State Machine to execute.
            input_data (dict, optional): A dictionary of input data for the workflow execution.
                                         This data will be passed as JSON to the State Machine.
                                         Defaults to `None`, resulting in an empty JSON object `{}`.
            execution_name (str, optional): A unique name for this specific execution. If `None`,
                                            a name is generated using the State Machine name and a timestamp.

        Returns:
            dict: The response from the `start_execution` API call, including `executionArn` and `startDate`.

        Raises:
            ValueError: If the State Machine with the given name is not found.
            ClientError: If an AWS-specific error occurs during the API call.
            Exception: For other unexpected errors.
        """
        try:
            state_machine_arn = self.get_state_machine_arn(state_machine_name)
            if not state_machine_arn:
                logging.error(f"Error: State Machine \'{state_machine_name}\' not found. Cannot start execution.")
                raise ValueError(f"State Machine \'{state_machine_name}\' not found.")

            if execution_name is None:
                # Generate a unique execution name using timestamp
                execution_name = f"{state_machine_name}-{datetime.now().strftime(\'%Y%m%d%H%M%S%f\')}"

            # Ensure input_data is a JSON string
            input_json = json.dumps(input_data) if input_data is not None else \'{}\'

            response = self.sfn_client.start_execution(
                stateMachineArn=state_machine_arn,
                name=execution_name,
                input=input_json
            )
            logging.info(f"Workflow execution \'{execution_name}\' started for State Machine \'{state_machine_name}\' (ARN: [1m{response[\'executionArn\']}[0m).")
            return response
        except ClientError as e:
            logging.error(f"AWS Client Error starting execution for \'{state_machine_name}\'": {e}")
            raise
        except Exception as e:
            logging.error(f"An unexpected error occurred while starting execution for \'{state_machine_name}\'": {e}")
            raise

    def get_execution_status(self, execution_arn):
        """
        Retrieves the detailed status of a Step Functions workflow execution.

        Args:
            execution_arn (str): The ARN of the specific workflow execution to query.

        Returns:
            dict: A dictionary containing details of the execution, including its `status`,
                  `startDate`, `stopDate`, and `output` (if completed).

        Raises:
            ClientError: If an AWS-specific error occurs during the API call (e.g., execution not found).
            Exception: For other unexpected errors.
        """
        try:
            response = self.sfn_client.describe_execution(
                executionArn=execution_arn
            )
            logging.info(f"Execution [1m{execution_arn}[0m status: [1m{response[\'status\']}[0m")
            return response
        except ClientError as e:
            logging.error(f"AWS Client Error getting status for execution [1m{execution_arn}[0m: {e}")
            raise
        except Exception as e:
            logging.error(f"An unexpected error occurred while getting status for execution [1m{execution_arn}[0m: {e}")
            raise

    def list_state_machines(self):
        """
        Lists all AWS Step Functions State Machines in the configured AWS region.

        Returns:
            list: A list of dictionaries, where each dictionary represents a State Machine
                  and contains its `name`, `stateMachineArn`, and `creationDate`.

        Raises:
            ClientError: If an AWS-specific error occurs during the API call.
            Exception: For other unexpected errors.
        """
        try:
            response = self.sfn_client.list_state_machines()
            state_machines = response.get(\'stateMachines\', [])
            logging.info(f"Found [1m{len(state_machines)}[0m State Machines in {self.region_name}.")
            return state_machines
        except ClientError as e:
            logging.error(f"AWS Client Error listing State Machines: {e}")
            raise
        except Exception as e:
            logging.error(f"An unexpected error occurred while listing State Machines: {e}")
            raise

    def list_executions(self, state_machine_name, status_filter=None):
        """
        Lists executions for a given Step Functions State Machine.

        Args:
            state_machine_name (str): The name of the State Machine whose executions are to be listed.
            status_filter (str, optional): An optional filter to narrow down executions by their status.
                                           Valid values include 'RUNNING', 'SUCCEEDED', 'FAILED', 'TIMED_OUT',
                                           'ABORTED'. Defaults to `None`, listing all executions.

        Returns:
            list: A list of dictionaries, each representing an execution and containing
                  `executionArn`, `status`, `startDate`, and `stopDate`.

        Raises:
            ValueError: If the State Machine with the given name is not found.
            ClientError: If an AWS-specific error occurs during the API call.
            Exception: For other unexpected errors.
        """
        try:
            state_machine_arn = self.get_state_machine_arn(state_machine_name)
            if not state_machine_arn:
                logging.error(f"Error: State Machine \'{state_machine_name}\' not found. Cannot list executions.")
                return []

            params = {\'stateMachineArn\': state_machine_arn}
            if status_filter:
                # Validate status_filter against known Step Functions execution statuses
                valid_statuses = [\'RUNNING\', \'SUCCEEDED\', \'FAILED\', \'TIMED_OUT\', \'ABORTED\']
                if status_filter.upper() not in valid_statuses:
                    logging.warning(f"Invalid status filter: \'{status_filter}\'. Listing all executions.")
                else:
                    params[\'statusFilter\'] = status_filter.upper()

            response = self.sfn_client.list_executions(**params)
            executions = response.get(\'executions\', [])
            logging.info(f"Found [1m{len(executions)}[0m executions for State Machine \'{state_machine_name}\' (filtered by status: {status_filter or \'None\'}).")
            return executions
        except ClientError as e:
            logging.error(f"AWS Client Error listing executions for \'{state_machine_name}\'": {e}")
            raise
        except Exception as e:
            logging.error(f"An unexpected error occurred while listing executions for \'{state_machine_name}\'": {e}")
            raise

def main():
    """
    Main function to parse command-line arguments and execute TaskOrchestrator commands.
    """
    parser = argparse.ArgumentParser(
        description=\'TaskOrchestrator: Multi-step workflow automation engine for AWS services using Step Functions.\',
        formatter_class=argparse.RawTextHelpFormatter
    )

    parser.add_argument(
        \'--region\', 
        default=\'us-east-1\', 
        help=\'AWS region to operate in (e.g., us-east-1). Defaults to us-east-1.\'
    )

    subparsers = parser.add_subparsers(dest=\'command\', help=\'Available commands\', required=True)

    # --- Create State Machine command ---
    create_parser = subparsers.add_parser(
        \'create-workflow\', 
        help=\'Create a new AWS Step Functions State Machine. If it exists, it will be updated.\'
    )
    create_parser.add_argument(\'--name\', required=True, help=\'Name of the state machine to create.\')
    create_parser.add_argument(
        \'--definition-file\', 
        required=True, 
        help=\'Path to the JSON file containing the Step Functions Amazon States Language (ASL) definition.\'
    )
    create_parser.add_argument(
        \'--role-arn\', 
        required=True, 
        help=\'IAM Role ARN for the state machine. This role must have permissions to execute the workflow.\'
    )

    # --- Update State Machine command ---
    update_parser = subparsers.add_parser(
        \'update-workflow\', 
        help=\'Update an existing AWS Step Functions State Machine.\'
    )
    update_parser.add_argument(\'--name\', required=True, help=\'Name of the state machine to update.\')
    update_parser.add_argument(
        \'--definition-file\', 
        required=True, 
        help=\'Path to the JSON file containing the updated Step Functions ASL definition.\'
    )
    update_parser.add_argument(
        \'--role-arn\', 
        required=True, 
        help=\'Updated IAM Role ARN for the state machine.\'
    )

    # --- Delete State Machine command ---
    delete_parser = subparsers.add_parser(
        \'delete-workflow\', 
        help=\'Delete an AWS Step Functions State Machine. This action is irreversible.\'
    )
    delete_parser.add_argument(\'--name\', required=True, help=\'Name of the state machine to delete.\')

    # --- Start Workflow Execution command ---
    start_parser = subparsers.add_parser(
        \'start-workflow\', 
        help=\'Start an execution of an AWS Step Functions State Machine.\'
    )
    start_parser.add_argument(\'--name\', required=True, help=\'Name of the state machine to execute.\')
    start_parser.add_argument(
        \'--input-data\', 
        help=\'JSON input data for the workflow execution (e.g., \'{\\"key\\": \"value\\"}\\'). Must be a valid JSON string.\'
    )
    start_parser.add_argument(
        \'--execution-name\', 
        help=\'Optional unique name for the execution. If not provided, a timestamp-based name is generated.\'
    )

    # --- Get Execution Status command ---
    status_parser = subparsers.add_parser(
        \'get-execution-status\', 
        help=\'Get the current status and details of a specific workflow execution.\'
    )
    status_parser.add_argument(\'--arn\', required=True, help=\'ARN of the workflow execution to query.\')

    # --- List State Machines command ---
    list_sm_parser = subparsers.add_parser(
        \'list-workflows\', 
        help=\'List all AWS Step Functions State Machines in the configured region.\'
    )

    # --- List Executions command ---
    list_exec_parser = subparsers.add_parser(
        \'list-executions\', 
        help=\'List executions for a given State Machine, optionally filtered by status.\'
    )
    list_exec_parser.add_argument(\'--name\', required=True, help=\'Name of the state machine.\')
    list_exec_parser.add_argument(
        \'--status\', 
        help=\'Filter by execution status (e.g., RUNNING, SUCCEEDED, FAILED, TIMED_OUT, ABORTED). Case-insensitive.\'
    )

    args = parser.parse_args()

    orchestrator = TaskOrchestrator(region_name=args.region)

    try:
        if args.command == \'create-workflow\':
            orchestrator.create_state_machine(args.name, args.definition_file, args.role_arn)
        elif args.command == \'update-workflow\':
            orchestrator.update_state_machine(args.name, args.definition_file, args.role_arn)
        elif args.command == \'delete-workflow\':
            orchestrator.delete_state_machine(args.name)
        elif args.command == \'start-workflow\':
            input_data = json.loads(args.input_data) if args.input_data else None
            orchestrator.start_workflow_execution(args.name, input_data, args.execution_name)
        elif args.command == \'get-execution-status\':
            execution_details = orchestrator.get_execution_status(args.arn)
            print(json.dumps(execution_details, indent=2, default=str))
        elif args.command == \'list-workflows\':
            state_machines = orchestrator.list_state_machines()
            if state_machines:
                print(\"\n--- AWS Step Functions State Machines ---\")
                for sm in state_machines:
                    print(f"  Name: {sm[\'name\']}\n    ARN: {sm[\'stateMachineArn\']}\n    Created: {sm[\'creationDate\']}\n")
            else:
                print(\"No Step Functions State Machines found.\")
        elif args.command == \'list-executions\':
            executions = orchestrator.list_executions(args.name, args.status)
            if executions:
                print(f"\n--- Executions for State Machine: {args.name} (Status Filter: {args.status or \'None\'}) ---")
                for exec_item in executions:
                    print(f"  Execution ARN: {exec_item[\'executionArn\']}\n    Status: {exec_item[\'status\']}\n    Started: {exec_item[\'startDate\']}\n    Stopped: {exec_item.get(\'stopDate\', \'N/A\')}\n")
            else:
                print(f"No executions found for State Machine \'{args.name}\' (Status Filter: {args.status or \'None\'}).")
        else:
            parser.print_help()
    except (FileNotFoundError, json.JSONDecodeError, ValueError, ClientError) as e:
        logging.error(f"Command failed due to an expected error: {e}")
        exit(1)
    except Exception as e:
        logging.error(f"Command failed due to an unexpected error: {e}")
        exit(1)

if __name__ == \'__main__\':
    main()

