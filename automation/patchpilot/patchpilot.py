
import boto3
import argparse
import logging
import json
from datetime import datetime

# Configure logging
def configure_logging():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)

logger = configure_logging()

class PatchPilot:
    """
    Automated OS and package patching system using AWS Systems Manager (SSM) for EC2 fleets.

    This class provides functionalities to list patch baselines, identify managed instances,
    initiate patch scans and installations, retrieve compliance status, and generate reports.
    """

    def __init__(self, region_name=None):
        """
        Initializes the PatchPilot with AWS clients.

        Args:
            region_name (str, optional): The AWS region to operate in. Defaults to None,
                                         which means boto3 will use the default configured region.
        """
        try:
            self.ssm_client = boto3.client('ssm', region_name=region_name)
            self.ec2_client = boto3.client('ec2', region_name=region_name)
            logger.info(f"PatchPilot initialized for region: {region_name or 'default'}")
        except Exception as e:
            logger.error(f"Error initializing AWS clients: {e}")
            raise

    def _get_instance_ids_from_filters(self, instance_ids=None, tags=None):
        """
        Helper to get EC2 instance IDs based on provided IDs or tags.
        """
        target_instance_ids = []
        if instance_ids:
            target_instance_ids.extend(instance_ids)

        if tags:
            ec2_filters = []
            for tag_key, tag_value in tags.items():
                ec2_filters.append({
                    'Name': f'tag:{tag_key}',
                    'Values': [tag_value]
                })
            try:
                response = self.ec2_client.describe_instances(Filters=ec2_filters)
                for reservation in response['Reservations']:
                    for instance in reservation['Instances']:
                        target_instance_ids.append(instance['InstanceId'])
            except Exception as e:
                logger.error(f"Error describing EC2 instances with tags {tags}: {e}")
                raise

        if not target_instance_ids:
            raise ValueError("No instance IDs provided or found with specified tags.")

        return list(set(target_instance_ids)) # Remove duplicates

    def list_patch_baselines(self):
        """
        Lists available patch baselines in the account.

        Returns:
            list: A list of patch baseline summaries.
        """
        try:
            response = self.ssm_client.describe_patch_baselines()
            return response.get('BaselineIdentities', [])
        except Exception as e:
            logger.error(f"Error listing patch baselines: {e}")
            raise

    def get_patch_baseline(self, baseline_name):
        """
        Gets details of a specific patch baseline by name.

        Args:
            baseline_name (str): The name of the patch baseline.

        Returns:
            dict: Details of the patch baseline.
        """
        try:
            response = self.ssm_client.describe_patch_baselines(Filters=[
                {
                    'Key': 'NAME',
                    'Values': [baseline_name]
                }
            ])
            baselines = response.get('BaselineIdentities', [])
            if baselines:
                baseline_id = baselines[0]['BaselineId']
                return self.ssm_client.get_patch_baseline(BaselineId=baseline_id)
            return None
        except Exception as e:
            logger.error(f"Error getting patch baseline '{baseline_name}': {e}")
            raise

    def list_managed_instances(self, instance_ids=None, tags=None):
        """
        Identifies target EC2 instances managed by SSM based on IDs or tags.

        Args:
            instance_ids (list, optional): A list of EC2 instance IDs. Defaults to None.
            tags (dict, optional): A dictionary of tags (e.g., {'Environment': 'Production'}). Defaults to None.

        Returns:
            list: A list of dictionaries, each representing a managed instance.
        """
        try:
            target_instance_ids = self._get_instance_ids_from_filters(instance_ids, tags)
            logger.info(f"Targeting instances: {target_instance_ids}")

            # Filter for instances actually managed by SSM
            managed_instances = []
            paginator = self.ssm_client.get_paginator('describe_instance_information')
            pages = paginator.paginate(Filters=[
                {
                    'Key': 'InstanceIds',
                    'Values': target_instance_ids
                }
            ])
            for page in pages:
                managed_instances.extend(page.get('InstanceInformationList', []))
            return managed_instances
        except Exception as e:
            logger.error(f"Error listing managed instances: {e}")
            raise

    def start_patch_operation(self, operation_type, instance_ids=None, tags=None, baseline_id=None):
        """
        Initiates a patch scan or installation on specified instances.

        Args:
            operation_type (str): 'Scan' or 'Install'.
            instance_ids (list): A list of EC2 instance IDs.
            baseline_id (str, optional): The ID of the patch baseline to use. Defaults to the account's default.

        Returns:
            dict: The response from the SSM SendCommand API.
        """
        if operation_type not in ['Scan', 'Install']:
            raise ValueError("operation_type must be 'Scan' or 'Install'.")

        target_instance_ids = self._get_instance_ids_from_filters(instance_ids, tags)

        document_name = 'AWS-RunPatchBaseline'
        parameters = {
            'Operation': [operation_type]
        }
        if baseline_id:
            parameters['BaselineOverride'] = [baseline_id]

        try:
            response = self.ssm_client.send_command(
                InstanceIds=target_instance_ids,
                DocumentName=document_name,
                Parameters=parameters
            )
            command_id = response['Command']['CommandId']
            logger.info(f"Started patch {operation_type} command '{command_id}' for instances: {target_instance_ids}")
            return response
        except Exception as e:
            logger.error(f"Error starting patch {operation_type} for instances {instance_ids}: {e}")
            raise

    def get_patch_compliance(self, instance_ids=None, tags=None):
        """
        Retrieves patch compliance status for instances.

        Args:
            instance_ids (list, optional): A list of EC2 instance IDs. Defaults to None.
            tags (dict, optional): A dictionary of tags (e.g., {'Environment': 'Production'}). Defaults to None.

        Returns:
            list: A list of dictionaries, each representing a patch compliance item.
        """
        try:
            target_instance_ids = self._get_instance_ids_from_filters(instance_ids, tags) if (instance_ids or tags) else []

            compliance_filters = []
            if target_instance_ids:
                compliance_filters.append({
                    'Key': 'InstanceId',
                    'Values': target_instance_ids,
                    'Type': 'Equal'
                })

            compliance_items = []
            paginator = self.ssm_client.get_paginator('describe_instance_patch_states')
            pages = paginator.paginate(Filters=compliance_filters)
            for page in pages:
                compliance_items.extend(page.get('InstancePatchStates', []))
            return compliance_items
        except Exception as e:
            logger.error(f"Error getting patch compliance: {e}")
            raise

    def generate_compliance_report(self, instance_ids=None, tags=None, output_format='json'):
        """
        Generates a detailed compliance report.

        Args:
            instance_ids (list, optional): A list of EC2 instance IDs. Defaults to None.
            tags (dict, optional): A dictionary of tags (e.g., {'Environment': 'Production'}). Defaults to None.
            output_format (str): The format of the report ('json' or 'csv'). Defaults to 'json'.

        Returns:
            str: The compliance report in the specified format.
        """
        compliance_data = self.get_patch_compliance(instance_ids, tags)

        if output_format == 'json':
            return json.dumps(compliance_data, indent=4, default=str)
        elif output_format == 'csv':
            if not compliance_data:
                return "No compliance data found."

            import csv
            from io import StringIO

            output = StringIO()
            writer = csv.writer(output)

            # Write header
            header = list(compliance_data[0].keys()) if compliance_data else []
            writer.writerow(header)

            # Write data rows
            for item in compliance_data:
                writer.writerow([item.get(key, '') for key in header])

            return output.getvalue()
        else:
            raise ValueError("Unsupported output_format. Choose 'json' or 'csv'.")

    def schedule_patch_operation(self, operation_type, instance_ids=None, tags=None, cron_expression=None, baseline_id=None):
        """
        Schedules a patch operation using SSM Maintenance Windows or State Manager.
        This function currently creates an SSM State Manager association.

        Args:
            operation_type (str): 'Scan' or 'Install'.
            instance_ids (list, optional): A list of EC2 instance IDs. Defaults to None.
            tags (dict, optional): A dictionary of tags (e.g., {'Environment': 'Production'}). Defaults to None.
            cron_expression (str): The cron expression for scheduling (e.g., 'cron(0 2 * * ? *)').
            baseline_id (str, optional): The ID of the patch baseline to use. Defaults to the account's default.

        Returns:
            dict: The response from the SSM CreateAssociation API.
        """
        if operation_type not in ['Scan', 'Install']:
            raise ValueError("operation_type must be 'Scan' or 'Install'.")
        if not cron_expression:
            raise ValueError("cron_expression is required for scheduling.")

        document_name = 'AWS-RunPatchBaseline'
        parameters = {
            'Operation': [operation_type]
        }
        if baseline_id:
            parameters['BaselineOverride'] = [baseline_id]

        targets = []
        if instance_ids:
            targets.append({
                'Key': 'InstanceIds',
                'Values': instance_ids
            })
        if tags:
            for tag_key, tag_value in tags.items():
                targets.append({
                    'Key': f'tag:{tag_key}',
                    'Values': [tag_value]
                })

        if not targets:
            raise ValueError("No instance IDs or tags provided for scheduling target.")

        try:
            response = self.ssm_client.create_association(
                Name=document_name,
                Targets=targets,
                ScheduleExpression=cron_expression,
                Parameters=parameters,
                AssociationName=f"PatchPilot-{operation_type}-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            )
            association_id = response['AssociationDescription']['AssociationId']
            logger.info(f"Scheduled patch {operation_type} with association ID '{association_id}' for instances: {instance_ids or tags}")
            return response
        except Exception as e:
            logger.error(f"Error scheduling patch {operation_type}: {e}")
            raise

def parse_tags(tags_list):
    """
    Parses a list of 'Key=Value' strings into a dictionary.
    """
    tags_dict = {}
    if tags_list:
        for tag_str in tags_list:
            if '=' in tag_str:
                key, value = tag_str.split('=', 1)
                tags_dict[key] = value
            else:
                raise argparse.ArgumentTypeError(f"Invalid tag format: {tag_str}. Expected 'Key=Value'.")
    return tags_dict

def main():
    parser = argparse.ArgumentParser(
        description="PatchPilot: Automated OS and package patching system for EC2 fleets using AWS Systems Manager."
    )

    parser.add_argument('--region', type=str, help='AWS region (e.g., us-east-1).')

    subparsers = parser.add_subparsers(dest='command', required=True, help='Available commands')

    # Common arguments for instance targeting
    instance_targeting_parser = argparse.ArgumentParser(add_help=False)
    instance_targeting_parser.add_argument(
        '--instance-ids', nargs='+', help='List of EC2 instance IDs to target.'
    )
    instance_targeting_parser.add_argument(
        '--tags', nargs='+', type=parse_tags, help='List of tags to filter instances (e.g., "Environment=Production").'
    )
    instance_targeting_parser.add_argument(
        '--baseline-id', type=str, help='ID of the patch baseline to use. Defaults to account default.'
    )

    # Scan command
    scan_parser = subparsers.add_parser(
        'scan', parents=[instance_targeting_parser],
        help='Initiate a patch scan on target instances.'
    )
    scan_parser.set_defaults(func=lambda args: PatchPilot(args.region).start_patch_operation(
        'Scan', args.instance_ids, args.tags, args.baseline_id
    ))

    # Install command
    install_parser = subparsers.add_parser(
        'install', parents=[instance_targeting_parser],
        help='Initiate patch installation on target instances.'
    )
    install_parser.set_defaults(func=lambda args: PatchPilot(args.region).start_patch_operation(
        'Install', args.instance_ids, args.tags, args.baseline_id
    ))

    # Compliance command
    compliance_parser = subparsers.add_parser(
        'compliance', parents=[instance_targeting_parser],
        help='Retrieve patch compliance status for target instances.'
    )
    compliance_parser.set_defaults(func=lambda args: print(json.dumps(
        PatchPilot(args.region).get_patch_compliance(args.instance_ids, args.tags),
        indent=4, default=str
    )))

    # Report command
    report_parser = subparsers.add_parser(
        'report', parents=[instance_targeting_parser],
        help='Generate a detailed compliance report.'
    )
    report_parser.add_argument(
        '--output-format', type=str, default='json', choices=['json', 'csv'],
        help='Output format for the report (json or csv).'
    )
    report_parser.set_defaults(func=lambda args: print(
        PatchPilot(args.region).generate_compliance_report(args.instance_ids, args.tags, args.output_format)
    ))

    # Schedule command
    schedule_parser = subparsers.add_parser(
        'schedule', parents=[instance_targeting_parser],
        help='Schedule patch operations using SSM State Manager.'
    )
    schedule_parser.add_argument(
        'operation', type=str, choices=['scan', 'install'],
        help='Type of operation to schedule (scan or install).'
    )
    schedule_parser.add_argument(
        '--cron-expression', type=str, required=True,
        help='Cron expression for scheduling (e.g., "cron(0 2 * * ? *)").'
    )
    schedule_parser.set_defaults(func=lambda args: PatchPilot(args.region).schedule_patch_operation(
        args.operation.capitalize(), args.instance_ids, args.tags, args.cron_expression, args.baseline_id
    ))

    # List baselines command
    list_baselines_parser = subparsers.add_parser(
        'list-baselines', help='List available patch baselines.'
    )
    list_baselines_parser.set_defaults(func=lambda args: print(json.dumps(
        PatchPilot(args.region).list_patch_baselines(), indent=4, default=str
    )))

    args = parser.parse_args()

    try:
        # Handle the case where instance_ids or tags might be None for some commands
        if hasattr(args, 'instance_ids') and args.instance_ids is None:
            args.instance_ids = []
        if hasattr(args, 'tags') and args.tags is None:
            args.tags = {}

        args.func(args)
    except ValueError as ve:
        logger.error(f"Validation Error: {ve}")
        parser.print_help()
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")

if __name__ == '__main__':
    main()

