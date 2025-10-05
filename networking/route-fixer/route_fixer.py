

import argparse
import sys
import csv
import json
import re
from typing import List, Dict, Any, Optional

import boto3
from botocore.exceptions import ClientError

class RouteFixerError(Exception):
    """Custom exception for RouteFixer errors."""
    pass

class HostedZoneNotFoundError(RouteFixerError):
    """Exception raised when a hosted zone is not found."""
    pass

class RecordNotFoundError(RouteFixerError):
    """Exception raised when a record is not found."""
    pass

def get_route53_client(profile_name: Optional[str] = None, region_name: Optional[str] = None):
    """
    Initializes and returns a boto3 Route 53 client.

    Args:
        profile_name (str, optional): The AWS profile to use. Defaults to None.
        region_name (str, optional): The AWS region to use. Defaults to None.

    Returns:
        boto3.client: The Route 53 client.

    Raises:
        RouteFixerError: If there's an issue initializing the client.
    """
    try:
        session = boto3.Session(profile_name=profile_name, region_name=region_name)
        return session.client('route53')
    except ClientError as e:
        raise RouteFixerError(f"Failed to initialize AWS client: {e}")

def get_hosted_zone_id(client, zone_name: str) -> str:
    """
    Resolves a hosted zone ID from its name.

    Args:
        client: The boto3 Route 53 client.
        zone_name (str): The name of the hosted zone (e.g., 'example.com.').

    Returns:
        str: The ID of the hosted zone.

    Raises:
        HostedZoneNotFoundError: If the hosted zone is not found.
        RouteFixerError: For other AWS client errors.
    """
    # Ensure zone_name ends with a dot
    if not zone_name.endswith('.'):
        zone_name += '.'

    try:
        paginator = client.get_paginator('list_hosted_zones')
        for page in paginator.paginate():
            for zone in page['HostedZones']:
                if zone['Name'] == zone_name:
                    return zone['Id'].split('/')[-1]
        raise HostedZoneNotFoundError(f"Hosted zone '{zone_name}' not found.")
    except ClientError as e:
        raise RouteFixerError(f"Error listing hosted zones: {e}")

def list_hosted_zones(client):
    """
    Lists all hosted zones in the AWS account.

    Args:
        client: The boto3 Route 53 client.

    Returns:
        list: A list of dictionaries, each representing a hosted zone.

    Raises:
        RouteFixerError: For AWS client errors.
    """
    try:
        response = client.list_hosted_zones()
        return response['HostedZones']
    except ClientError as e:
        raise RouteFixerError(f"Error listing hosted zones: {e}")


# --- Health Check Functions ---

def create_health_check(client, hc_type: str, target: str, 
                        hc_config: Dict[str, Any], caller_reference: Optional[str] = None) -> Dict[str, Any]:
    """
    Creates a new Route 53 health check.

    Args:
        client: The boto3 Route 53 client.
        hc_type (str): The type of health check (e.g., 'HTTP', 'TCP', 'CALCULATED').
        target (str): The IP address or domain name to monitor.
        hc_config (Dict[str, Any]): A dictionary containing health check configuration parameters.
        caller_reference (str, optional): A unique string that identifies the request. Defaults to a generated UUID.

    Returns:
        Dict[str, Any]: The created health check details.

    Raises:
        RouteFixerError: If the health check creation fails.
    """
    if not caller_reference:
        import uuid
        caller_reference = str(uuid.uuid4())

    health_check_config = {
        'IPAddress': target if hc_type in ['HTTP', 'HTTPS', 'TCP'] else None,
        'FullyQualifiedDomainName': target if hc_type in ['HTTP_STR_MATCH', 'HTTPS_STR_MATCH'] else None,
        'Type': hc_type,
        'CallerReference': caller_reference,
        **hc_config
    }
    # Remove None values
    health_check_config = {k: v for k, v in health_check_config.items() if v is not None}

    try:
        response = client.create_health_check(
            CallerReference=caller_reference,
            HealthCheckConfig=health_check_config
        )
        return response['HealthCheck']
    except ClientError as e:
        raise RouteFixerError(f"Failed to create health check: {e}")

