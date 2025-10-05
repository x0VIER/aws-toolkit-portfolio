
import argparse
import boto3
import json
from datetime import datetime, timedelta

class PerformanceTracker:
    """
    A tool for monitoring AWS application performance, tracking latency,
    detecting bottlenecks, and providing optimization recommendations.
    Utilizes AWS CloudWatch and X-Ray for comprehensive insights.
    """

    def __init__(self, region_name='us-east-1'):
        """
        Initializes the PerformanceTracker with AWS clients.

        Args:
            region_name (str): The AWS region to operate in.
        """
        self.cloudwatch = boto3.client('cloudwatch', region_name=region_name)
        self.xray = boto3.client('xray', region_name=region_name)
        self.region_name = region_name

    def _get_cloudwatch_metrics(self, namespace, metric_name, dimensions, start_time, end_time, period, statistic='Average'):
        """
        Helper function to retrieve CloudWatch metrics.

        Args:
            namespace (str): The namespace of the metric.
            metric_name (str): The name of the metric.
            dimensions (list): A list of dictionaries for metric dimensions.
            start_time (datetime): The start time for the metric data.
            end_time (datetime): The end time for the metric data.
            period (int): The granularity, in seconds, of the returned data points.
            statistic (str): The statistic to apply to the metric data (e.g., 'Average', 'Sum', 'Maximum').

        Returns:
            list: A list of data points for the specified metric.
        """
        try:
            response = self.cloudwatch.get_metric_statistics(
                Namespace=namespace,
                MetricName=metric_name,
                Dimensions=dimensions,
                StartTime=start_time,
                EndTime=end_time,
                Period=period,
                Statistics=[statistic]
            )
            return response.get('Datapoints', [])
        except Exception as e:
            print(f"Error retrieving CloudWatch metric {namespace}/{metric_name}: {e}")
            return []

    def get_service_latency(self, service_name, start_time, end_time, period=300):
        """
        Retrieves latency metrics for a given AWS service.

        Args:
            service_name (str): The name of the AWS service (e.g., 'AWS/Lambda', 'AWS/EC2').
            start_time (datetime): The start time for the metric data.
            end_time (datetime): The end time for the metric data.
            period (int): The granularity, in seconds, of the returned data points.

        Returns:
            dict: A dictionary containing latency data points.
        """
        print(f"Fetching latency for service: {service_name}...")
        dimensions = [{'Name': 'ServiceName', 'Value': service_name}] if service_name != 'AWS/Lambda' else []
        
        # Common latency metrics for various services
        metric_map = {
            'AWS/Lambda': {'MetricName': 'Duration', 'Namespace': 'AWS/Lambda', 'Statistic': 'Average'},
            'AWS/EC2': {'MetricName': 'NetworkIn', 'Namespace': 'AWS/EC2', 'Statistic': 'Average'}, # Example, often more complex for EC2
            'AWS/RDS': {'MetricName': 'DatabaseConnections', 'Namespace': 'AWS/RDS', 'Statistic': 'Average'}, # Example
            'AWS/ApplicationELB': {'MetricName': 'TargetConnectionErrorCount', 'Namespace': 'AWS/ApplicationELB', 'Statistic': 'Sum'},
            'AWS/ELB': {'MetricName': 'Latency', 'Namespace': 'AWS/ELB', 'Statistic': 'Average'},
            'AWS/S3': {'MetricName': 'FirstByteLatency', 'Namespace': 'AWS/S3', 'Statistic': 'Average'},
            'AWS/DynamoDB': {'MetricName': 'SuccessfulRequestLatency', 'Namespace': 'AWS/DynamoDB', 'Statistic': 'Average'},
        }

        if service_name in metric_map:
            metric_info = metric_map[service_name]
            datapoints = self._get_cloudwatch_metrics(
                namespace=metric_info['Namespace'],
                metric_name=metric_info['MetricName'],
                dimensions=dimensions,
                start_time=start_time,
                end_time=end_time,
                period=period,
                statistic=metric_info['Statistic']
            )
            return {
                'service': service_name,
                'metric': metric_info['MetricName'],
                'datapoints': datapoints
            }
        else:
            print(f"Warning: No specific latency metric defined for service '{service_name}'.")
            return {'service': service_name, 'metric': 'N/A', 'datapoints': []}

    def analyze_xray_traces(self, service_name, start_time, end_time, filter_expression=None):
        """
        Analyzes X-Ray traces to identify service performance and bottlenecks.

        Args:
            service_name (str): The name of the service to filter traces by.
            start_time (datetime): The start time for fetching traces.
            end_time (datetime): The end time for fetching traces.
            filter_expression (str, optional): An X-Ray filter expression to refine trace selection.

        Returns:
            dict: A dictionary containing trace summaries and service graph data.
        """
        print(f"Analyzing X-Ray traces for service: {service_name}...")
        try:
            # Get trace summaries
            trace_summaries = []
            paginator = self.xray.get_paginator('get_trace_summaries')
            pages = paginator.paginate(
                StartTime=start_time,
                EndTime=end_time,
                FilterExpression=filter_expression
            )
            for page in pages:
                trace_summaries.extend(page.get('TraceSummaries', []))

            # Get service graph
            service_graph = self.xray.get_service_graph(
                StartTime=start_time,
                EndTime=end_time
            )

            return {
                'trace_summaries': trace_summaries,
                'service_graph': service_graph.get('Services', [])
            }
        except Exception as e:
            print(f"Error analyzing X-Ray traces for {service_name}: {e}")
            return {'trace_summaries': [], 'service_graph': []}

    def detect_bottlenecks(self, service_name, start_time, end_time, threshold_ms=500):
        """
        Detects potential bottlenecks using X-Ray traces.

        Args:
            service_name (str): The name of the service to analyze.
            start_time (datetime): The start time for the analysis.
            end_time (datetime): The end time for the analysis.
            threshold_ms (int): Latency threshold in milliseconds to consider a segment a bottleneck.

        Returns:
            list: A list of potential bottlenecks found.
        """
        print(f"Detecting bottlenecks for service: {service_name} with threshold {threshold_ms}ms...")
        bottlenecks = []
        xray_data = self.analyze_xray_traces(service_name, start_time, end_time)

        for trace_summary in xray_data['trace_summaries']:
            trace_id = trace_summary['Id']
            try:
                trace_response = self.xray.batch_get_traces(TraceIds=[trace_id])
                for trace in trace_response.get('Traces', []):
                    for segment in trace.get('Segments', []):
                        segment_doc = json.loads(segment['Document'])
                        if 'subsegments' in segment_doc:
                            for subsegment in segment_doc['subsegments']:
                                if 'start_time' in subsegment and 'end_time' in subsegment:
                                    duration_ms = (subsegment['end_time'] - subsegment['start_time']) * 1000
                                    if duration_ms > threshold_ms:
                                        bottlenecks.append({
                                            'trace_id': trace_id,
                                            'segment_name': subsegment.get('name', 'N/A'),
                                            'duration_ms': duration_ms,
                                            'service': segment_doc.get('name', 'N/A'),
                                            'http_method': subsegment.get('http', {}).get('request', {}).get('method', 'N/A'),
                                            'url': subsegment.get('http', {}).get('request', {}).get('url', 'N/A')
                                        })
            except Exception as e:
                print(f"Error processing trace {trace_id}: {e}")
        return bottlenecks

    def get_optimization_recommendations(self, bottlenecks):
        """
        Provides general optimization recommendations based on detected bottlenecks.

        Args:
            bottlenecks (list): A list of detected bottleneck dictionaries.

        Returns:
            list: A list of strings with optimization recommendations.
        """
        recommendations = []
        if not bottlenecks:
            recommendations.append("No significant bottlenecks detected. Continue monitoring performance.")
            return recommendations

        recommendations.append("Optimization Recommendations based on detected bottlenecks:")
        for bottleneck in bottlenecks:
            rec = f"- For service '{bottleneck['service']}' (segment: '{bottleneck['segment_name']}', duration: {bottleneck['duration_ms']:.2f}ms in trace {bottleneck['trace_id']}):\n"
            rec += "  Consider: "
            if 'Lambda' in bottleneck['service']:
                rec += "Optimizing Lambda function code, increasing memory allocation, or reviewing cold start issues."
            elif 'DynamoDB' in bottleneck['service']:
                rec += "Optimizing DynamoDB table design, ensuring sufficient provisioned capacity, or using DAX for caching."
            elif 'RDS' in bottleneck['service']:
                rec += "Optimizing database queries, scaling up instance type, or adding read replicas."
            elif 'EC2' in bottleneck['service']:
                rec += "Scaling up instance type, optimizing application code, or improving network configuration."
            elif 'S3' in bottleneck['service']:
                rec += "Reviewing S3 request patterns, using S3 Transfer Acceleration, or optimizing object sizes."
            else:
                rec += "Investigating the specific operation, reviewing logs, and profiling the code path."
            recommendations.append(rec)
        return recommendations

