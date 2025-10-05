#!/usr/bin/env python3

"""
AutoScaler Pro - Intelligent auto-scaling manager for EC2 and ECS.

This tool provides command-line utilities to manage auto-scaling for AWS EC2 Auto Scaling Groups
and ECS Services based on custom metrics and predictive algorithms.
"""

import argparse
import boto3
import logging
import sys
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    stream=sys.stdout
)
logger = logging.getLogger(__name__)

class AutoScalerPro:
    """
    Manages intelligent auto-scaling for AWS EC2 Auto Scaling Groups and ECS Services.
    """

    def __init__(self, region_name=None):
        """
        Initializes the AutoScalerPro with AWS clients.

        Args:
            region_name (str, optional): The AWS region to operate in. Defaults to None,
                                         which means boto3 will use its default resolution chain.
        """
        try:
            self.ec2_client = boto3.client('ec2', region_name=region_name)
            self.autoscaling_client = boto3.client('autoscaling', region_name=region_name)
            self.ecs_client = boto3.client('ecs', region_name=region_name)
            self.cloudwatch_client = boto3.client('cloudwatch', region_name=region_name)
            logger.info(f"AutoScalerPro initialized for region: {region_name or 'default'}")
        except Exception as e:
            logger.error(f"Failed to initialize AWS clients: {e}")
            sys.exit(1)

    def _get_metric_data(self, namespace, metric_name, dimensions, statistic, period, start_time, end_time):
        """
        Retrieves metric data from AWS CloudWatch.

        Args:
            namespace (str): The namespace for the metric.
            metric_name (str): The name of the metric.
            dimensions (list): A list of dictionaries for metric dimensions.
            statistic (str): The statistic to apply to the metric data (e.g., 'Average', 'Sum').
            period (int): The granularity of the returned data points, in seconds.
            start_time (datetime): The start of the time range to retrieve data for.
            end_time (datetime): The end of the time range to retrieve data for.

        Returns:
            list: A list of data points, or an empty list if no data is found.
        """
        try:
            response = self.cloudwatch_client.get_metric_statistics(
                Namespace=namespace,
                MetricName=metric_name,
                Dimensions=dimensions,
                StartTime=start_time,
                EndTime=end_time,
                Period=period,
                Statistics=[statistic]
            )
            datapoints = response.get('Datapoints', [])
            logger.debug(f"Retrieved {len(datapoints)} datapoints for {metric_name}")
            return sorted(datapoints, key=lambda x: x['Timestamp'])
        except Exception as e:
            logger.error(f"Error retrieving CloudWatch metric data: {e}")
            return []

    def _predict_capacity_moving_average(self, datapoints, look_back_periods=5):
        """
        Predicts future capacity using a simple moving average of historical data.

        Args:
            datapoints (list): A list of CloudWatch datapoints.
            look_back_periods (int): Number of periods to average for prediction.

        Returns:
            float: The predicted metric value.
        """
        if not datapoints or len(datapoints) < look_back_periods:
            logger.warning("Not enough historical data for moving average prediction. Returning last known value.")
            return datapoints[-1]['Average'] if datapoints else 0.0

        recent_values = [dp['Average'] for dp in datapoints[-look_back_periods:]]
        prediction = sum(recent_values) / len(recent_values)
        logger.debug(f"Predicted capacity using moving average: {prediction}")
        return prediction

    def _make_scaling_decision(self, current_value, predicted_value, scale_up_threshold, scale_down_threshold, cooldown_period_minutes=5):
        """
        Determines the scaling action based on current and predicted metric values.

        Args:
            current_value (float): The most recent metric value.
            predicted_value (float): The predicted future metric value.
            scale_up_threshold (float): The threshold above which to scale up.
            scale_down_threshold (float): The threshold below which to scale down.
            cooldown_period_minutes (int): Cooldown period in minutes to prevent rapid scaling.

        Returns:
            str: 'scale_up', 'scale_down', or 'no_action'.
        """
        # For simplicity, we'll use a basic decision logic. In a real-world scenario,
        # this would involve more complex state management and cooldown checks.
        # For now, we'll assume external cooldowns are handled by ASG/ECS service.

        if predicted_value > scale_up_threshold:
            logger.info(f"Predicted value ({predicted_value:.2f}) is above scale-up threshold ({scale_up_threshold}).")
            return 'scale_up'
        elif predicted_value < scale_down_threshold:
            logger.info(f"Predicted value ({predicted_value:.2f}) is below scale-down threshold ({scale_down_threshold}).")
            return 'scale_down'
        else:
            logger.info(f"Predicted value ({predicted_value:.2f}) is within thresholds (up: {scale_up_threshold}, down: {scale_down_threshold}). No action.")
            return 'no_action'

    def scale_ec2_asg(self, asg_name, metric_name, namespace, statistic, period, scale_up_threshold, scale_down_threshold, adjustment_type, adjustment_value, region_name=None):
        """
        Manages scaling for an EC2 Auto Scaling Group.

        Args:
            asg_name (str): The name of the Auto Scaling Group.
            metric_name (str): The CloudWatch metric name (e.g., 'CPUUtilization').
            namespace (str): The CloudWatch metric namespace (e.g., 'AWS/EC2').
            statistic (str): The statistic to use (e.g., 'Average').
            period (int): The period in seconds for metric data points.
            scale_up_threshold (float): Metric value to trigger scale-up.
            scale_down_threshold (float): Metric value to trigger scale-down.
            adjustment_type (str): Type of adjustment ('ChangeInCapacity', 'ExactCapacity', 'PercentChangeInCapacity').
            adjustment_value (int): The value to adjust capacity by.
            region_name (str, optional): AWS region. Defaults to None.
        """
        logger.info(f"Processing EC2 ASG: {asg_name} with metric: {metric_name}")

        end_time = datetime.utcnow()
        start_time = end_time - timedelta(minutes=30) # Look back 30 minutes for metrics

        dimensions = [{'Name': 'AutoScalingGroupName', 'Value': asg_name}]
        datapoints = self._get_metric_data(namespace, metric_name, dimensions, statistic, period, start_time, end_time)

        if not datapoints:
            logger.warning(f"No metric data found for ASG '{asg_name}'. Skipping scaling decision.")
            return

        current_value = datapoints[-1][statistic]
        predicted_value = self._predict_capacity_moving_average(datapoints)
        scaling_action = self._make_scaling_decision(current_value, predicted_value, scale_up_threshold, scale_down_threshold)

        try:
            response = self.autoscaling_client.describe_auto_scaling_groups(AutoScalingGroupNames=[asg_name])
            if not response['AutoScalingGroups']:
                logger.error(f"Auto Scaling Group '{asg_name}' not found.")
                return

            asg = response['AutoScalingGroups'][0]
            current_desired = asg['DesiredCapacity']
            min_capacity = asg['MinSize']
            max_capacity = asg['MaxSize']

            new_desired = current_desired

            if scaling_action == 'scale_up':
                if adjustment_type == 'ChangeInCapacity':
                    new_desired = min(max_capacity, current_desired + adjustment_value)
                elif adjustment_type == 'ExactCapacity':
                    new_desired = min(max_capacity, adjustment_value)
                elif adjustment_type == 'PercentChangeInCapacity':
                    new_desired = min(max_capacity, int(current_desired * (1 + adjustment_value / 100)))
                logger.info(f"Scaling up ASG '{asg_name}' from {current_desired} to {new_desired}.")
            elif scaling_action == 'scale_down':
                if adjustment_type == 'ChangeInCapacity':
                    new_desired = max(min_capacity, current_desired - adjustment_value)
                elif adjustment_type == 'ExactCapacity':
                    new_desired = max(min_capacity, adjustment_value)
                elif adjustment_type == 'PercentChangeInCapacity':
                    new_desired = max(min_capacity, int(current_desired * (1 - adjustment_value / 100)))
                logger.info(f"Scaling down ASG '{asg_name}' from {current_desired} to {new_desired}.")
            else:
                logger.info(f"No scaling action required for ASG '{asg_name}'. Current desired: {current_desired}.")
                return

            if new_desired != current_desired:
                self.autoscaling_client.set_desired_capacity(
                    AutoScalingGroupName=asg_name,
                    DesiredCapacity=new_desired,
                    HonorCooldown=False # Set to True in production if ASG cooldown is sufficient
                )
                logger.info(f"Successfully updated desired capacity for ASG '{asg_name}' to {new_desired}.")
            else:
                logger.info(f"Desired capacity for ASG '{asg_name}' remains {current_desired}.")

        except Exception as e:
            logger.error(f"Error scaling EC2 ASG '{asg_name}': {e}")

    def scale_ecs_service(self, cluster_name, service_name, metric_name, namespace, statistic, period, scale_up_threshold, scale_down_threshold, adjustment_value, region_name=None):
        """
        Manages scaling for an ECS Service.

        Args:
            cluster_name (str): The name of the ECS cluster.
            service_name (str): The name of the ECS service.
            metric_name (str): The CloudWatch metric name (e.g., 'CPUUtilization').
            namespace (str): The CloudWatch metric namespace (e.g., 'AWS/ECS').
            statistic (str): The statistic to use (e.g., 'Average').
            period (int): The period in seconds for metric data points.
            scale_up_threshold (float): Metric value to trigger scale-up.
            scale_down_threshold (float): Metric value to trigger scale-down.
            adjustment_value (int): The number of tasks to adjust by.
            region_name (str, optional): AWS region. Defaults to None.
        """
        logger.info(f"Processing ECS Service: {service_name} in cluster: {cluster_name} with metric: {metric_name}")

        end_time = datetime.utcnow()
        start_time = end_time - timedelta(minutes=30) # Look back 30 minutes for metrics

        dimensions = [
            {'Name': 'ClusterName', 'Value': cluster_name},
            {'Name': 'ServiceName', 'Value': service_name}
        ]
        datapoints = self._get_metric_data(namespace, metric_name, dimensions, statistic, period, start_time, end_time)

        if not datapoints:
            logger.warning(f"No metric data found for ECS service '{service_name}'. Skipping scaling decision.")
            return

        current_value = datapoints[-1][statistic]
        predicted_value = self._predict_capacity_moving_average(datapoints)
        scaling_action = self._make_scaling_decision(current_value, predicted_value, scale_up_threshold, scale_down_threshold)

        try:
            response = self.ecs_client.describe_services(cluster=cluster_name, services=[service_name])
            if not response['services']:
                logger.error(f"ECS Service '{service_name}' not found in cluster '{cluster_name}'.")
                return

            service = response['services'][0]
            current_desired = service['desiredCount']
            # ECS services don't have explicit min/max like ASG, but we can define logical bounds
            # For simplicity, we'll assume a min of 1 and a max of current_desired + 10 (arbitrary) or a configured max.
            # In a real scenario, these would be configured.
            min_capacity = 1 # Example minimum
            max_capacity = current_desired + 10 # Example maximum, should be configurable

            new_desired = current_desired

            if scaling_action == 'scale_up':
                new_desired = min(max_capacity, current_desired + adjustment_value)
                logger.info(f"Scaling up ECS service '{service_name}' from {current_desired} to {new_desired}.")
            elif scaling_action == 'scale_down':
                new_desired = max(min_capacity, current_desired - adjustment_value)
                logger.info(f"Scaling down ECS service '{service_name}' from {current_desired} to {new_desired}.")
            else:
                logger.info(f"No scaling action required for ECS service '{service_name}'. Current desired: {current_desired}.")
                return

            if new_desired != current_desired:
                self.ecs_client.update_service(
                    cluster=cluster_name,
                    service=service_name,
                    desiredCount=new_desired
                )
                logger.info(f"Successfully updated desired task count for ECS service '{service_name}' to {new_desired}.")
            else:
                logger.info(f"Desired task count for ECS service '{service_name}' remains {current_desired}.")

        except Exception as e:
            logger.error(f"Error scaling ECS service '{service_name}': {e}")