def delete_health_check(client, health_check_id: str):
    """
    Deletes an existing Route 53 health check.

    Args:
        client: The boto3 Route 53 client.
        health_check_id (str): The ID of the health check to delete.

    Raises:
        RouteFixerError: If the health check deletion fails.
    """
    try:
        client.delete_health_check(HealthCheckId=health_check_id)
        print(f"Health check '{health_check_id}' deleted successfully.")
    except ClientError as e:
        raise RouteFixerError(f"Failed to delete health check '{health_check_id}': {e}")

def list_health_checks(client) -> List[Dict[str, Any]]:
    """
    Lists all health checks in the AWS account.

    Args:
        client: The boto3 Route 53 client.

    Returns:
        List[Dict[str, Any]]: A list of health check configurations.

    Raises:
        RouteFixerError: For AWS client errors.
    """
    try:
        response = client.list_health_checks()
        return response['HealthChecks']
    except ClientError as e:
        raise RouteFixerError(f"Error listing health checks: {e}")


# --- Record Set Functions ---

def _change_resource_record_sets(client, hosted_zone_id: str, changes: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Helper function to execute a batch of changes to resource record sets.

    Args:
        client: The boto3 Route 53 client.
        hosted_zone_id (str): The ID of the hosted zone.
        changes (List[Dict[str, Any]]): A list of change dictionaries.

    Returns:
        Dict[str, Any]: The change information.

    Raises:
        RouteFixerError: If the change request fails.
    """
    try:
        response = client.change_resource_record_sets(
            HostedZoneId=hosted_zone_id,
            ChangeBatch={'Changes': changes}
        )
        return response['ChangeInfo']
    except ClientError as e:
        raise RouteFixerError(f"Failed to change resource record sets: {e}")

def create_record_set(
    client,
    hosted_zone_id: str,
    name: str,
    record_type: str,
    value: List[str],
    ttl: int,
    weight: Optional[int] = None,
    set_identifier: Optional[str] = None,
    health_check_id: Optional[str] = None,
    failover: Optional[str] = None
) -> Dict[str, Any]:
    """
    Creates a new resource record set.

    Args:
        client: The boto3 Route 53 client.
        hosted_zone_id (str): The ID of the hosted zone.
        name (str): The name of the record set (e.g., 'www.example.com.').
        record_type (str): The type of the record (e.g., 'A', 'CNAME', 'MX').
        value (List[str]): A list of record values.
        ttl (int): The time to live for the record set.
        weight (int, optional): The weight for weighted routing. Required for weighted records.
        set_identifier (str, optional): An identifier for a record in a group of records. Required for weighted, latency, failover, and geolocation records.
        health_check_id (str, optional): The ID of the health check to associate with this record.
        failover (str, optional): 'PRIMARY' or 'SECONDARY' for failover routing.

    Returns:
        Dict[str, Any]: The change information.

    Raises:
        RouteFixerError: If the record creation fails.
    """
    resource_records = [{'Value': v} for v in value]

    record_set = {
        'Name': name if name.endswith('.') else name + '.', # Ensure name ends with a dot
        'Type': record_type,
        'TTL': ttl,
        'ResourceRecords': resource_records,
    }

    if weight is not None:
        record_set['Weight'] = weight
    if set_identifier:
        record_set['SetIdentifier'] = set_identifier
    if health_check_id:
        record_set['HealthCheckId'] = health_check_id
    if failover:
        record_set['Failover'] = failover

    changes = [
        {
            'Action': 'CREATE',
            'ResourceRecordSet': record_set
        }
    ]
    return _change_resource_record_sets(client, hosted_zone_id, changes)

def update_record_set(
    client,
    hosted_zone_id: str,
    name: str,
    record_type: str,
    old_value: List[str],
    new_value: List[str],
    ttl: int,
    weight: Optional[int] = None,
    set_identifier: Optional[str] = None,
    health_check_id: Optional[str] = None,
    failover: Optional[str] = None
) -> Dict[str, Any]:
    """
    Updates an existing resource record set. This is done by deleting the old record
    and creating a new one in a single batch change.

    Args:
        client: The boto3 Route 53 client.
        hosted_zone_id (str): The ID of the hosted zone.
        name (str): The name of the record set.
        record_type (str): The type of the record.
        old_value (List[str]): The current value(s) of the record to be updated.
        new_value (List[str]): The new value(s) for the record.
        ttl (int): The time to live for the new record set.
        weight (int, optional): The weight for weighted routing.
        set_identifier (str, optional): An identifier for a record in a group of records.
        health_check_id (str, optional): The ID of the health check to associate with this record.
        failover (str, optional): 'PRIMARY' or 'SECONDARY' for failover routing.

    Returns:
        Dict[str, Any]: The change information.

    Raises:
        RouteFixerError: If the record update fails.
    """
    # Ensure name ends with a dot
    name = name if name.endswith('.') else name + '.'

    old_record_set = {
        'Name': name,
        'Type': record_type,
        'TTL': ttl, # TTL is required for DELETE action, assuming it's the same as new for simplicity
        'ResourceRecords': [{'Value': v} for v in old_value],
    }
    if set_identifier:
        old_record_set['SetIdentifier'] = set_identifier
    if weight is not None:
        old_record_set['Weight'] = weight
    if health_check_id:
        old_record_set['HealthCheckId'] = health_check_id
    if failover:
        old_record_set['Failover'] = failover

    new_record_set = {
        'Name': name,
        'Type': record_type,
        'TTL': ttl,
        'ResourceRecords': [{'Value': v} for v in new_value],
    }
    if weight is not None:
        new_record_set['Weight'] = weight
    if set_identifier:
        new_record_set['SetIdentifier'] = set_identifier
    if health_check_id:
        new_record_set['HealthCheckId'] = health_check_id
    if failover:
        new_record_set['Failover'] = failover

    changes = [
        {'Action': 'DELETE', 'ResourceRecordSet': old_record_set},
        {'Action': 'CREATE', 'ResourceRecordSet': new_record_set}
    ]
    return _change_resource_record_sets(client, hosted_zone_id, changes)

def delete_record_set(
    client,
    hosted_zone_id: str,
    name: str,
    record_type: str,
    value: List[str],
    ttl: int,
    weight: Optional[int] = None,
    set_identifier: Optional[str] = None,
    health_check_id: Optional[str] = None,
    failover: Optional[str] = None
) -> Dict[str, Any]:
    """
    Deletes an existing resource record set.

    Args:
        client: The boto3 Route 53 client.
        hosted_zone_id (str): The ID of the hosted zone.
        name (str): The name of the record set.
        record_type (str): The type of the record.
        value (List[str]): The value(s) of the record to be deleted.
        ttl (int): The time to live for the record set.
        weight (int, optional): The weight for weighted routing.
        set_identifier (str, optional): An identifier for a record in a group of records.
        health_check_id (str, optional): The ID of the health check to associate with this record.
        failover (str, optional): 'PRIMARY' or 'SECONDARY' for failover routing.

    Returns:
        Dict[str, Any]: The change information.

    Raises:
        RouteFixerError: If the record deletion fails.
    """
    # Ensure name ends with a dot
    name = name if name.endswith('.') else name + '.'

    record_set = {
        'Name': name,
        'Type': record_type,
        'TTL': ttl,
        'ResourceRecords': [{'Value': v} for v in value],
    }
    if set_identifier:
        record_set['SetIdentifier'] = set_identifier
    if weight is not None:
        record_set['Weight'] = weight
    if health_check_id:
        record_set['HealthCheckId'] = health_check_id
    if failover:
        record_set['Failover'] = failover

    changes = [
        {
            'Action': 'DELETE',
            'ResourceRecordSet': record_set
        }
    ]
    return _change_resource_record_sets(client, hosted_zone_id, changes)

def list_record_sets(client, hosted_zone_id: str) -> List[Dict[str, Any]]:
    """
    Lists all resource record sets for a given hosted zone.

    Args:
        client: The boto3 Route 53 client.
        hosted_zone_id (str): The ID of the hosted zone.

    Returns:
        List[Dict[str, Any]]: A list of resource record sets.

    Raises:
        RouteFixerError: For AWS client errors.
    """
    try:
        paginator = client.get_paginator('list_resource_record_sets')
        records = []
        for page in paginator.paginate(HostedZoneId=hosted_zone_id):
            records.extend(page['ResourceRecordSets'])
        return records
    except ClientError as e:
        raise RouteFixerError(f"Error listing record sets for zone '{hosted_zone_id}': {e}")

def bulk_update_record_sets(client, hosted_zone_id: str, file_path: str) -> Dict[str, Any]:
    """
    Performs bulk updates to resource record sets from a CSV or JSON file.

    The file should contain records with the following columns/keys:
    action (CREATE/UPSERT/DELETE), name, type, value, ttl, weight (optional),
    set_identifier (optional), health_check_id (optional), failover (optional).
    'value' can be a comma-separated string for multiple values.

    Args:
        client: The boto3 Route 53 client.
        hosted_zone_id (str): The ID of the hosted zone.
        file_path (str): Path to the CSV or JSON file containing record changes.

    Returns:
        Dict[str, Any]: The change information from the batch update.

    Raises:
        RouteFixerError: If the file is invalid or the bulk update fails.
    """
    changes = []
    try:
        with open(file_path, 'r') as f:
            if file_path.endswith('.csv'):
                reader = csv.DictReader(f)
                for row in reader:
                    action = row.pop('action').upper()
                    name = row.pop('name')
                    record_type = row.pop('type').upper()
                    value = [v.strip() for v in row.pop('value').split(',')]
                    ttl = int(row.pop('ttl'))

                    record_set = {
                        'Name': name if name.endswith('.') else name + '.', # Ensure name ends with a dot
                        'Type': record_type,
                        'TTL': ttl,
                        'ResourceRecords': [{'Value': v} for v in value],
                    }
                    if 'weight' in row and row['weight']:
                        record_set['Weight'] = int(row['weight'])
                    if 'set_identifier' in row and row['set_identifier']:
                        record_set['SetIdentifier'] = row['set_identifier']
                    if 'health_check_id' in row and row['health_check_id']:
                        record_set['HealthCheckId'] = row['health_check_id']
                    if 'failover' in row and row['failover']:
                        record_set['Failover'] = row['failover'].upper()
                    
                    changes.append({'Action': action, 'ResourceRecordSet': record_set})
            elif file_path.endswith('.json'):
                data = json.load(f)
                for item in data:
                    action = item.pop('action').upper()
                    name = item.pop('name')
                    record_type = item.pop('type').upper()
                    value = item.pop('value')
                    ttl = int(item.pop('ttl'))

                    record_set = {
                        'Name': name if name.endswith('.') else name + '.', # Ensure name ends with a dot
                        'Type': record_type,
                        'TTL': ttl,
                        'ResourceRecords': [{'Value': v} for v in value],
                    }
                    if 'weight' in item:
                        record_set['Weight'] = int(item['weight'])
                    if 'set_identifier' in item:
                        record_set['SetIdentifier'] = item['set_identifier']
                    if 'health_check_id' in item:
                        record_set['HealthCheckId'] = item['health_check_id']
                    if 'failover' in item:
                        record_set['Failover'] = item['failover'].upper()

                    changes.append({'Action': action, 'ResourceRecordSet': record_set})
            else:
                raise RouteFixerError("Unsupported file format. Please use .csv or .json.")
    except FileNotFoundError:
        raise RouteFixerError(f"Bulk update file not found: {file_path}")
    except (json.JSONDecodeError, csv.Error, KeyError, ValueError) as e:
        raise RouteFixerError(f"Error parsing bulk update file '{file_path}': {e}")

    if not changes:
        raise RouteFixerError("No valid changes found in the bulk update file.")

    return _change_resource_record_sets(client, hosted_zone_id, changes)


def main():
    parser = argparse.ArgumentParser(
        description='Automated Route 53 DNS management tool with health checks, failover, and bulk record updates.'
    )
    parser.add_argument('--profile', help='The AWS profile to use.')
    parser.add_argument('--region', help='The AWS region to use.')

    subparsers = parser.add_subparsers(dest='command', help='Available commands', required=True)

    # --- Hosted Zones --- 
    list_zones_parser = subparsers.add_parser('list-zones', help='List all hosted zones.')
    list_zones_parser.set_defaults(func=lambda args, client: print(json.dumps(list_hosted_zones(client), indent=2)))

    # --- Health Checks --- 
    hc_parser = subparsers.add_parser('health-checks', help='Manage Route 53 health checks.')
    hc_subparsers = hc_parser.add_subparsers(dest='hc_command', help='Health check commands', required=True)

    # Create Health Check
    hc_create_parser = hc_subparsers.add_parser('create', help='Create a new health check.')
    hc_create_parser.add_argument('--type', required=True, choices=['HTTP', 'HTTPS', 'HTTP_STR_MATCH', 'HTTPS_STR_MATCH', 'TCP', 'CLOUDWATCH_METRIC', 'CALCULATED'], help='Type of health check.')
    hc_create_parser.add_argument('--target', help='IP address or domain name to monitor. Required for HTTP, HTTPS, TCP, HTTP_STR_MATCH, HTTPS_STR_MATCH.')
    hc_create_parser.add_argument('--port', type=int, help='Port to monitor. Defaults to 80 for HTTP, 443 for HTTPS, otherwise required for TCP.')
    hc_create_parser.add_argument('--resource-path', help='Path to request. Required for HTTP, HTTPS, HTTP_STR_MATCH, HTTPS_STR_MATCH.')
    hc_create_parser.add_argument('--fqdn', help='Fully qualified domain name. Required for HTTP_STR_MATCH, HTTPS_STR_MATCH if target is IP.')
    hc_create_parser.add_argument('--search-string', help='String to search for in the response body. Required for HTTP_STR_MATCH, HTTPS_STR_MATCH.')
    hc_create_parser.add_argument('--inverted', action='store_true', help='Invert the health check status.')
    hc_create_parser.add_argument('--threshold', type=int, default=3, help='Number of consecutive health checks that must succeed or fail. Default is 3.')
    hc_create_parser.add_argument('--interval', type=int, default=30, help='The number of seconds between the time that Route 53 sends a health check request and the time it sends the next request. Default is 30.')
    hc_create_parser.add_argument('--regions', nargs='*', help='List of regions for latency health checks.')
    hc_create_parser.add_argument('--child-health-checks', nargs='*', help='List of child health check IDs for CALCULATED health checks.')
    hc_create_parser.add_argument('--child-health-checks-threshold', type=int, help='Threshold for CALCULATED health checks.')
    hc_create_parser.set_defaults(func=lambda args, client: handle_create_health_check(args, client))

    # Delete Health Check
    hc_delete_parser = hc_subparsers.add_parser('delete', help='Delete a health check.')
    hc_delete_parser.add_argument('--id', required=True, help='The ID of the health check to delete.')
    hc_delete_parser.set_defaults(func=lambda args, client: delete_health_check(client, args.id))

    # List Health Checks
    hc_list_parser = hc_subparsers.add_parser('list', help='List all health checks.')
    hc_list_parser.set_defaults(func=lambda args, client: print(json.dumps(list_health_checks(client), indent=2)))

    # --- Records --- 
    records_parser = subparsers.add_parser('records', help='Manage Route 53 resource record sets.')
    records_subparsers = records_parser.add_subparsers(dest='records_command', help='Record set commands', required=True)

    # List Records
    records_list_parser = records_subparsers.add_parser('list', help='List all record sets for a hosted zone.')
    records_list_parser.add_argument('--zone-name', help='The name of the hosted zone.')
    records_list_parser.add_argument('--zone-id', help='The ID of the hosted zone.')
    records_list_parser.set_defaults(func=lambda args, client: handle_list_records(args, client))

    # Create Record
    records_create_parser = records_subparsers.add_parser('create', help='Create a new record set.')
    records_create_parser.add_argument('--zone-name', help='The name of the hosted zone.')
    records_create_parser.add_argument('--zone-id', help='The ID of the hosted zone.')
    records_create_parser.add_argument('--name', required=True, help='The name of the record set.')
    records_create_parser.add_argument('--type', required=True, help='The type of the record (e.g., A, CNAME, MX).')
    records_create_parser.add_argument('--value', required=True, nargs='+', help='The value(s) of the record.')
    records_create_parser.add_argument('--ttl', type=int, default=300, help='The time to live for the record set. Default is 300 seconds.')
    records_create_parser.add_argument('--weight', type=int, help='The weight for weighted routing.')
    records_create_parser.add_argument('--set-identifier', help='An identifier for a record in a group of records.')
    records_create_parser.add_argument('--health-check-id', help='The ID of the health check to associate with this record.')
    records_create_parser.add_argument('--failover', choices=['PRIMARY', 'SECONDARY'], help='Failover routing type.')
    records_create_parser.set_defaults(func=lambda args, client: handle_create_record(args, client))

    # Update Record
    records_update_parser = records_subparsers.add_parser('update', help='Update an existing record set.')
    records_update_parser.add_argument('--zone-name', help='The name of the hosted zone.')
    records_update_parser.add_argument('--zone-id', help='The ID of the hosted zone.')
    records_update_parser.add_argument('--name', required=True, help='The name of the record set.')
    records_update_parser.add_argument('--type', required=True, help='The type of the record (e.g., A, CNAME, MX).')
    records_update_parser.add_argument('--old-value', required=True, nargs='+', help='The current value(s) of the record to be updated.')
    records_update_parser.add_argument('--new-value', required=True, nargs='+', help='The new value(s) for the record.')
    records_update_parser.add_argument('--ttl', type=int, default=300, help='The time to live for the new record set. Default is 300 seconds.')
    records_update_parser.add_argument('--weight', type=int, help='The weight for weighted routing.')
    records_update_parser.add_argument('--set-identifier', help='An identifier for a record in a group of records.')
    records_update_parser.add_argument('--health-check-id', help='The ID of the health check to associate with this record.')
    records_update_parser.add_argument('--failover', choices=['PRIMARY', 'SECONDARY'], help='Failover routing type.')
    records_update_parser.set_defaults(func=lambda args, client: handle_update_record(args, client))

    # Delete Record
    records_delete_parser = records_subparsers.add_parser('delete', help='Delete an existing record set.')
    records_delete_parser.add_argument('--zone-name', help='The name of the hosted zone.')
    records_delete_parser.add_argument('--zone-id', help='The ID of the hosted zone.')
    records_delete_parser.add_argument('--name', required=True, help='The name of the record set.')
    records_delete_parser.add_argument('--type', required=True, help='The type of the record (e.g., A, CNAME, MX).')
    records_delete_parser.add_argument('--value', required=True, nargs='+', help='The value(s) of the record to be deleted.')
    records_delete_parser.add_argument('--ttl', type=int, default=300, help='The time to live for the record set. Default is 300 seconds.')
    records_delete_parser.add_argument('--weight', type=int, help='The weight for weighted routing.')
    records_delete_parser.add_argument('--set-identifier', help='An identifier for a record in a group of records.')
    records_delete_parser.add_argument('--health-check-id', help='The ID of the health check to associate with this record.')
    records_delete_parser.add_argument('--failover', choices=['PRIMARY', 'SECONDARY'], help='Failover routing type.')
    records_delete_parser.set_defaults(func=lambda args, client: handle_delete_record(args, client))

    # Bulk Update Records
    records_bulk_update_parser = records_subparsers.add_parser('bulk-update', help='Perform bulk updates from a CSV or JSON file.')
    records_bulk_update_parser.add_argument('--zone-name', help='The name of the hosted zone.')
    records_bulk_update_parser.add_argument('--zone-id', help='The ID of the hosted zone.')
    records_bulk_update_parser.add_argument('--file', required=True, help='Path to the CSV or JSON file containing record changes.')
    records_bulk_update_parser.set_defaults(func=lambda args, client: handle_bulk_update_records(args, client))

    args = parser.parse_args()

    try:
        client = get_route53_client(args.profile, args.region)
        args.func(args, client)
    except RouteFixerError as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    except ClientError as e:
        print(f"AWS Client Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"An unexpected error occurred: {e}", file=sys.stderr)
        sys.exit(1)


# --- Handler Functions for CLI --- 

def handle_create_health_check(args, client):
    hc_config = {
        'HealthCheckVersion': 1,
        'FailureThreshold': args.threshold,
        'RequestInterval': args.interval,
        'Inverted': args.inverted
    }

    if args.type in ['HTTP', 'HTTPS', 'TCP']:
        if not args.target:
            raise RouteFixerError(f"--target is required for {args.type} health checks.")
        hc_config['IPAddress'] = args.target
        if args.port:
            hc_config['Port'] = args.port
        elif args.type == 'HTTP':
            hc_config['Port'] = 80
        elif args.type == 'HTTPS':
            hc_config['Port'] = 443

    if args.type in ['HTTP_STR_MATCH', 'HTTPS_STR_MATCH']:
        if not args.target and not args.fqdn:
            raise RouteFixerError(f"--target or --fqdn is required for {args.type} health checks.")
        if args.target:
            hc_config['IPAddress'] = args.target
        if args.fqdn:
            hc_config['FullyQualifiedDomainName'] = args.fqdn
        if not args.search_string:
            raise RouteFixerError(f"--search-string is required for {args.type} health checks.")
        hc_config['SearchString'] = args.search_string
        if args.port:
            hc_config['Port'] = args.port
        elif args.type == 'HTTP_STR_MATCH':
            hc_config['Port'] = 80
        elif args.type == 'HTTPS_STR_MATCH':
            hc_config['Port'] = 443
        if args.resource_path:
            hc_config['ResourcePath'] = args.resource_path

    if args.type == 'CLOUDWATCH_METRIC':
        raise RouteFixerError("CloudWatch Metric health checks are not yet supported via CLI.")
    
    if args.type == 'CALCULATED':
        if not args.child_health_checks:
            raise RouteFixerError("--child-health-checks is required for CALCULATED health checks.")
        if not args.child_health_checks_threshold:
            raise RouteFixerError("--child-health-checks-threshold is required for CALCULATED health checks.")
        hc_config['ChildHealthChecks'] = args.child_health_checks
        hc_config['ChildHealthChecksEvaluationsEnabled'] = True
        hc_config['HealthThreshold'] = args.child_health_checks_threshold

    if args.regions:
        hc_config['Regions'] = args.regions

    health_check = create_health_check(client, args.type, args.target or args.fqdn, hc_config)
    print(f"Health check '{health_check['Id']}' created successfully.")
    print(json.dumps(health_check, indent=2))

def handle_list_records(args, client):
    if not args.zone_name and not args.zone_id:
        raise RouteFixerError("Either --zone-name or --zone-id must be provided.")
    
    hosted_zone_id = args.zone_id
    if args.zone_name:
        hosted_zone_id = get_hosted_zone_id(client, args.zone_name)
    
    records = list_record_sets(client, hosted_zone_id)
    print(json.dumps(records, indent=2))

def handle_create_record(args, client):
    if not args.zone_name and not args.zone_id:
        raise RouteFixerError("Either --zone-name or --zone-id must be provided.")
    
    hosted_zone_id = args.zone_id
    if args.zone_name:
        hosted_zone_id = get_hosted_zone_id(client, args.zone_name)

    change_info = create_record_set(
        client, hosted_zone_id, args.name, args.type, args.value, args.ttl,
        weight=args.weight, set_identifier=args.set_identifier,
        health_check_id=args.health_check_id, failover=args.failover
    )
    print(f"Record '{args.name}' ({args.type}) created successfully.")
    print(json.dumps(change_info, indent=2))

def handle_update_record(args, client):
    if not args.zone_name and not args.zone_id:
        raise RouteFixerError("Either --zone-name or --zone-id must be provided.")
    
    hosted_zone_id = args.zone_id
    if args.zone_name:
        hosted_zone_id = get_hosted_zone_id(client, args.zone_name)

    change_info = update_record_set(
        client, hosted_zone_id, args.name, args.type, args.old_value, args.new_value, args.ttl,
        weight=args.weight, set_identifier=args.set_identifier,
        health_check_id=args.health_check_id, failover=args.failover
    )
    print(f"Record '{args.name}' ({args.type}) updated successfully.")
    print(json.dumps(change_info, indent=2))

def handle_delete_record(args, client):
    if not args.zone_name and not args.zone_id:
        raise RouteFixerError("Either --zone-name or --zone-id must be provided.")
    
    hosted_zone_id = args.zone_id
    if args.zone_name:
        hosted_zone_id = get_hosted_zone_id(client, args.zone_name)

    change_info = delete_record_set(
        client, hosted_zone_id, args.name, args.type, args.value, args.ttl,
        weight=args.weight, set_identifier=args.set_identifier,
        health_check_id=args.health_check_id, failover=args.failover
    )
    print(f"Record '{args.name}' ({args.type}) deleted successfully.")
    print(json.dumps(change_info, indent=2))

def handle_bulk_update_records(args, client):
    if not args.zone_name and not args.zone_id:
        raise RouteFixerError("Either --zone-name or --zone-id must be provided.")
    
    hosted_zone_id = args.zone_id
    if args.zone_name:
        hosted_zone_id = get_hosted_zone_id(client, args.zone_name)

    change_info = bulk_update_record_sets(client, hosted_zone_id, args.file)
    print(f"Bulk record update from '{args.file}' initiated successfully.")
    print(json.dumps(change_info, indent=2))


if __name__ == '__main__':
    main()

