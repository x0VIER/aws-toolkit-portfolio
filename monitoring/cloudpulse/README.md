# CloudPulse: Real-time AWS Infrastructure Dashboard

![Python Version](https://img.shields.io/badge/python-3.7%2B-blue.svg)
![AWS SDK](https://img.shields.io/badge/aws%20sdk-boto3-orange.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## Overview

CloudPulse is a powerful command-line tool for fetching real-time metrics from your AWS infrastructure. It provides a simple and efficient way to monitor the health and performance of your AWS resources, including EC2 instances, Lambda functions, S3 buckets, and RDS databases. The tool is designed to be easily integrated into your existing monitoring and alerting pipelines, or used for ad-hoc analysis. The output is provided in a clean JSON format, which can be piped to other tools like `jq` for further processing or Grafana for visualization.

## Key Features

- **Multi-Service Support:** Fetch metrics for EC2, Lambda, S3, and RDS.
- **Real-time Data:** Retrieve up-to-the-minute metrics from CloudWatch.
- **Customizable Time Range:** Specify the exact time window for metric retrieval.
- **Flexible Granularity:** Adjust the period of metric aggregation to your needs.
- **Command-Line Interface:** Easy-to-use CLI with clear and comprehensive options.
- **JSON Output:** Structured JSON output for easy parsing and integration.
- **Error Handling:** Robust error handling and validation for reliable operation.

## Installation

1.  **Prerequisites:**
    *   Python 3.7+
    *   `pip` (Python package installer)
    *   Configured AWS credentials (via `~/.aws/credentials` file, environment variables, or IAM role).

2.  **Install required Python libraries:**

    ```bash
    pip install boto3
    ```

3.  **Download the script:**

    ```bash
    wget https://raw.githubusercontent.com/manus-team/cloudpulse/main/cloudpulse.py
    chmod +x cloudpulse.py
    ```

## Usage Examples

Here are some examples of how to use CloudPulse to monitor your AWS resources.

### 1. Get CPU Utilization for an EC2 Instance

Fetch the average CPU utilization for a specific EC2 instance over the last hour.

```bash
python cloudpulse.py --service ec2 --resource-id i-0abcdef1234567890 --region us-west-2
```

### 2. Get Invocations and Errors for a Lambda Function

Retrieve the total number of invocations and errors for a Lambda function over the past 24 hours with a 5-minute period.

```bash
python cloudpulse.py \
    --service lambda \
    --resource-id my-lambda-function \
    --region eu-central-1 \
    --start-time "$(date -u -d '24 hours ago' '+%Y-%m-%d %H:%M:%S')" \
    --period 300
```

### 3. Get Bucket Size for an S3 Bucket

Get the average bucket size in bytes for an S3 bucket over the last 3 hours.

```bash
python cloudpulse.py \
    --service s3 \
    --resource-id my-unique-bucket-name \
    --region ap-southeast-2 \
    --start-time "$(date -u -d '3 hours ago' '+%Y-%m-%d %H:%M:%S')" \
    --end-time "$(date -u '+%Y-%m-%d %H:%M:%S')"
```

### 4. Get Database Connections for an RDS Instance

Fetch the average number of database connections for an RDS instance over the last 30 minutes with a 1-minute granularity.

```bash
python cloudpulse.py \
    --service rds \
    --resource-id my-database-instance-identifier \
    --region sa-east-1 \
    --start-time "$(date -u -d '30 minutes ago' '+%Y-%m-%d %H:%M:%S')" \
    --period 60
```

## Command-Line Options

| Option          | Description                                                                                                                               | Required | Default                |
|-----------------|-------------------------------------------------------------------------------------------------------------------------------------------|----------|------------------------|
| `--region`        | The AWS region to connect to (e.g., `us-east-1`).                                                                                         | No       | `us-east-1`            |
| `--service`       | The AWS service to monitor (`ec2`, `lambda`, `s3`, `rds`).                                                                                | Yes      | -                      |
| `--resource-id`   | The ID of the resource to monitor (e.g., EC2 instance ID, Lambda function name, S3 bucket name, RDS DB instance identifier).             | Yes      | -                      |
| `--start-time`    | The start time for metrics in UTC (`YYYY-MM-DD HH:MM:SS`).                                                                                | No       | 1 hour before end-time |
| `--end-time`      | The end time for metrics in UTC (`YYYY-MM-DD HH:MM:SS`).                                                                                  | No       | Current UTC time       |
| `--period`        | The granularity in seconds for metric aggregation (must be a multiple of 60).                                                           | No       | `300` (5 minutes)      |

## Example Output

When you run CloudPulse, it will output a JSON object containing the requested metrics. The following is an example output for an EC2 instance:

```json
{
  "CPUUtilization": [
    {
      "Timestamp": "2025-10-05T10:00:00Z",
      "Average": 5.25,
      "Unit": "Percent"
    },
    {
      "Timestamp": "2025-10-05T10:05:00Z",
      "Average": 4.80,
      "Unit": "Percent"
    }
  ],
  "NetworkIn": [
    {
      "Timestamp": "2025-10-05T10:00:00Z",
      "Sum": 54321,
      "Unit": "Bytes"
    },
    {
      "Timestamp": "2025-10-05T10:05:00Z",
      "Sum": 65432,
      "Unit": "Bytes"
    }
  ],
  "NetworkOut": [
    {
      "Timestamp": "2025-10-05T10:00:00Z",
      "Sum": 12345,
      "Unit": "Bytes"
    },
    {
      "Timestamp": "2025-10-05T10:05:00Z",
      "Sum": 23456,
      "Unit": "Bytes"
    }
  ]
}
```

## Best Practices

-   **IAM Permissions:** Ensure the IAM user or role executing the script has the necessary `cloudwatch:GetMetricStatistics` permissions for the target resources.
-   **Cost Management:** Be mindful of the number of API calls you make, especially with short periods and long time ranges, as this can incur AWS costs.
-   **Automation:** Integrate CloudPulse into cron jobs or CI/CD pipelines to automate metric collection.
-   **Visualization:** Use tools like Grafana with the Simple JSON Datasource plugin to visualize the JSON output from CloudPulse and create real-time dashboards.
-   **Security:** Avoid hardcoding AWS credentials. Use IAM roles for EC2 instances or environment variables for local development.

## Troubleshooting

-   **`No metrics found` error:**
    -   Verify that the resource ID and region are correct.
    -   Ensure that the specified time range has metric data available.
    -   Check if the IAM user/role has the required permissions.
    -   For S3, ensure you have enabled request metrics in the bucket's properties.
-   **`Invalid time format` error:**
    -   Make sure the `--start-time` and `--end-time` arguments are in the format `YYYY-MM-DD HH:MM:SS`.
-   **`Period must be a multiple of 60` error:**
    -   The `--period` argument must be a multiple of 60 (e.g., 60, 120, 300).

---

*This tool is provided as-is and is not officially supported by AWS.*

