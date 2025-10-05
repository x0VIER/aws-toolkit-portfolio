
"""
GuardHawk - GuardDuty Findings Automation System

This script automates the processing of AWS GuardDuty findings, filters them based on severity,
and sends formatted notifications to various platforms like Slack, Microsoft Teams, or PagerDuty.
"""

import argparse
import os
import json
import logging
from datetime import datetime, timedelta
import requests

import boto3
from botocore.exceptions import ClientError

# --- Logging Setup --- #
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- AWS Boto3 Clients --- #
def get_aws_client(service_name: str, region_name: str):
    """
    Initializes and returns an AWS Boto3 client for the specified service and region.
    """
    try:
        return boto3.client(service_name, region_name=region_name)
    except ClientError as e:
        logger.error(f"AWS Client Error for {service_name} in {region_name}: {e}")
        raise
    except Exception as e:
        logger.error(f"Unexpected error initializing AWS client for {service_name} in {region_name}: {e}")
        raise

# --- GuardDuty Functions --- #
def get_guardduty_detector_ids(gd_client) -> list:
    """
    Retrieves all GuardDuty detector IDs in the current AWS account and region.
    """
    detector_ids = []
    try:
        paginator = gd_client.get_paginator('list_detectors')
        for page in paginator.paginate():
            detector_ids.extend(page.get('DetectorIds', []))
        logger.info(f"Found {len(detector_ids)} GuardDuty detectors.")
    except ClientError as e:
        logger.error(f"Error listing GuardDuty detectors: {e}")
    except Exception as e:
        logger.error(f"Unexpected error listing GuardDuty detectors: {e}")
    return detector_ids

def get_guardduty_findings(gd_client, detector_id: str, severity_threshold: float, hours_ago: int) -> list:
    """
    Fetches GuardDuty findings for a given detector ID, filtered by severity and time.
    """
    findings = []
    try:
        time_filter = (datetime.utcnow() - timedelta(hours=hours_ago)).isoformat() + "Z"

        paginator = gd_client.get_paginator('list_findings')
        finding_ids = []
        for page in paginator.paginate(
            DetectorId=detector_id,
            FindingCriteria={
                'Criterion': {
                    'severity': {
                        'Gte': severity_threshold
                    },
                    'updatedAt': {
                        'Gte': time_filter
                    }
                }
            },
            SortCriteria={
                'AttributeName': 'severity',
                'OrderBy': 'DESC'
            }
        ):
            finding_ids.extend(page.get('FindingIds', []))

        if not finding_ids:
            logger.info(f"No findings above severity {severity_threshold} in the last {hours_ago} hours for detector {detector_id}.")
            return []

        for i in range(0, len(finding_ids), 50):
            batch_ids = finding_ids[i:i+50]
            response = gd_client.get_findings(
                DetectorId=detector_id,
                FindingIds=batch_ids
            )
            findings.extend(response.get('Findings', []))

        logger.info(f"Fetched {len(findings)} findings for detector {detector_id}.")

    except ClientError as e:
        logger.error(f"Error fetching GuardDuty findings for detector {detector_id}: {e}")
    except Exception as e:
        logger.error(f"Unexpected error fetching GuardDuty findings for detector {detector_id}: {e}")
    return findings

