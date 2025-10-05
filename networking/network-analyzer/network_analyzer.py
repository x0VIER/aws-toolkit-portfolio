
import argparse
import boto3
import datetime
import collections
import json

def get_cloudwatch_logs_client():
    """Initializes and returns a boto3 CloudWatch Logs client."""
    return boto3.client('logs')

def get_ec2_client():
    """Initializes and returns a boto3 EC2 client."""
    return boto3.client('ec2')

def list_vpcs(ec2_client):
    """Lists all available VPCs in the AWS account.

    Args:
        ec2_client: Boto3 EC2 client.

    Returns:
        list: A list of dictionaries containing VPC IDs and their names.
    """
    vpcs = []
    try:
        response = ec2_client.describe_vpcs()
        for vpc in response.get('Vpcs', []):
            vpc_name = 'N/A'
            for tag in vpc.get('Tags', []):
                if tag['Key'] == 'Name':
                    vpc_name = tag['Value']
                    break
            vpcs.append({'VpcId': vpc['VpcId'], 'Name': vpc_name})
    except Exception as e:
        print(f"Error listing VPCs: {e}")
    return vpcs

def list_flow_logs(ec2_client, vpc_id=None):
    """Lists existing VPC Flow Logs.

    Args:
        ec2_client: Boto3 EC2 client.
        vpc_id (str, optional): Filter flow logs by VPC ID. Defaults to None.

    Returns:
        list: A list of dictionaries containing flow log details.
    """
    flow_logs = []
    try:
        filters = []
        if vpc_id:
            filters.append({'Name': 'resource-id', 'Values': [vpc_id]})

        response = ec2_client.describe_flow_logs(Filters=filters)
        for fl in response.get('FlowLogs', []):
            flow_logs.append(fl)
    except Exception as e:
        print(f"Error listing flow logs: {e}")
    return flow_logs

def get_flow_log_events(logs_client, log_group_name, start_time, end_time, filter_pattern=None):
    """Retrieves flow log events from CloudWatch Logs.

    Args:
        logs_client: Boto3 CloudWatch Logs client.
        log_group_name (str): The name of the CloudWatch Logs log group.
        start_time (int): Start time in milliseconds since epoch.
        end_time (int): End time in milliseconds since epoch.
        filter_pattern (str, optional): A filter pattern to apply. Defaults to None.

    Returns:
        list: A list of flow log events.
    """
    events = []
    try:
        paginator = logs_client.get_paginator('filter_log_events')
        response_iterator = paginator.paginate(
            logGroupName=log_group_name,
            startTime=start_time,
            endTime=end_time,
            filterPattern=filter_pattern
        )
        for page in response_iterator:
            for event in page.get('events', []):
                events.append(event['message'])
    except logs_client.exceptions.ResourceNotFoundException:
        print(f"Error: Log group '{log_group_name}' not found.")
    except Exception as e:
        print(f"Error retrieving log events: {e}")
    return events

def parse_flow_log_event(event_message):
    """Parses a single VPC Flow Log event message.

    Args:
        event_message (str): The raw flow log event message.

    Returns:
        dict: A dictionary of parsed flow log fields, or None if parsing fails.
    """
    # Default VPC Flow Log format fields (version 2 or higher)
    # For more details: https://docs.aws.amazon.com/vpc/latest/userguide/flow-log-records-versions.html
    fields = [
        'version', 'account-id', 'interface-id', 'srcaddr', 'dstaddr', 'srcport', 'dstport',
        'protocol', 'packets', 'bytes', 'start', 'end', 'action', 'log-status', 'vpc-id',
        'subnet-id', 'instance-id', 'tcp-flags', 'type', 'pkt-srcaddr', 'pkt-dstaddr',
        'region', 'az-id', 'sublocation-type', 'sublocation-id', 'flow-direction',
        'traffic-path'
    ]
    values = event_message.split(' ')
    if len(values) != len(fields):
        # Handle cases where the log format might be different or incomplete
        # For simplicity, we'll just return None, but more robust error handling could be added
        return None

    parsed_event = dict(zip(fields, values))
    # Convert relevant fields to int for easier analysis
    for key in ['srcport', 'dstport', 'packets', 'bytes', 'start', 'end', 'version']:
        if key in parsed_event and parsed_event[key].isdigit():
            parsed_event[key] = int(parsed_event[key])
    return parsed_event

