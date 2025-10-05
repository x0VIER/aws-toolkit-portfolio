# MetricsHub

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python) ![AWS](https://img.shields.io/badge/AWS-CloudWatch-orange?logo=amazon-aws) ![License](https://img.shields.io/badge/License-MIT-green)

## Overview

MetricsHub is a powerful command-line interface (CLI) tool designed to centralize the aggregation and analysis of custom CloudWatch metrics across multiple AWS accounts and regions. It simplifies the process of monitoring your distributed AWS infrastructure by providing a unified interface to retrieve metric statistics and list available metrics.

## Key Features

- **Multi-Account & Multi-Region Support**: Seamlessly fetch metrics from various AWS accounts (via profiles) and regions.
- **Metric Statistics Retrieval**: Get detailed statistics (Average, Sum, Maximum, Minimum, SampleCount) for any CloudWatch metric.
- **Metric Discovery**: List all available CloudWatch metrics within specified namespaces or by metric name.
- **Flexible Time Range**: Specify custom start and end times for metric data retrieval.
- **Customizable Period and Statistic**: Define the granularity of data points and the statistic to apply.
- **Command-Line Interface**: Easy-to-use CLI built with `argparse` for efficient operations.
- **Boto3 Integration**: Leverages the official AWS SDK for Python for reliable and secure interactions with CloudWatch.

## Installation

1.  **Prerequisites**:
    - Python 3.8+
    - AWS CLI configured with necessary credentials and profiles.

2.  **Clone the repository**:
    ```bash
    git clone https://github.com/your-repo/metricshub.git
    cd metricshub
    ```

3.  **Install dependencies**:
    ```bash
    pip install boto3
    ```

## Usage Examples

### 1. List all metrics in a specific namespace across multiple regions

```bash
python3 metricshub.py --action list-metrics --regions us-east-1,eu-west-1 --namespace AWS/EC2
```

### 2. Get average CPU Utilization for an EC2 instance in a specific region

```bash
python3 metricshub.py --action get-statistics \
    --regions us-east-1 \
    --namespace AWS/EC2 \
    --metric-name CPUUtilization \
    --dimensions '[{"Name":"InstanceId","Value":"i-0abcdef1234567890"}]' \
    --period 300 \
    --statistic Average \
    --start-time 2025-10-01T00:00:00Z \
    --end-time 2025-10-01T01:00:00Z
```

### 3. Get metrics using a specific AWS profile

```bash
python3 metricshub.py --action get-statistics \
    --profile dev-account \
    --regions us-west-2 \
    --namespace MyCustomApp \
    --metric-name RequestLatency \
    --period 60 \
    --statistic Sum
```

## Command-Line Options

| Option        | Type    | Default       | Description                                                                                                                               |
|---------------|---------|---------------|-------------------------------------------------------------------------------------------------------------------------------------------|
| `--profile`   | `str`   | `None`        | AWS profile to use (e.g., `default`, `dev-account`). Uses environment variables or default profile if not specified.                      |
| `--regions`   | `str`   | `us-east-1`   | Comma-separated list of AWS regions to operate in.                                                                                        |
| `--action`    | `str`   | `N/A`         | **Required**. Action to perform: `get-statistics` or `list-metrics`.                                                                      |
| `--namespace` | `str`   | `None`        | CloudWatch metric namespace. Required for `get-statistics`.                                                                               |
| `--metric-name`| `str`   | `None`        | CloudWatch metric name. Required for `get-statistics`.                                                                                    |
| `--dimensions`| `str`   | `None`        | JSON string of metric dimensions. E.g., `'[{"Name":"InstanceId","Value":"i-123"}]'`.                                            |
| `--start-time`| `str`   | `1 hour ago`  | Start time for metrics in ISO 8601 format (e.g., `YYYY-MM-DDTHH:MM:SSZ`).                                                                 |
| `--end-time`  | `str`   | `now`         | End time for metrics in ISO 8601 format (e.g., `YYYY-MM-DDTHH:MM:SSZ`).                                                                   |
| `--period`    | `int`   | `300`         | Granularity of data points in seconds. (e.g., `60`, `300`, `3600`).                                                                       |
| `--statistic` | `str`   | `Average`     | Statistic to apply (e.g., `Average`, `Sum`, `Maximum`, `Minimum`, `SampleCount`).                                                         |

## Example Output

### `list-metrics` action

```
--- Processing Region: us-east-1 (Profile: default) ---
Found 2 metrics:
  Namespace: AWS/EC2, Name: CPUUtilization, Dimensions: [{'Name': 'InstanceId', 'Value': 'i-0abcdef1234567890'}]
  Namespace: AWS/EC2, Name: NetworkIn, Dimensions: [{'Name': 'InstanceId', 'Value': 'i-0abcdef1234567890'}]

--- Processing Region: eu-west-1 (Profile: default) ---
Found 1 metric:
  Namespace: AWS/EC2, Name: CPUUtilization, Dimensions: [{'Name': 'InstanceId', 'Value': 'i-0fedcba9876543210'}]
```

### `get-statistics` action

```
--- Processing Region: us-east-1 (Profile: default) ---
Retrieved 2 data points for AWS/EC2/CPUUtilization:
{'Timestamp': datetime.datetime(2025, 10, 1, 0, 0, tzinfo=tzutc()), 'Average': 15.5, 'Unit': 'Percent'}
{'Timestamp': datetime.datetime(2025, 10, 1, 0, 5, tzinfo=tzutc()), 'Average': 12.1, 'Unit': 'Percent'}
```

## Best Practices

- **IAM Permissions**: Ensure the AWS credentials used (via profile or environment variables) have sufficient permissions to access CloudWatch metrics (`cloudwatch:GetMetricStatistics`, `cloudwatch:ListMetrics`).
- **Time Zones**: All time inputs (`--start-time`, `--end-time`) should be in UTC and follow the ISO 8601 format (e.g., `YYYY-MM-DDTHH:MM:SSZ`).
- **Dimension Filtering**: For `get-statistics`, always provide specific dimensions to narrow down your metric search and improve performance, especially for metrics with high cardinality.
- **Error Handling**: The script includes basic error handling for AWS API calls. For production environments, consider more robust logging and alerting mechanisms.
- **Cost Optimization**: Be mindful of CloudWatch API call costs, especially when querying large datasets or using short periods across many metrics/regions. Adjust `--period` and time ranges as needed.

## License

This project is licensed under the MIT License - see the `LICENSE` file for details. (Note: A `LICENSE` file is not included in this submission, but would typically be present in a full project.)

