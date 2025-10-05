
import argparse
import boto3
import json
import logging
import os

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def get_aws_resource_config(resource_type: str, resource_name: str, region: str) -> dict:
    """
    Fetches the current configuration of an AWS resource.

    Args:
        resource_type (str): The type of the AWS resource (e.g., 's3', 'ec2').
        resource_name (str): The name or identifier of the resource.
        region (str): The AWS region.

    Returns:
        dict: A dictionary containing the current configuration of the resource, or an empty dict if not found/error.
    """
    try:
        client = boto3.client(resource_type, region_name=region)
        if resource_type == 's3':
            # For S3, we can get bucket details
            response = client.get_bucket_location(Bucket=resource_name)
            # This is a simplified example; real drift detection would involve more details
            return {'BucketName': resource_name, 'LocationConstraint': response.get('LocationConstraint')}
        elif resource_type == 'ec2':
            # For EC2, describe instances
            response = client.describe_instances(Filters=[{'Name': 'tag:Name', 'Values': [resource_name]}])
            if response['Reservations']:
                instance = response['Reservations'][0]['Instances'][0]
                return {'InstanceId': instance['InstanceId'], 'InstanceType': instance['InstanceType'], 'State': instance['State']['Name']}
        # Add more resource types as needed
        logging.warning(f"Unsupported resource type for fetching config: {resource_type}")
        return {}
    except client.exceptions.NoSuchBucket as e:
        logging.error(f"S3 bucket '{resource_name}' not found in region '{region}': {e}")
        return {}
    except Exception as e:
        logging.error(f"Error fetching {resource_type} resource '{resource_name}' in region '{region}': {e}")
        return {}

def detect_drift(desired_config: dict, current_config: dict) -> dict:
    """
    Compares desired configuration with current configuration to detect drift.

    Args:
        desired_config (dict): The desired state of the resource.
        current_config (dict): The current state of the resource.

    Returns:
        dict: A report detailing detected differences.
    """
    drift_report = {}
    for key, desired_value in desired_config.items():
        current_value = current_config.get(key)
        if current_value != desired_value:
            drift_report[key] = {
                'desired': desired_value,
                'current': current_value,
                'status': 'DRIFTED'
            }
    if not drift_report and desired_config:
        return {'status': 'IN_SYNC'}
    elif not desired_config and not current_config:
        return {'status': 'NO_CONFIGS_TO_COMPARE'}
    elif not desired_config:
        return {'status': 'NO_DESIRED_CONFIG'}
    elif not current_config:
        return {'status': 'RESOURCE_NOT_FOUND_OR_ACCESSIBLE'}
    return drift_report

def load_iac_definition(file_path: str) -> dict:
    """
    Loads IaC definitions from a JSON file.

    Args:
        file_path (str): Path to the IaC definition file.

    Returns:
        dict: Parsed IaC definition.

    Raises:
        FileNotFoundError: If the file does not exist.
        json.JSONDecodeError: If the file content is not valid JSON.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"IaC definition file not found: {file_path}")
    with open(file_path, 'r') as f:
        return json.load(f)

def main():
    parser = argparse.ArgumentParser(
        description="Monitors AWS resources for configuration drift from IaC definitions and generates reconciliation reports."
    )
    parser.add_argument(
        '--iac-file', 
        type=str, 
        required=True, 
        help='Path to the IaC definition file (JSON format).'
    )
    parser.add_argument(
        '--region', 
        type=str, 
        default=os.environ.get('AWS_REGION', 'us-east-1'), 
        help='AWS region to operate in. Defaults to AWS_REGION environment variable or us-east-1.'
    )
    parser.add_argument(
        '--output-format', 
        type=str, 
        choices=['json', 'pretty-json'], 
        default='pretty-json', 
        help='Output format for the drift report.'
    )

    args = parser.parse_args()

    try:
        iac_definitions = load_iac_definition(args.iac_file)
    except (FileNotFoundError, json.JSONDecodeError) as e:
        logging.error(f"Failed to load IaC definition: {e}")
        exit(1)

    full_drift_report = {}
    for resource_id, desired_state in iac_definitions.items():
        resource_type = desired_state.get('Type')
        resource_name = desired_state.get('Name')

        if not resource_type or not resource_name:
            logging.warning(f"Skipping resource '{resource_id}' due to missing 'Type' or 'Name' in IaC definition.")
            continue

        logging.info(f"Checking {resource_type} '{resource_name}' for drift...")
        current_config = get_aws_resource_config(resource_type.lower(), resource_name, args.region)
        drift = detect_drift(desired_state.get('Properties', {}), current_config)
        
        if drift != {'status': 'IN_SYNC'}:
            full_drift_report[resource_id] = {
                'ResourceType': resource_type,
                'ResourceName': resource_name,
                'DriftDetails': drift
            }
        else:
            logging.info(f"Resource {resource_type} '{resource_name}' is IN_SYNC.")

    if full_drift_report:
        logging.info("--- Drift Detection Complete ---")
        if args.output_format == 'json':
            print(json.dumps(full_drift_report))
        else:
            print(json.dumps(full_drift_report, indent=4))
    else:
        logging.info("No drift detected for any monitored resources.")

if __name__ == "__main__":
    main()

