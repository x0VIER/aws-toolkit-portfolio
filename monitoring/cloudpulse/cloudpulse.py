
import argparse
import boto3
import json
import sys
from datetime import datetime, timedelta
from botocore.exceptions import ClientError

class CloudPulse:
    """CloudPulse: A tool to retrieve and display real-time AWS infrastructure metrics.

    This class provides methods to interact with AWS CloudWatch to fetch metrics
    for various AWS services like EC2, Lambda, S3, and RDS. It leverages Boto3,
    the AWS SDK for Python, to communicate with AWS APIs.
    """

    def __init__(self, region_name=\'us-east-1\'):
        """Initializes the CloudPulse client with a specified AWS region.

        Args:
            region_name (str): The AWS region to connect to. Defaults to 'us-east-1'.

        Raises:
            ClientError: If there is an issue initializing Boto3 clients (e.g., invalid credentials).
        """
        self.region_name = region_name
        try:
            self.cloudwatch_client = boto3.client(\'cloudwatch\', region_name=self.region_name)
            self.ec2_client = boto3.client(\'ec2\', region_name=self.region_name)
            self.lambda_client = boto3.client(\'lambda\', region_name=self.region_name)
            self.s3_client = boto3.client(\'s3\', region_name=self.region_name)
            self.rds_client = boto3.client(\'rds\', region_name=self.region_name)
            print(f"CloudPulse initialized for region: {self.region_name}")
        except ClientError as e:
            print(f"Error initializing AWS clients in region {self.region_name}: {e}", file=sys.stderr)
            sys.exit(1)
        except Exception as e:
            print(f"An unexpected error occurred during client initialization: {e}", file=sys.stderr)
            sys.exit(1)

    def _get_metric_statistics(self, namespace, metric_name, dimensions, start_time, end_time, period, statistic=\'Average\'):
        """Helper method to fetch metric statistics from AWS CloudWatch.

        Args:
            namespace (str): The namespace for the metric (e.g., 'AWS/EC2').
            metric_name (str): The name of the metric (e.g., 'CPUUtilization').
            dimensions (list): A list of dictionaries defining the dimensions for the metric.
            start_time (datetime): The start time for the metric data.
            end_time (datetime): The end time for the metric data.
            period (int): The granularity (in seconds) of the returned data points.
            statistic (str): The statistic to apply to the metric data (e.g., 'Average', 'Sum').

        Returns:
            list: A list of dictionaries, each representing a data point for the requested metric.
                  Returns an empty list if an error occurs or no data is found.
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
            # Sort datapoints by timestamp for consistent output
            datapoints = sorted(response.get(\'Datapoints\', []), key=lambda x: x[\'Timestamp\'])
            return datapoints
        except ClientError as e:
            print(f"CloudWatch Client Error fetching {metric_name} for {namespace}: {e}", file=sys.stderr)
            return []
        except Exception as e:
            print(f"An unexpected error occurred fetching {metric_name} for {namespace}: {e}", file=sys.stderr)
            return []

    def get_ec2_metrics(self, instance_id, start_time, end_time, period=300):
        """Retrieves key EC2 metrics for a given instance ID.

        Args:
            instance_id (str): The ID of the EC2 instance (e.g., 'i-0abcdef1234567890').
            start_time (datetime): The start time for the metric data.
            end_time (datetime): The end time for the metric data.
            period (int): The granularity (in seconds) of the returned data points. Defaults to 300.

        Returns:
            dict: A dictionary containing various EC2 metrics. Each key represents a metric name,
                  and its value is a list of data points.
        """
        metrics = {}
        dimensions = [{\'Name\': \'InstanceId\', \'Value\': instance_id}]

        # CPU Utilization: Percentage of allocated EC2 compute units that are currently in use on the instance.
        metrics[\'CPUUtilization\'] = self._get_metric_statistics(
            \'AWS/EC2\', \'CPUUtilization\', dimensions, start_time, end_time, period
        )

        # Network In: The number of bytes received on all network interfaces by the instance.
        metrics[\'NetworkIn\'] = self._get_metric_statistics(
            \'AWS/EC2\', \'NetworkIn\', dimensions, start_time, end_time, period, statistic=\'Sum\'
        )

        # Network Out: The number of bytes sent out on all network interfaces by the instance.
        metrics[\'NetworkOut\'] = self._get_metric_statistics(
            \'AWS/EC2\', \'NetworkOut\', dimensions, start_time, end_time, period, statistic=\'Sum\'
        )

        return metrics

    def get_lambda_metrics(self, function_name, start_time, end_time, period=300):
        """Retrieves key Lambda metrics for a given function name.

        Args:
            function_name (str): The name of the Lambda function.
            start_time (datetime): The start time for the metric data.
            end_time (datetime): The end time for the metric data.
            period (int): The granularity (in seconds) of the returned data points. Defaults to 300.

        Returns:
            dict: A dictionary containing various Lambda metrics.
        """
        metrics = {}
        dimensions = [{\'Name\': \'FunctionName\', \'Value\': function_name}]

        # Invocations: The number of times the Lambda function was invoked.
        metrics[\'Invocations\'] = self._get_metric_statistics(
            \'AWS/Lambda\', \'Invocations\', dimensions, start_time, end_time, period, statistic=\'Sum\'
        )

        # Errors: The number of invocations that resulted in a function error.
        metrics[\'Errors\'] = self._get_metric_statistics(
            \'AWS/Lambda\', \'Errors\', dimensions, start_time, end_time, period, statistic=\'Sum\'
        )

        # Duration: The amount of time that your function code spends processing an event.
        metrics[\'Duration\'] = self._get_metric_statistics(
            \'AWS/Lambda\', \'Duration\', dimensions, start_time, end_time, period, statistic=\'Average\'
        )

        # Throttles: The number of throttled invocations.
        metrics[\'Throttles\'] = self._get_metric_statistics(
            \'AWS/Lambda\', \'Throttles\', dimensions, start_time, end_time, period, statistic=\'Sum\'
        )

        return metrics

    def get_s3_metrics(self, bucket_name, start_time, end_time, period=300):
        """Retrieves key S3 metrics for a given bucket name.

        Note: S3 metrics often require specific dimensions like StorageType.

        Args:
            bucket_name (str): The name of the S3 bucket.
            start_time (datetime): The start time for the metric data.
            end_time (datetime): The end time for the metric data.
            period (int): The granularity (in seconds) of the returned data points. Defaults to 300.

        Returns:
            dict: A dictionary containing various S3 metrics.
        """
        metrics = {}
        # For S3, 'StandardStorage' is a common dimension for BucketSizeBytes and NumberOfObjects
        dimensions_storage = [{\'Name\': \'BucketName\', \'Value\': bucket_name}, {\'Name\': \'StorageType\', \'Value\': \'StandardStorage\'}, {\'Name\': \'FilterId\', \'Value\': \'EntireBucket\'}]
        dimensions_requests = [{\'Name\': \'BucketName\', \'Value\': bucket_name}, {\'Name\': \'FilterId\', \'Value\': \'EntireBucket\'}]

        # BucketSizeBytes: The amount of data in the bucket in the STANDARD storage class.
        metrics[\'BucketSizeBytes\'] = self._get_metric_statistics(
            \'AWS/S3\', \'BucketSizeBytes\', dimensions_storage, start_time, end_time, period, statistic=\'Average\'
        )

        # NumberOfObjects: The total number of objects stored in the bucket in the STANDARD storage class.
        metrics[\'NumberOfObjects\'] = self._get_metric_statistics(
            \'AWS/S3\', \'NumberOfObjects\', dimensions_storage, start_time, end_time, period, statistic=\'Average\'
        )

        # AllRequests: The total number of all requests made to the bucket.
        metrics[\'AllRequests\'] = self._get_metric_statistics(
            \'AWS/S3\', \'AllRequests\', dimensions_requests, start_time, end_time, period, statistic=\'Sum\'
        )

        return metrics

    def get_rds_metrics(self, db_instance_identifier, start_time, end_time, period=300):
        """Retrieves key RDS metrics for a given DB instance identifier.

        Args:
            db_instance_identifier (str): The identifier of the RDS DB instance.
            start_time (datetime): The start time for the metric data.
            end_time (datetime): The end time for the metric data.
            period (int): The granularity (in seconds) of the returned data points. Defaults to 300.

        Returns:
            dict: A dictionary containing various RDS metrics.
        """
        metrics = {}
        dimensions = [{\'Name\': \'DBInstanceIdentifier\', \'Value\': db_instance_identifier}]

        # CPUUtilization: The percentage of CPU utilization for the DB instance.
        metrics[\'CPUUtilization\'] = self._get_metric_statistics(
            \'AWS/RDS\', \'CPUUtilization\', dimensions, start_time, end_time, period
        )

        # DatabaseConnections: The number of client connections to the database.
        metrics[\'DatabaseConnections\'] = self._get_metric_statistics(
            \'AWS/RDS\', \'DatabaseConnections\', dimensions, start_time, end_time, period, statistic=\'Average\'
        )

        # FreeStorageSpace: The amount of available storage space for the DB instance.
        metrics[\'FreeStorageSpace\'] = self._get_metric_statistics(
            \'AWS/RDS\', \'FreeStorageSpace\', dimensions, start_time, end_time, period, statistic=\'Average\'
        )

        # ReadIOPS: The average number of disk read I/O operations per second.
        metrics[\'ReadIOPS\'] = self._get_metric_statistics(
            \'AWS/RDS\', \'ReadIOPS\', dimensions, start_time, end_time, period, statistic=\'Average\'
        )

        # WriteIOPS: The average number of disk write I/O operations per second.
        metrics[\'WriteIOPS\'] = self._get_metric_statistics(
            \'AWS/RDS\', \'WriteIOPS\', dimensions, start_time, end_time, period, statistic=\'Average\'
        )

        return metrics

    def get_all_metrics(self, service_type, resource_id, start_time, end_time, period=300):
        """Aggregates metrics based on service type and resource ID.

        This method acts as a dispatcher, calling the appropriate service-specific
        metric retrieval method based on the `service_type`.

        Args:
            service_type (str): The type of AWS service (e.g., 'ec2', 'lambda', 's3', 'rds').
            resource_id (str): The identifier of the resource to monitor.
            start_time (datetime): The start time for the metric data.
            end_time (datetime): The end time for the metric data.
            period (int): The granularity (in seconds) of the returned data points. Defaults to 300.

        Returns:
            dict: A dictionary containing all relevant metrics for the specified service and resource.
                  Returns an empty dictionary if the service type is unsupported.
        """
        print(f"Fetching {service_type} metrics for {resource_id} from {start_time} to {end_time} with period {period}s...")
        if service_type == \'ec2\':
            return self.get_ec2_metrics(resource_id, start_time, end_time, period)
        elif service_type == \'lambda\':
            return self.get_lambda_metrics(resource_id, start_time, end_time, period)
        elif service_type == \'s3\':
            return self.get_s3_metrics(resource_id, start_time, end_time, period)
        elif service_type == \'rds\':
            return self.get_rds_metrics(resource_id, start_time, end_time, period)
        else:
            print(f"Unsupported service type: {service_type}", file=sys.stderr)
            return {}

def main():
    """Main function to parse arguments and execute CloudPulse operations."""
    parser = argparse.ArgumentParser(
        description=\'CloudPulse: Real-time AWS infrastructure dashboard data collector.\',
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument(
        \'--region\', 
        type=str, 
        default=\'us-east-1\', 
        help=\'AWS region (e.g., us-east-1). Defaults to us-east-1.\'
    )
    parser.add_argument(
        \'--service\', 
        type=str, 
        required=True, 
        choices=[\'ec2\', \'lambda\', \'s3\', \'rds\'],
        help=\'AWS service to monitor:\n  - ec2: EC2 instance metrics\n  - lambda: Lambda function metrics\n  - s3: S3 bucket metrics\n  - rds: RDS database instance metrics\'
    )
    parser.add_argument(
        \'--resource-id\', 
        type=str, 
        required=True,
        help=\'ID of the resource to monitor:\n  - EC2: Instance ID (e.g., i-xxxxxxxxxxxxxxxxx)\n  - Lambda: Function Name (e.g., my-function)\n  - S3: Bucket Name (e.g., my-unique-bucket)\n  - RDS: DB Instance Identifier (e.g., my-database-instance)\'
    )
    parser.add_argument(
        \'--start-time\', 
        type=str, 
        help=\'Start time for metrics in UTC (e.g., "2023-10-01 10:00:00").\nDefaults to 1 hour ago from end-time.\'
    )
    parser.add_argument(
        \'--end-time\', 
        type=str, 
        help=\'End time for metrics in UTC (e.g., "2023-10-01 11:00:00").\nDefaults to current UTC time.\'
    )
    parser.add_argument(
        \'--period\', 
        type=int, 
        default=300, 
        help=\'Period in seconds for metric aggregation (e.g., 60, 300, 3600).\nMust be a multiple of 60. Defaults to 300 (5 minutes).\'
    )

    args = parser.parse_args()

    # Validate and parse time arguments
    try:
        end_time = datetime.utcnow() if not args.end_time else datetime.strptime(args.end_time, \'%Y-%m-%d %H:%M:%S\')
        start_time = end_time - timedelta(hours=1) if not args.start_time else datetime.strptime(args.start_time, \'%Y-%m-%d %H:%M:%S\')
    except ValueError:
        print("Error: Invalid time format. Please use \"YYYY-MM-DD HH:MM:SS\".", file=sys.stderr)
        sys.exit(1)

    # Validate period
    if args.period % 60 != 0 or args.period < 60:
        print("Error: --period must be a multiple of 60 and at least 60 seconds.", file=sys.stderr)
        sys.exit(1)

    # Ensure start_time is before end_time
    if start_time >= end_time:
        print("Error: Start time must be before end time.", file=sys.stderr)
        sys.exit(1)

    pulse = CloudPulse(region_name=args.region)
    all_metrics = pulse.get_all_metrics(args.service, args.resource_id, start_time, end_time, args.period)

    if all_metrics:
        # Output metrics as JSON. default=str handles datetime objects.
        print(json.dumps(all_metrics, indent=2, default=str))
    else:
        print(f"No metrics found or an error occurred for {args.service}/{args.resource_id}.", file=sys.stderr)
        sys.exit(1)

if __name__ == \'__main__\':
    main()

