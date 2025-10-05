# PerformanceTracker

[![Python](https://img.shields.io/badge/Python-3.x-blue.svg)](https://www.python.org/)
[![AWS](https://img.shields.io/badge/AWS-CLI-orange.svg)](https://aws.amazon.com/cli/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)

## Overview

`PerformanceTracker` is a command-line interface (CLI) tool designed to help developers and operations teams monitor the performance of their AWS workloads. It provides functionalities for tracking service latency, detecting potential bottlenecks using AWS X-Ray traces, and offering actionable optimization recommendations. This tool leverages AWS CloudWatch for metric collection and AWS X-Ray for detailed trace analysis, offering a comprehensive view of application health and performance.

## Key Features

*   **Latency Tracking**: Monitor average latency for various AWS services (e.g., Lambda, EC2, DynamoDB) using CloudWatch metrics.
*   **Bottleneck Detection**: Analyze AWS X-Ray traces to identify segments or subsegments with high latency that could indicate performance bottlenecks.
*   **Optimization Recommendations**: Receive general, service-specific recommendations to address identified bottlenecks and improve application performance.
*   **Command-Line Interface**: Easy-to-use CLI built with `argparse` for quick execution and integration into existing workflows.
*   **Boto3 Integration**: Seamlessly interacts with AWS services using the official Boto3 SDK.

## Installation

1.  **Prerequisites**:
    *   Python 3.x installed.
    *   AWS CLI configured with appropriate credentials and permissions to access CloudWatch and X-Ray.
    *   `boto3` library installed.

    ```bash
    pip install boto3
    ```

2.  **Clone the repository (or download the script)**:

    ```bash
    git clone https://github.com/your-repo/performance-tracker.git
    cd performance-tracker
    ```

## Usage Examples

### Basic Latency Monitoring

Monitor the average latency for an AWS Lambda service over the last 2 hours.

```bash
python performance_tracker.py --service-name AWS/Lambda --duration-hours 2 --region us-east-1
```

### Detecting Bottlenecks in DynamoDB

Analyze X-Ray traces for a DynamoDB service over the last 1 hour, looking for segments with latency exceeding 1000ms.

```bash
python performance_tracker.py --service-name AWS/DynamoDB --duration-hours 1 --bottleneck-threshold-ms 1000 --region us-east-1
```

### Comprehensive Performance Analysis for EC2

Get latency metrics and bottleneck detection for an EC2 service over the last 30 minutes.

```bash
python performance_tracker.py --service-name AWS/EC2 --duration-hours 0.5 --region us-east-1
```

## Command-Line Options

| Option                      | Type | Default     | Description                                                                    |
| :-------------------------- | :--- | :---------- | :----------------------------------------------------------------------------- |
| `--region`                  | str  | `us-east-1` | AWS region to operate in.                                                      |
| `--service-name`            | str  | `N/A`       | **Required**. AWS service name to monitor (e.g., `AWS/Lambda`, `AWS/EC2`, `AWS/DynamoDB`). |
| `--duration-hours`          | int  | `1`         | Duration in hours to fetch metrics/traces for.                                 |
| `--bottleneck-threshold-ms` | int  | `500`       | Latency threshold in milliseconds for bottleneck detection.                    |

## Example Output

```
--- Latency Tracking ---
Fetching latency for service: AWS/Lambda...
Latency for AWS/Lambda (Duration):
  Timestamp: 2025-10-05 10:00:00+00:00, Value: 123.45 Milliseconds
  Timestamp: 2025-10-05 10:05:00+00:00, Value: 150.20 Milliseconds

--- Bottleneck Detection ---
Detecting bottlenecks for service: AWS/Lambda with threshold 500ms...
Potential Bottlenecks Detected:
  Trace ID: 1-6520a1b2-3c4d5e6f7a8b9c0d1e2f3a4b, Service: MyLambdaFunction, Segment: ExternalAPICall, Duration: 789.12ms

--- Optimization Recommendations ---
Optimization Recommendations based on detected bottlenecks:
- For service 'MyLambdaFunction' (segment: 'ExternalAPICall', duration: 789.12ms in trace 1-6520a1b2-3c4d5e6f7a8b9c0d1e2f3a4b):
  Consider: Optimizing Lambda function code, increasing memory allocation, or reviewing cold start issues.
```

## Best Practices

*   **Granularity**: Adjust `--duration-hours` and CloudWatch `period` (internally handled by the script) based on the level of detail required. Shorter durations with smaller periods provide more granular data but incur higher API costs.
*   **Permissions**: Ensure your AWS credentials have sufficient permissions for `cloudwatch:GetMetricStatistics`, `xray:GetTraceSummaries`, `xray:BatchGetTraces`, and `xray:GetServiceGraph`.
*   **Threshold Tuning**: Experiment with `--bottleneck-threshold-ms` to fine-tune bottleneck detection for your specific application's performance characteristics.
*   **X-Ray Integration**: For detailed bottleneck analysis, ensure AWS X-Ray tracing is enabled for your services. Without X-Ray data, bottleneck detection will be limited.
*   **Cost Management**: Be mindful of AWS API call costs, especially when querying large amounts of CloudWatch metrics or X-Ray traces over extended periods.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details. (Note: A `LICENSE` file is not included in this submission but would typically be present in a full repository.)

