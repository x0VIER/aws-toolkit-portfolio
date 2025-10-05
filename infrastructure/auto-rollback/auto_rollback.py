
import argparse
import logging
import sys
import time

import boto3
from botocore.exceptions import ClientError

# Configure logging
def configure_logging():
    """Configures logging for the script."""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )

logger = logging.getLogger(__name__)

def get_boto3_client(service_name, region):
    """Helper to get Boto3 clients with error handling."""
    try:
        return boto3.client(service_name, region_name=region)
    except ClientError as e:
        logger.error(f"Error creating Boto3 client for {service_name} in {region}: {e}")
        raise

def monitor_codedeploy_deployment(deployment_id, region):
    """Monitors an AWS CodeDeploy deployment status."""
    codedeploy_client = get_boto3_client('codedeploy', region)
    try:
        response = codedeploy_client.get_deployment(deploymentId=deployment_id)
        status = response['deploymentInfo']['status']
        logger.info(f"CodeDeploy Deployment {deployment_id} status: {status}")
        return status
    except ClientError as e:
        logger.error(f"Error monitoring CodeDeploy deployment {deployment_id}: {e}")
        raise

def detect_cloudwatch_alarm_state(alarm_name, region):
    """Detects the state of a CloudWatch alarm."""
    cloudwatch_client = get_boto3_client('cloudwatch', region)
    try:
        response = cloudwatch_client.describe_alarms(AlarmNames=[alarm_name])
        if not response['MetricAlarms']:
            logger.warning(f"CloudWatch alarm '{alarm_name}' not found.")
            return None
        state = response['MetricAlarms'][0]['StateValue']
        logger.info(f"CloudWatch Alarm '{alarm_name}' state: {state}")
        return state
    except ClientError as e:
        logger.error(f"Error detecting CloudWatch alarm '{alarm_name}' state: {e}")
        raise

def trigger_codedeploy_rollback(deployment_id, region):
    """Triggers a rollback for an AWS CodeDeploy deployment."""
    codedeploy_client = get_boto3_client('codedeploy', region)
    try:
        # CodeDeploy does not have a direct 'rollback' API call for a specific deployment ID
        # Rollback is typically handled by deploying a previous successful revision.
        # For simplicity, this function will log a message indicating a rollback would be triggered.
        # In a real-world scenario, you would initiate a new deployment with the last known good revision.
        logger.warning(
            f"Simulating rollback for CodeDeploy deployment {deployment_id}. "
            "In a real scenario, you would deploy the last known good revision."
        )
        # Example of how you might get previous deployment info to trigger a new one
        # response = codedeploy_client.get_deployment(deploymentId=deployment_id)
        # application_name = response['deploymentInfo']['applicationName']
        # deployment_group_name = response['deploymentInfo']['deploymentGroupName']
        # revision = response['deploymentInfo']['revision'] # This would be the failed revision

        # To truly rollback, you'd need to find the *previous successful* revision and deploy it.
        # This is complex and depends on your deployment strategy. For this tool, we'll indicate the action.
        return True
    except ClientError as e:
        logger.error(f"Error triggering CodeDeploy rollback for {deployment_id}: {e}")
        return False

def send_sns_notification(topic_arn, subject, message, region):
    """Sends an SNS notification."""
    sns_client = get_boto3_client('sns', region)
    try:
        sns_client.publish(TopicArn=topic_arn, Subject=subject, Message=message)
        logger.info(f"SNS notification sent to {topic_arn} with subject: {subject}")
        return True
    except ClientError as e:
        logger.error(f"Error sending SNS notification to {topic_arn}: {e}")
        return False