def main():
    parser = argparse.ArgumentParser(
        description='AWS Performance Tracker: Monitor latency, detect bottlenecks, and get optimization recommendations.'
    )
    parser.add_argument('--region', type=str, default='us-east-1', help='AWS region (default: us-east-1)')
    parser.add_argument('--service-name', type=str, required=True, help='AWS service name to monitor (e.g., AWS/Lambda, AWS/EC2, AWS/DynamoDB)')
    parser.add_argument('--duration-hours', type=int, default=1, help='Duration in hours to fetch metrics/traces for (default: 1)')
    parser.add_argument('--bottleneck-threshold-ms', type=int, default=500, help='Latency threshold in milliseconds for bottleneck detection (default: 500)')

    args = parser.parse_args()

    tracker = PerformanceTracker(region_name=args.region)

    end_time = datetime.utcnow()
    start_time = end_time - timedelta(hours=args.duration_hours)

    print("\n--- Latency Tracking ---")
    latency_data = tracker.get_service_latency(args.service_name, start_time, end_time)
    if latency_data['datapoints']:
        print(f"Latency for {latency_data['service']} ({latency_data['metric']}):")
        for dp in latency_data['datapoints']:
            print(f"  Timestamp: {dp['Timestamp']}, Value: {dp['Average']:.2f} {dp['Unit']}")
    else:
        print(f"No latency data found for {args.service_name}.")

    print("\n--- Bottleneck Detection ---")
    bottlenecks = tracker.detect_bottlenecks(args.service_name, start_time, end_time, args.bottleneck_threshold_ms)
    if bottlenecks:
        print("Potential Bottlenecks Detected:")
        for b in bottlenecks:
            print(f"  Trace ID: {b['trace_id']}, Service: {b['service']}, Segment: {b['segment_name']}, Duration: {b['duration_ms']:.2f}ms")
    else:
        print("No significant bottlenecks detected within the specified threshold.")

    print("\n--- Optimization Recommendations ---")
    recommendations = tracker.get_optimization_recommendations(bottlenecks)
    for rec in recommendations:
        print(rec)

if __name__ == '__main__':
    main()