def format_finding_for_notification(finding: dict) -> dict:
    """
    Formats a single GuardDuty finding into a human-readable dictionary for notifications.
    """
    title = finding.get('Title', 'N/A')
    description = finding.get('Description', 'N/A')
    severity = finding.get('Severity', 'N/A')
    finding_type = finding.get('Type', 'N/A')
    aws_account_id = finding.get('AccountId', 'N/A')
    region = finding.get('Region', 'N/A')
    updated_at = finding.get('UpdatedAt', 'N/A')
    id = finding.get('Id', 'N/A')

    resource_details = finding.get('Resource', {})
    resource_type = resource_details.get('ResourceType', 'N/A')
    instance_id = resource_details.get('InstanceDetails', {}).get('InstanceId', 'N/A')

    ip_address = 'N/A'
    user_name = 'N/A'
    principal_id = 'N/A'

    if resource_details.get('AccessKeyDetails'):
        user_name = resource_details.get('AccessKeyDetails', {}).get('UserName', 'N/A')
        principal_id = resource_details.get('AccessKeyDetails', {}).get('PrincipalId', 'N/A')
        ip_address = finding.get('Service', {}).get('Action', {}).get('AwsApiCallAction', {}).get('RemoteIpDetails', {}).get('IpAddressV4', 'N/A')

    elif resource_details.get('InstanceDetails'):
        ip_address = resource_details.get('InstanceDetails', {}).get('NetworkInterfaces', [{}])[0].get('PublicIp', 'N/A')

    guardduty_console_url = f"https://{region}.console.aws.amazon.com/guardduty/home?region={region}#/findings?search=id%3D{id}"

    return {
        'title': f"GuardDuty Alert: {title}",
        'description': description,
        'severity': severity,
        'type': finding_type,
        'account_id': aws_account_id,
        'region': region,
        'updated_at': updated_at,
        'finding_id': id,
        'resource_type': resource_type,
        'instance_id': instance_id,
        'ip_address': ip_address,
        'user_name': user_name,
        'principal_id': principal_id,
        'console_url': guardduty_console_url
    }

# --- Notification Functions --- #
def send_slack_notification(webhook_url: str, message: dict):
    """
    Sends a formatted message to Slack via a webhook.
    """
    if not webhook_url:
        logger.warning("Slack webhook URL not provided. Skipping Slack notification.")
        return

    fields = [
        {'type': 'mrkdwn', 'text': f"*Severity:* {message['severity']}"},
        {'type': 'mrkdwn', 'text': f"*Type:* {message['type']}"},
        {'type': 'mrkdwn', 'text': f"*Account ID:* {message['account_id']}"},
        {'type': 'mrkdwn', 'text': f"*Region:* {message['region']}"},
        {'type': 'mrkdwn', 'text': f"*Resource Type:* {message['resource_type']}"},
        {'type': 'mrkdwn', 'text': f"*Instance ID:* {message['instance_id']}"},
        {'type': 'mrkdwn', 'text': f"*IP Address:* {message['ip_address']}"},
        {'type': 'mrkdwn', 'text': f"*User Name:* {message['user_name']}"},
        {'type': 'mrkdwn', 'text': f"*Principal ID:* {message['principal_id']}"},
    ]

    slack_message = {
        'blocks': [
            {
                'type': 'header',
                'text': {
                    'type': 'plain_text',
                    'text': message['title'],
                    'emoji': True
                }
            },
            {
                'type': 'section',
                'fields': [field for field in fields if 'N/A' not in field['text']]
            },
            {
                'type': 'section',
                'text': {
                    'type': 'mrkdwn',
                    'text': f"{message['description']}\n\n<{message['console_url']}|View Finding in GuardDuty Console>"
                }
            }
        ]
    }

    try:
        response = requests.post(webhook_url, json=slack_message, timeout=10)
        response.raise_for_status()
        logger.info("Slack notification sent successfully.")
    except requests.exceptions.RequestException as e:
        logger.error(f"Error sending Slack notification: {e}")

def send_teams_notification(webhook_url: str, message: dict):
    """
    Sends a formatted message to Microsoft Teams via a webhook.
    """
    if not webhook_url:
        logger.warning("Teams webhook URL not provided. Skipping Teams notification.")
        return

    facts = [
        {'name': 'Severity', 'value': message['severity']},
        {'name': 'Type', 'value': message['type']},
        {'name': 'Account ID', 'value': message['account_id']},
        {'name': 'Region', 'value': message['region']},
        {'name': 'Resource Type', 'value': message['resource_type']},
        {'name': 'Instance ID', 'value': message['instance_id']},
        {'name': 'IP Address', 'value': message['ip_address']},
        {'name': 'User Name', 'value': message['user_name']},
        {'name': 'Principal ID', 'value': message['principal_id']},
        {'name': 'Updated At', 'value': message['updated_at']}
    ]

    teams_message = {
        '@type': 'MessageCard',
        '@context': 'http://schema.org/extensions',
        'summary': message['title'],
        'sections': [{
            'activityTitle': message['title'],
            'activitySubtitle': f"Severity: {message['severity']} | Type: {message['type']}",
            'facts': [fact for fact in facts if fact['value'] != 'N/A'],
            'text': message['description']
        }],
        'potentialAction': [{
            '@type': 'OpenUri',
            'name': 'View Finding in GuardDuty Console',
            'targets': [{'os': 'default', 'uri': message['console_url']}]
        }]
    }

    try:
        response = requests.post(webhook_url, json=teams_message, timeout=10)
        response.raise_for_status()
        logger.info("Microsoft Teams notification sent successfully.")
    except requests.exceptions.RequestException as e:
        logger.error(f"Error sending Microsoft Teams notification: {e}")