def main():
    """
    Main function to parse arguments and execute AutoScaler Pro actions.
    """
    parser = argparse.ArgumentParser(
        description='AutoScaler Pro: Intelligent auto-scaling manager for EC2 and ECS.',
        formatter_class=argparse.RawTextHelpFormatter
    )

    parser.add_argument('--region', type=str, help='AWS region (e.g., us-east-1). Defaults to environment/config.')
    parser.add_argument('--debug', action='store_true', help='Enable debug logging.')

    subparsers = parser.add_subparsers(dest='service_type', help='Type of AWS service to scale.')

    # EC2 Auto Scaling Group sub-parser
    ec2_parser = subparsers.add_parser('ec2', help='Manage EC2 Auto Scaling Groups.')
    ec2_parser.add_argument('--asg-name', required=True, help='Name of the EC2 Auto Scaling Group.')
    ec2_parser.add_argument('--metric-name', default='CPUUtilization', help='CloudWatch metric name (e.g., CPUUtilization).')
    ec2_parser.add_argument('--namespace', default='AWS/EC2', help='CloudWatch metric namespace (e.g., AWS/EC2).')
    ec2_parser.add_argument('--statistic', default='Average', help='CloudWatch statistic (e.g., Average, Sum).')
    ec2_parser.add_argument('--period', type=int, default=300, help='Period in seconds for metric data points (e.g., 300 for 5 minutes).')
    ec2_parser.add_argument('--scale-up-threshold', type=float, required=True, help='Metric value to trigger scale-up.')
    ec2_parser.add_argument('--scale-down-threshold', type=float, required=True, help='Metric value to trigger scale-down.')
    ec2_parser.add_argument('--adjustment-type', default='ChangeInCapacity', choices=['ChangeInCapacity', 'ExactCapacity', 'PercentChangeInCapacity'],
                            help='Type of capacity adjustment for ASG.')
    ec2_parser.add_argument('--adjustment-value', type=int, default=1, help='Value to adjust capacity by (e.g., number of instances).')
    ec2_parser.set_defaults(func=lambda args: AutoScalerPro(args.region).scale_ec2_asg(
        asg_name=args.asg_name,
        metric_name=args.metric_name,
        namespace=args.namespace,
        statistic=args.statistic,
        period=args.period,
        scale_up_threshold=args.scale_up_threshold,
        scale_down_threshold=args.scale_down_threshold,
        adjustment_type=args.adjustment_type,
        adjustment_value=args.adjustment_value
    ))

    # ECS Service sub-parser
    ecs_parser = subparsers.add_parser('ecs', help='Manage ECS Services.')
    ecs_parser.add_argument('--cluster-name', required=True, help='Name of the ECS cluster.')
    ecs_parser.add_argument('--service-name', required=True, help='Name of the ECS service.')
    ecs_parser.add_argument('--metric-name', default='CPUUtilization', help='CloudWatch metric name (e.g., CPUUtilization).')
    ecs_parser.add_argument('--namespace', default='AWS/ECS', help='CloudWatch metric namespace (e.g., AWS/ECS).')
    ecs_parser.add_argument('--statistic', default='Average', help='CloudWatch statistic (e.g., Average, Sum).')
    ecs_parser.add_argument('--period', type=int, default=300, help='Period in seconds for metric data points (e.g., 300 for 5 minutes).')
    ecs_parser.add_argument('--scale-up-threshold', type=float, required=True, help='Metric value to trigger scale-up.')
    ecs_parser.add_argument('--scale-down-threshold', type=float, required=True, help='Metric value to trigger scale-down.')
    ecs_parser.add_argument('--adjustment-value', type=int, default=1, help='Number of tasks to adjust by.')
    ecs_parser.set_defaults(func=lambda args: AutoScalerPro(args.region).scale_ecs_service(
        cluster_name=args.cluster_name,
        service_name=args.service_name,
        metric_name=args.metric_name,
        namespace=args.namespace,
        statistic=args.statistic,
        period=args.period,
        scale_up_threshold=args.scale_up_threshold,
        scale_down_threshold=args.scale_down_threshold,
        adjustment_value=args.adjustment_value
    ))

    args = parser.parse_args()

    if args.debug:
        logger.setLevel(logging.DEBUG)

    if hasattr(args, 'func'):
        args.func(args)
    else:
        parser.print_help()

if __name__ == '__main__':
    main()