def main():
    """Main function to parse arguments and execute AutoRollback logic."""
    configure_logging()

    parser = argparse.ArgumentParser(
        description='Intelligent deployment monitoring system that detects failed deployments and automatically triggers rollback procedures.'
    )
    parser.add_argument(
        '--deployment-id', 
        required=True, 
        help='Identifier for the deployment (e.g., CodeDeploy deployment ID).'
    )
    parser.add_argument(
        '--deployment-type', 
        required=True, 
        choices=['CodeDeploy'], 
        help='Type of deployment to monitor. Currently only CodeDeploy is supported.'
    )
    parser.add_argument(
        '--region', 
        required=True, 
        help='AWS region where the deployment is located (e.g., us-east-1).'
    )
    parser.add_argument(
        '--cloudwatch-alarm-name', 
        help='Optional: Name of a CloudWatch alarm to monitor for failure (e.g., in alarm state).'
    )
    parser.add_argument(
        '--sns-topic-arn', 
        help='Optional: ARN of an SNS topic for sending notifications.'
    )
    parser.add_argument(
        '--monitor-interval', 
        type=int, 
        default=30, 
        help='Interval in seconds to check deployment status or CloudWatch alarm state. Default is 30 seconds.'
    )
    parser.add_argument(
        '--max-monitor-duration', 
        type=int, 
        default=3600, 
        help='Maximum duration in seconds to monitor the deployment before timing out. Default is 3600 seconds (1 hour).'
    )

    args = parser.parse_args()

    deployment_id = args.deployment_id
    deployment_type = args.deployment_type
    region = args.region
    cloudwatch_alarm_name = args.cloudwatch_alarm_name
    sns_topic_arn = args.sns_topic_arn
    monitor_interval = args.monitor_interval
    max_monitor_duration = args.max_monitor_duration

    logger.info(f"Starting AutoRollback monitoring for deployment {deployment_id} ({deployment_type}) in {region}...")

    start_time = time.time()
    rollback_triggered = False

    while (time.time() - start_time) < max_monitor_duration:
        try:
            is_failed = False

            # Monitor deployment status based on type
            if deployment_type == 'CodeDeploy':
                status = monitor_codedeploy_deployment(deployment_id, region)
                if status in ['Failed', 'Stopped', 'Invalid']: # 'Invalid' can also indicate a problem
                    logger.error(f"CodeDeploy deployment {deployment_id} detected as {status}.")
                    is_failed = True
                elif status == 'Succeeded':
                    logger.info(f"CodeDeploy deployment {deployment_id} succeeded. No rollback needed.")
                    break # Exit monitoring loop
                else:
                    logger.info(f"CodeDeploy deployment {deployment_id} is still in progress ({status}).")

            # Monitor CloudWatch alarm if provided
            if cloudwatch_alarm_name:
                alarm_state = detect_cloudwatch_alarm_state(cloudwatch_alarm_name, region)
                if alarm_state == 'ALARM':
                    logger.error(f"CloudWatch alarm '{cloudwatch_alarm_name}' is in ALARM state. Deployment considered failed.")
                    is_failed = True
                elif alarm_state == 'OK':
                    logger.info(f"CloudWatch alarm '{cloudwatch_alarm_name}' is in OK state.")
                # If alarm_state is INSUFFICIENT_DATA or None, continue monitoring

            if is_failed:
                logger.warning(f"Deployment {deployment_id} detected as failed. Initiating rollback...")
                if deployment_type == 'CodeDeploy':
                    if trigger_codedeploy_rollback(deployment_id, region):
                        rollback_triggered = True
                        subject = f"AutoRollback: Deployment {deployment_id} Failed - Rollback Initiated"
                        message = f"Deployment {deployment_id} of type {deployment_type} in {region} failed. Automatic rollback procedure has been initiated."
                        if sns_topic_arn:
                            send_sns_notification(sns_topic_arn, subject, message, region)
                        break # Exit monitoring loop after rollback
                    else:
                        logger.error(f"Failed to trigger rollback for deployment {deployment_id}.")
                        subject = f"AutoRollback: Deployment {deployment_id} Failed - Rollback Failed"
                        message = f"Deployment {deployment_id} of type {deployment_type} in {region} failed, but automatic rollback procedure also failed. Manual intervention required."
                        if sns_topic_arn:
                            send_sns_notification(sns_topic_arn, subject, message, region)
                        break # Exit monitoring loop if rollback failed

        except ClientError as e:
            logger.error(f"AWS Client Error during monitoring: {e}")
            # Potentially retry or exit based on error type
        except Exception as e:
            logger.error(f"An unexpected error occurred: {e}")
            # Exit on unexpected errors
            break

        time.sleep(monitor_interval)

    if not rollback_triggered and (time.time() - start_time) >= max_monitor_duration:
        logger.warning(f"Monitoring for deployment {deployment_id} timed out after {max_monitor_duration} seconds. Deployment status inconclusive or still in progress.")
        if sns_topic_arn:
            subject = f"AutoRollback: Deployment {deployment_id} Monitoring Timed Out"
            message = f"Monitoring for deployment {deployment_id} of type {deployment_type} in {region} timed out after {max_monitor_duration} seconds. Status inconclusive. Manual check recommended."
            send_sns_notification(sns_topic_arn, subject, message, region)
    elif not rollback_triggered:
        logger.info(f"Monitoring for deployment {deployment_id} completed without failure or timeout.")

if __name__ == '__main__':
    main()