def analyze_flow_logs(events):
    """Analyzes parsed flow log events to provide insights.

    Args:
        events (list): A list of parsed flow log event dictionaries.

    Returns:
        dict: A dictionary containing various analysis results.
    """
    if not events:
        return {"message": "No flow log events to analyze.", "top_talkers": [], "traffic_summary": {}}

    # Initialize counters and aggregators
    top_talkers_bytes = collections.defaultdict(int)
    top_talkers_packets = collections.defaultdict(int)
    protocol_distribution = collections.defaultdict(int)
    action_distribution = collections.defaultdict(int)
    total_bytes = 0
    total_packets = 0
    unique_sources = set()
    unique_destinations = set()

    for event in events:
        if event is None: # Skip malformed events
            continue

        src_ip = event.get('srcaddr')
        dst_ip = event.get('dstaddr')
        bytes_sent = event.get('bytes', 0)
        packets_sent = event.get('packets', 0)
        protocol = event.get('protocol')
        action = event.get('action')

        if src_ip and dst_ip:
            top_talkers_bytes[f"{src_ip} -> {dst_ip}"] += bytes_sent
            top_talkers_packets[f"{src_ip} -> {dst_ip}"] += packets_sent
            unique_sources.add(src_ip)
            unique_destinations.add(dst_ip)

        if protocol:
            protocol_distribution[protocol] += bytes_sent
        if action:
            action_distribution[action] += 1

        total_bytes += bytes_sent
        total_packets += packets_sent

    # Sort top talkers
    sorted_top_talkers_bytes = sorted(top_talkers_bytes.items(), key=lambda item: item[1], reverse=True)[:10]
    sorted_top_talkers_packets = sorted(top_talkers_packets.items(), key=lambda item: item[1], reverse=True)[:10]

    # Convert protocol numbers to names if possible (basic mapping)
    protocol_names = {
        '6': 'TCP',
        '17': 'UDP',
        '1': 'ICMP',
        '50': 'ESP',
        '51': 'AH',
        '132': 'SCTP'
    }
    named_protocol_distribution = {protocol_names.get(p, p): b for p, b in protocol_distribution.items()}

    return {
        "total_events": len(events),
        "total_bytes": total_bytes,
        "total_packets": total_packets,
        "unique_source_ips": len(unique_sources),
        "unique_destination_ips": len(unique_destinations),
        "top_talkers_by_bytes": sorted_top_talkers_bytes,
        "top_talkers_by_packets": sorted_top_talkers_packets,
        "protocol_distribution_by_bytes": named_protocol_distribution,
        "action_distribution": action_distribution,
    }

