
# LogSleuth: Intelligent AWS Log Analyzer

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?style=for-the-badge&logo=python) 
![AWS](https://img.shields.io/badge/AWS-Cloud-orange?style=for-the-badge&logo=amazon-aws) 
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

## Overview

LogSleuth is a powerful command-line interface (CLI) tool designed for intelligent analysis of AWS CloudWatch Logs and CloudTrail events. It helps DevOps engineers, security analysts, and developers quickly identify patterns, errors, and anomalies within their AWS logging data. By leveraging `boto3`, the AWS SDK for Python, LogSleuth provides a streamlined way to filter, search, and analyze logs, enhancing operational visibility and security posture.

## Key Features

*   **CloudWatch Logs Analysis**: Filter log events by log group, time range, filter patterns, keywords, and regular expressions.
*   **CloudTrail Event Analysis**: Look up and analyze CloudTrail events by time range, attribute keys, event names, and user names.
*   **Anomaly Detection**: Basic detection of error/warning counts and suspicious activities in CloudTrail.
*   **Flexible Time Filtering**: Specify time ranges using absolute timestamps (`YYYY-MM-DD HH:MM:SS`) or relative times (`1h ago`, `30m ago`, `1d ago`).
*   **Command-Line Interface**: Easy-to-use CLI built with `argparse` for quick and efficient log investigations.
*   **Boto3 Integration**: Seamlessly interacts with AWS services using the official AWS SDK for Python.

## Installation

### Prerequisites

*   Python 3.8 or higher
*   AWS credentials configured (e.g., via `aws configure` or environment variables)

### Steps

1.  **Clone the repository (or download `logsleuth.py`):**

    ```bash
    git clone https://github.com/your-repo/logsleuth.git # Replace with actual repo if available
    cd logsleuth
    ```

2.  **Install dependencies:**

    ```bash
    pip install boto3
    ```

3.  **Make the script executable (optional, but recommended for CLI usage):**

    ```bash
    chmod +x logsleuth.py
    ```

## Usage Examples

### CloudWatch Logs

1.  **Search for "ERROR" in a specific log group for the last hour:**

    ```bash
    python logsleuth.py cloudwatch --log-group-name /aws/lambda/my-function --start-time "1h ago" --keywords ERROR
    ```

2.  **Filter CloudWatch logs for a specific pattern within a time range:**

    ```bash
    python logsleuth.py cloudwatch --log-group-name /var/log/apache/access.log --start-time "2025-10-01 00:00:00" --end-time "2025-10-01 23:59:59" --filter-pattern "{ $.statusCode = 500 }"
    ```

3.  **Find events matching a regex pattern in a specific log stream:**

    ```bash
    python logsleuth.py cloudwatch --log-group-name /ecs/my-app --regex-pattern "failed to connect to database" --log-stream-names "ecs/my-app/container-123" --limit 50
    ```

### CloudTrail Events

1.  **Look up all CloudTrail events for the last 24 hours:**

    ```bash
    python logsleuth.py cloudtrail --start-time "24h ago"
    ```

2.  **Find `RunInstances` events performed by a specific user:**

    ```bash
    python logsleuth.py cloudtrail --attribute-key EventName --attribute-value RunInstances --attribute-key Username --attribute-value "john.doe"
    ```

3.  **Analyze CloudTrail for suspicious activities related to IAM changes in the last 7 days:**

    ```bash
    python logsleuth.py cloudtrail --start-time "7d ago" --event-name-keywords DeleteUser DetachRolePolicy --user-name-keywords root
    ```

## Command-Line Options

| Command     | Option                | Type      | Description                                                                                             | Required | Default |
| :---------- | :-------------------- | :-------- | :------------------------------------------------------------------------------------------------------ | :------- | :------ |
| `cloudwatch`| `--log-group-name`    | `str`     | Name of the CloudWatch log group.                                                                       | Yes      |         |
|             | `--start-time`        | `str`     | Start time (e.g., `YYYY-MM-DD HH:MM:SS`, `1h ago`, `30m ago`, `1d ago`).                                | No       |         |
|             | `--end-time`          | `str`     | End time (e.g., `YYYY-MM-DD HH:MM:SS`, `1h ago`, `30m ago`, `1d ago`).                                  | No       |         |
|             | `--filter-pattern`    | `str`     | CloudWatch filter pattern (e.g., `{ $.statusCode = 500 }`).                                             | No       |         |
|             | `--limit`             | `int`     | Maximum number of log events to retrieve.                                                               | No       | `100`   |
|             | `--keywords`          | `list`    | List of keywords to search for in log messages.                                                         | No       |         |
|             | `--regex-pattern`     | `str`     | Regular expression pattern to search for in log messages.                                               | No       |         |
|             | `--log-stream-names`  | `list`    | List of log stream names to filter by.                                                                  | No       |         |
| `cloudtrail`| `--start-time`        | `str`     | Start time (e.g., `YYYY-MM-DD HH:MM:SS`, `1h ago`, `30m ago`, `1d ago`).                                | No       |         |
|             | `--end-time`          | `str`     | End time (e.g., `YYYY-MM-DD HH:MM:SS`, `1h ago`, `30m ago`, `1d ago`).                                  | No       |         |
|             | `--attribute-key`     | `str`     | CloudTrail lookup attribute key (e.g., `EventName`, `Username`). Must be used with `--attribute-value`. | No       |         |
|             | `--attribute-value`   | `str`     | CloudTrail lookup attribute value. Must be used with `--attribute-key`.                                 | No       |         |
|             | `--limit`             | `int`     | Maximum number of events to retrieve.                                                                   | No       | `50`    |
|             | `--event-name-keywords`| `list`    | List of keywords to search in `EventName`.                                                              | No       |         |
|             | `--user-name-keywords`| `list`    | List of keywords to search in `Username`.                                                               | No       |         |
| Global      | `--region`            | `str`     | AWS region (e.g., `us-east-1`). Overrides default configured region.                                    | No       |         |

## Example Output

### CloudWatch Analysis Output

```json
{
  "total_events_processed": 15,
  "matching_events": [
    {
      "timestamp": "2025-10-05T10:30:15.123",
      "logStreamName": "/aws/lambda/my-function-2025/[$LATEST]1a2b3c4d",
      "message": "[ERROR] An unhandled exception occurred: KeyError: 'user_id'"
    }
  ],
  "error_count": 2,
  "warning_count": 0,
  "anomaly_candidates": [
    {
      "timestamp": "2025-10-05T10:30:15.123",
      "logStreamName": "/aws/lambda/my-function-2025/[$LATEST]1a2b3c4d",
      "message": "[ERROR] An unhandled exception occurred: KeyError: 'user_id'",
      "reason": "Error matching regex"
    }
  ]
}
```

### CloudTrail Analysis Output

```json
{
  "total_events_processed": 8,
  "matching_events": [
    {
      "eventTime": "2025-10-05T09:45:00+00:00",
      "eventName": "ConsoleLogin",
      "userName": "admin",
      "eventSource": "signin.amazonaws.com",
      "awsRegion": "us-east-1",
      "eventID": "a1b2c3d4-e5f6-7890-1234-567890abcdef"
    }
  ],
  "suspicious_activities": [
    {
      "eventTime": "2025-10-05T11:00:00+00:00",
      "eventName": "DeleteUser",
      "userName": "root",
      "eventSource": "iam.amazonaws.com",
      "awsRegion": "us-east-1",
      "eventID": "f1e2d3c4-b5a6-9876-5432-10fedcba9876",
      "reason": "Potentially suspicious event name"
    }
  ]
}
```

## Best Practices

*   **Least Privilege**: Ensure the AWS credentials used by LogSleuth have only the necessary permissions (`logs:FilterLogEvents`, `cloudtrail:LookupEvents`).
*   **Region Specification**: Always specify the `--region` argument or configure your default AWS region to avoid unexpected behavior.
*   **Filter Patterns**: Utilize CloudWatch filter patterns for efficient server-side filtering, reducing the amount of data transferred and processed.
*   **Time Ranges**: Narrow down your search with specific `--start-time` and `--end-time` to improve performance and relevance.
*   **Regular Expressions**: For complex text matching, leverage the `--regex-pattern` feature, but be mindful of performance implications on large log volumes.
*   **Cost Optimization**: Be aware that extensive log retrieval can incur AWS costs. Use `limit` and precise filters to manage this.

## Troubleshooting

*   **`botocore.exceptions.ClientError`**: This usually indicates an issue with AWS credentials or permissions. Ensure your AWS CLI is configured correctly and the IAM user/role has the necessary `logs:FilterLogEvents` and `cloudtrail:LookupEvents` permissions.
*   **`Log group '...' not found.`**: Double-check the `--log-group-name` for typos. The log group must exist in the specified AWS region.
*   **`Invalid timestamp format.`**: Review the `--start-time` and `--end-time` arguments. They must follow `YYYY-MM-DD HH:MM:SS` or relative formats like `1h ago`.
*   **No output or unexpected results**: Verify your filter patterns, keywords, and time ranges. Sometimes, logs might not contain the exact strings you are searching for.
*   **`Both --attribute-key and --attribute-value must be provided together`**: For CloudTrail lookups, if you specify one, you must specify both to form a valid lookup attribute.

## License

This project is licensed under the MIT License - see the LICENSE file for details.