def send_pagerduty_notification(routing_key: str, message: dict):
    """
    Sends a formatted message to PagerDuty.
    """
    if not routing_key:
        logger.warning("PagerDuty routing key not provided. Skipping PagerDuty notification.")
        return

    severity_map = {
        'Low': 'info',
        'Medium': 'warning',
        'High': 'error',
        'Critical': 'critical'
    }
    pd_severity = 'info'
    if isinstance(message['severity'], (int, float)):
        if message['severity'] >= 8.0:
            pd_severity = 'critical'
        elif message['severity'] >= 7.0:
            pd_severity = 'error'
        elif message['severity'] >= 4.0:
            pd_severity = 'warning'

    pagerduty_event = {
        'routing_key': routing_key,
        'event_action': 'trigger',
        'payload': {
            'summary': message['title'],
            'source': 'GuardHawk',
            'severity': pd_severity,
            'component': 'AWS GuardDuty',
            'group': message['type'],
            'custom_details': message
        },
        'links': [
            {
                'href': message['console_url'],
                'text': 'View Finding in GuardDuty Console'
            }
        ]
    }

    pagerduty_url = "https://events.pagerduty.com/v2/enqueue"

    try:
        response = requests.post(pagerduty_url, json=pagerduty_event, timeout=10)
        response.raise_for_status()
        logger.info("PagerDuty notification sent successfully.")
    except requests.exceptions.RequestException as e:
        logger.error(f"Error sending PagerDuty notification: {e}")

# --- Main Logic --- #
def main():
    """
    Main function to parse arguments, fetch GuardDuty findings, and send notifications.
    """
    parser = argparse.ArgumentParser(description="GuardHawk: Automate GuardDuty finding notifications.")
    parser.add_argument('--region', type=str, default=os.environ.get('AWS_REGION', 'us-east-1'),
                        help='AWS region to operate in (default: us-east-1 or AWS_REGION env var).')
    parser.add_argument('--severity', type=float, default=4.0,
                        help='Minimum severity level to report findings (default: 4.0).')
    parser.add_argument('--hours-ago', type=int, default=24,
                        help='Look for findings created in the last N hours (default: 24).')
    parser.add_argument('--slack-webhook', type=str, help='Slack webhook URL for notifications.')
    parser.add_argument('--teams-webhook', type=str, help='Microsoft Teams webhook URL for notifications.')
    parser.add_argument('--pagerduty-routing-key', type=str, help='PagerDuty routing key for events.')

    args = parser.parse_args()

    try:
        gd_client = get_aws_client('guardduty', args.region)
    except Exception:
        logger.error("Failed to initialize GuardDuty client. Exiting.")
        return

    detector_ids = get_guardduty_detector_ids(gd_client)
    if not detector_ids:
        logger.warning(f"No GuardDuty detectors found in region {args.region}. Exiting.")
        return

    all_findings = []
    for detector_id in detector_ids:
        logger.info(f"Fetching findings for detector: {detector_id}")
        findings = get_guardduty_findings(gd_client, detector_id, args.severity, args.hours_ago)
        all_findings.extend(findings)

    if not all_findings:
        logger.info("No new GuardDuty findings above the specified severity threshold found.")
        return

    logger.info(f"Found {len(all_findings)} relevant GuardDuty findings.")

    for finding in all_findings:
        formatted_message = format_finding_for_notification(finding)

        if args.slack_webhook:
            send_slack_notification(args.slack_webhook, formatted_message)
        if args.teams_webhook:
            send_teams_notification(args.teams_webhook, formatted_message)
        if args.pagerduty_routing_key:
            send_pagerduty_notification(args.pagerduty_routing_key, formatted_message)

    logger.info("GuardHawk execution completed.")

if __name__ == '__main__':
    main()