def main():
    parser = argparse.ArgumentParser(
        description="Analyze AWS VPC Flow Logs to provide insights into network traffic."
    )
    parser.add_argument('--vpc-id', help='Optional: Filter flow logs by a specific VPC ID.')
    parser.add_argument('--log-group-name', required=True, help='The CloudWatch Logs log group name where flow logs are stored.')
    parser.add_argument('--start-time', required=True, help='Start time for analysis (e.g., "2023-01-01 00:00:00").')
    parser.add_argument('--end-time', required=True, help='End time for analysis (e.g., "2023-01-01 23:59:59").')
    parser.add_argument('--filter-pattern', help='Optional: CloudWatch Logs filter pattern (e.g., "[version, account_id, ..., action=ACCEPT]").')
    parser.add_argument('--list-vpcs', action='store_true', help='List all available VPCs and exit.')
    parser.add_argument('--list-flow-logs', action='store_true', help='List existing flow logs and exit.')

    args = parser.parse_args()

    ec2_client = get_ec2_client()
    logs_client = get_cloudwatch_logs_client()

    if args.list_vpcs:
        print("\nAvailable VPCs:")
        vpcs = list_vpcs(ec2_client)
        if vpcs:
            for vpc in vpcs:
                print(f"  VPC ID: {vpc['VpcId']}, Name: {vpc['Name']}")
        else:
            print("  No VPCs found.")
        return

    if args.list_flow_logs:
        print("\nExisting VPC Flow Logs:")
        flow_logs = list_flow_logs(ec2_client, args.vpc_id)
        if flow_logs:
            for fl in flow_logs:
                print(f"  Flow Log ID: {fl['FlowLogId']}")
                print(f"    Resource ID: {fl['ResourceId']}")
                print(f"    Traffic Type: {fl['TrafficType']}")
                print(f"    Log Destination Type: {fl['LogDestinationType']}")
                print(f"    Log Destination: {fl['LogDestination']}")
                print(f"    Log Group Name: {fl.get('LogGroupName', 'N/A')}")
                print(f"    Status: {fl['FlowLogStatus']}")
                print("\n")
        else:
            print("  No flow logs found matching criteria.")
        return

    try:
        start_dt = datetime.datetime.strptime(args.start_time, "%Y-%m-%d %H:%M:%S")
        end_dt = datetime.datetime.strptime(args.end_time, "%Y-%m-%d %H:%M:%S")
        start_millis = int(start_dt.timestamp() * 1000)
        end_millis = int(end_dt.timestamp() * 1000)
    except ValueError:
        print("Error: Invalid date/time format. Please use YYYY-MM-DD HH:MM:SS.")
        return

    print(f"\nRetrieving flow log events from '{args.log_group_name}' between {args.start_time} and {args.end_time}...")
    events = get_flow_log_events(logs_client, args.log_group_name, start_millis, end_millis, args.filter_pattern)

    if not events:
        print("No events found for the specified criteria.")
        return

    print(f"Successfully retrieved {len(events)} raw events. Parsing and analyzing...")
    parsed_events = [parse_flow_log_event(event) for event in events]
    # Filter out None values from malformed events
    parsed_events = [event for event in parsed_events if event is not None]

    if not parsed_events:
        print("No valid events could be parsed for analysis.")
        return

    analysis_results = analyze_flow_logs(parsed_events)

    print("\n--- VPC Flow Log Analysis Results ---")
    print(f"Total Events Processed: {analysis_results['total_events']}")
    print(f"Total Bytes Transferred: {analysis_results['total_bytes']:,} bytes")
    print(f"Total Packets Transferred: {analysis_results['total_packets']:,} packets")
    print(f"Unique Source IPs: {analysis_results['unique_source_ips']}")
    print(f"Unique Destination IPs: {analysis_results['unique_destination_ips']}")

    print("\nTop 10 Talkers (by Bytes):")
    if analysis_results['top_talkers_by_bytes']:
        for talker, bytes_val in analysis_results['top_talkers_by_bytes']:
            print(f"  {talker}: {bytes_val:,} bytes")
    else:
        print("  N/A")

    print("\nTop 10 Talkers (by Packets):")
    if analysis_results['top_talkers_by_packets']:
        for talker, packets_val in analysis_results['top_talkers_by_packets']:
            print(f"  {talker}: {packets_val:,} packets")
    else:
        print("  N/A")

    print("\nProtocol Distribution (by Bytes):")
    if analysis_results['protocol_distribution_by_bytes']:
        for proto, bytes_val in analysis_results['protocol_distribution_by_bytes'].items():
            print(f"  {proto}: {bytes_val:,} bytes")
    else:
        print("  N/A")

    print("\nAction Distribution:")
    if analysis_results['action_distribution']:
        for action, count in analysis_results['action_distribution'].items():
            print(f"  {action}: {count} events")
    else:
        print("  N/A")

    print("\n--- End of Analysis ---")

if __name__ == '__main__':
    main()

