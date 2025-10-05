
import argparse
import boto3
from botocore.exceptions import ClientError
from datetime import datetime, timedelta
import os

class MetricsHub:
    """
    MetricsHub: A centralized platform for aggregating custom CloudWatch metrics
    from multiple AWS accounts and regions.
    """

    def __init__(self, aws_profile=None, region_name=\'us-east-1\'):
        """
        Initializes the MetricsHub client.

        Args:
            aws_profile (str): The AWS profile to use from ~/.aws/credentials. If None, uses default.
            region_name (str): The AWS region to connect to. Defaults to \'us-east-1\'.
        """
        self.aws_profile = aws_profile
        self.region_name = region_name
        self.session = self._get_aws_session()
        self.cloudwatch_client = self._get_cloudwatch_client()

    def _get_aws_session(self):
        """
        Helper method to get a boto3 session, potentially with a specific profile.

        Returns:
            boto3.Session: A boto3 session object.
        """
        if self.aws_profile:
            return boto3.Session(profile_name=self.aws_profile, region_name=self.region_name)
        else:
            return boto3.Session(region_name=self.region_name)

    def _get_cloudwatch_client(self):
        """
        Helper method to get a boto3 CloudWatch client using the established session.

        Returns:
            boto3.client: A boto3 CloudWatch client.
        """
        try:
            return self.session.client(\'cloudwatch\')
        except ClientError as e:
            print(f"Error creating CloudWatch client for profile {self.aws_profile} in {self.region_name}: {e}")
            raise

    def get_metric_statistics(self, namespace, metric_name, dimensions=None, start_time=None, end_time=None, period=300, statistic=\'Average\'):
        """
        Retrieves custom CloudWatch metric statistics.

        Args:
            namespace (str): The namespace of the custom metric.
            metric_name (str): The name of the custom metric.
            dimensions (list): A list of dictionaries for metric dimensions. E.g., [{\'Name\': \'InstanceId\', \'Value\': \'i-1234567890abcdef0\'}].
            start_time (datetime): The start time for the metric data. Defaults to 1 hour ago.
            end_time (datetime): The end time for the metric data. Defaults to now.
            period (int): The granularity, in seconds, of the returned data points. Defaults to 300 (5 minutes).
            statistic (str): The statistic to apply to the metric data. Defaults to \'Average\'.

        Returns:
            list: A list of dictionaries containing metric data points.
        """
        if start_time is None:
            start_time = datetime.utcnow() - timedelta(hours=1)
        if end_time is None:
            end_time = datetime.utcnow()

        try:
            response = self.cloudwatch_client.get_metric_statistics(
                Namespace=namespace,
                MetricName=metric_name,
                Dimensions=dimensions if dimensions else [],
                StartTime=start_time,
                EndTime=end_time,
                Period=period,
                Statistics=[statistic]
            )
            return response.get(\'Datapoints\', [])
        except ClientError as e:
            print(f"Error fetching metrics for {namespace}/{metric_name} in {self.region_name} (Profile: {self.aws_profile}): {e}")
            return []

    def list_metrics(self, namespace=None, metric_name=None):
        """
        Lists available CloudWatch metrics.

        Args:
            namespace (str, optional): The namespace to filter metrics by.
            metric_name (str, optional): The metric name to filter metrics by.

        Returns:
            list: A list of dictionaries containing metric metadata.
        """
        metrics = []
        paginator = self.cloudwatch_client.get_paginator(\'list_metrics\')
        try:
            for response in paginator.paginate(Namespace=namespace, MetricName=metric_name):
                metrics.extend(response.get(\'Metrics\', []))
            return metrics
        except ClientError as e:
            print(f"Error listing metrics in {self.region_name} (Profile: {self.aws_profile}): {e}")
            return []

def main():
    parser = argparse.ArgumentParser(description=\'MetricsHub: Centralized CloudWatch metrics aggregation.\')
    parser.add_argument(\'--profile\', type=str, help=\'AWS profile to use (e.g., default, dev, prod).\
                                                If not specified, uses environment variables or default profile.\')
    parser.add_argument(\'--regions\', type=str, default=\'us-east-1\', help=\'Comma-separated list of AWS regions to operate in.\')
    parser.add_argument(\'--action\', type=str, required=True, choices=[\'get-statistics\', \'list-metrics\'],
                        help=\'Action to perform: get-statistics or list-metrics.\')
    parser.add_argument(\'--namespace\', type=str, help=\'CloudWatch metric namespace.\')
    parser.add_argument(\'--metric-name\', type=str, help=\'CloudWatch metric name.\')
    parser.add_argument(\'--dimensions\', type=str, help=\'JSON string of metric dimensions. E.g., \'[{"Name":"InstanceId","Value":"i-123"}]\'.\')
    parser.add_argument(\'--start-time\
', type=str, help=\'Start time for metrics (YYYY-MM-DDTHH:MM:SSZ). Defaults to 1 hour ago.\')
    parser.add_argument(\'--end-time\
', type=str, help=\'End time for metrics (YYYY-MM-DDTHH:MM:SSZ). Defaults to now.\')
    parser.add_argument(\'--period\
', type=int, default=300, help=\'Granularity of data points in seconds. Defaults to 300 (5 minutes).\
')
    parser.add_argument(\'--statistic\
', type=str, default=\'Average\', help=\'Statistic to apply (e.g., Average, Sum, Maximum, Minimum). Defaults to Average.\')

    args = parser.parse_args()

    regions = [r.strip() for r in args.regions.split(\,\')]

    all_results = {}

    for region in regions:
        print(f"\n--- Processing Region: {region} (Profile: {args.profile if args.profile else \'default\'}) ---")
        try:
            metrics_hub = MetricsHub(aws_profile=args.profile, region_name=region)

            if args.action == \'get-statistics\':
                if not args.namespace or not args.metric_name:
                    print("Error: --namespace and --metric-name are required for get-statistics action.")
                    continue

                start_time_dt = datetime.fromisoformat(args.start_time.replace(\'Z\', \'+00:00\')) if args.start_time else None
                end_time_dt = datetime.fromisoformat(args.end_time.replace(\'Z\', \'+00:00\')) if args.end_time else None
                dimensions_list = json.loads(args.dimensions) if args.dimensions else None

                metrics_data = metrics_hub.get_metric_statistics(
                    namespace=args.namespace,
                    metric_name=args.metric_name,
                    dimensions=dimensions_list,
                    start_time=start_time_dt,
                    end_time=end_time_dt,
                    period=args.period,
                    statistic=args.statistic
                )
                if metrics_data:
                    print(f"Retrieved {len(metrics_data)} data points for {args.namespace}/{args.metric_name}:")
                    for data_point in metrics_data:
                        print(data_point)
                    all_results[f\'{region}-{args.profile if args.profile else \'default\'}-statistics\'] = metrics_data
                else:
                    print("No metrics data found.")

            elif args.action == \'list-metrics\':
                metrics_list = metrics_hub.list_metrics(namespace=args.namespace, metric_name=args.metric_name)
                if metrics_list:
                    print(f"Found {len(metrics_list)} metrics:")
                    for metric in metrics_list:
                        print(f"  Namespace: {metric.get(\'Namespace\')}, Name: {metric.get(\'MetricName\')}, Dimensions: {metric.get(\'Dimensions\')}")
                    all_results[f\'{region}-{args.profile if args.profile else \'default\'}-list\'] = metrics_list
                else:
                    print("No metrics found.")

        except Exception as e:
            print(f"An error occurred in region {region} (Profile: {args.profile if args.profile else \'default\'}): {e}")

    # Optional: Further processing or aggregation of all_results can be done here.
    # For now, we just print them as they are processed per region/profile.

if __name__ == \'__main__\':
    import json # Import json here for dimensions parsing
    main()

