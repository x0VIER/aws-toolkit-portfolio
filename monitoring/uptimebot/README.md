# UptimeBot: Lambda-powered Uptime Monitoring System

![Python](https://img.shields.io/badge/Python-3.9%2B-blue?style=for-the-badge&logo=python)
![AWS](https://img.shields.io/badge/AWS-Lambda%2C%20SNS%2C%20DynamoDB-orange?style=for-the-badge&logo=amazon-aws)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

## Overview
UptimeBot is a robust, serverless uptime monitoring solution built on AWS Lambda. It enables continuous monitoring of your websites, APIs, and services, providing multi-channel alerts via Amazon SNS when outages or performance issues are detected. Designed for ease of deployment and management, UptimeBot ensures your critical applications are always under watch.

## Key Features
- **Serverless Architecture**: Leverages AWS Lambda, DynamoDB, SNS, and CloudWatch Events for cost-effective and scalable monitoring.
- **HTTP/HTTPS Monitoring**: Supports GET/POST requests with configurable expected status codes and content validation.
- **Multi-channel Alerting**: Integrates with Amazon SNS to deliver alerts via email, SMS, or other SNS-supported endpoints.
- **Configurable Alert Thresholds**: Define the number of consecutive failures before an alert is triggered.
- **Dynamic Monitor Management**: Easily add, remove, and list monitoring targets via a command-line interface.
- **Automated Deployment & Teardown**: CLI commands to deploy and remove all associated AWS resources.
- **Detailed Logging**: Provides insights into monitoring checks and alert activities.

## Installation

### Prerequisites
- **AWS Account**: An active AWS account with appropriate permissions to create IAM roles, Lambda functions, SNS topics, DynamoDB tables, and CloudWatch Events.
- **AWS CLI Configured**: Ensure your AWS CLI is configured with credentials that have the necessary permissions. You can configure it using `aws configure`.
- **Python 3.9+**: Installed on your local machine.
- **Boto3**: The AWS SDK for Python. Install it using pip:
  ```bash
  pip install boto3 requests
  ```

### Deployment
1.  **Clone the repository (or download the script)**:
    ```bash
    git clone https://github.com/your-repo/uptime-bot.git # Replace with actual repo if available
    cd uptime-bot
    ```
    *(Note: For this exercise, assume `uptime_bot.py` and `lambda_function.py` are in your current directory.)*

2.  **Deploy UptimeBot to your AWS account**:
    This command will create the necessary IAM role, SNS topic, DynamoDB table, Lambda function, and CloudWatch Event Rule.
    ```bash
    python3 uptime_bot.py deploy
    ```
    The deployment process might take a few minutes as AWS resources are provisioned and IAM roles propagate.

## Usage Examples

### 1. Add a new HTTP monitor
Create a JSON file (e.g., `monitor_config.json`) with your monitoring target details:

```json
[
  {
    "id": "my-website-homepage",
    "type": "http",
    "url": "https://www.example.com",
    "method": "GET",
    "expected_status": 200,
    "expected_content": "Welcome",
    "alert_threshold": 2, 
    "alert_topic_arn": "arn:aws:sns:REGION:ACCOUNT_ID:UptimeBotAlerts" 
  },
  {
    "id": "my-api-healthcheck",
    "type": "http",
    "url": "https://api.example.com/health",
    "method": "GET",
    "expected_status": 200,
    "alert_threshold": 3,
    "alert_topic_arn": "arn:aws:sns:REGION:ACCOUNT_ID:UptimeBotAlerts" 
  }
]
```

Then, add it using the CLI:
```bash
python3 uptime_bot.py add-monitor --file monitor_config.json
```

*Note: Replace `REGION` and `ACCOUNT_ID` with your actual AWS region and account ID. The `alert_topic_arn` is optional; if omitted, it will default to the `UptimeBotAlerts` topic created during deployment.*

### 2. List all configured monitors
```bash
python3 uptime_bot.py list-monitors
```

### 3. Remove a monitor
```bash
python3 uptime_bot.py remove-monitor --id my-website-homepage
```

### 4. Delete all UptimeBot resources
This command will tear down all AWS resources created by UptimeBot.
```bash
python3 uptime_bot.py delete
```

## Command-Line Options

| Command       | Description                                        | Arguments                                                                 |
| :------------ | :------------------------------------------------- | :------------------------------------------------------------------------ |
| `deploy`      | Deploys all UptimeBot AWS resources.               | None                                                                      |
| `delete`      | Deletes all UptimeBot AWS resources.               | None                                                                      |
| `add-monitor` | Adds a new monitor configuration to DynamoDB.      | `--file <path_to_json>`: Path to a JSON file with monitor configuration(s). |
| `remove-monitor` | Removes an existing monitor configuration.         | `--id <monitor_id>`: ID of the monitor to remove.                         |
| `list-monitors` | Lists all configured monitors from DynamoDB.       | None                                                                      |

## Example Output

### `deploy` command output:
```
--- Deploying UptimeBot --- 
Creating IAM role: UptimeBotLambdaRole...
IAM role UptimeBotLambdaRole created with ARN: arn:aws:iam::123456789012:role/UptimeBotLambdaRole
Attached AWSLambdaBasicExecutionRole policy.
Attached UptimeBotCustomPolicy for SNS and DynamoDB.
Creating SNS topic: UptimeBotAlerts...
SNS topic UptimeBotAlerts created with ARN: arn:aws:sns:us-east-1:123456789012:UptimeBotAlerts
Creating DynamoDB table: UptimeBotMonitors...
DynamoDB table UptimeBotMonitors created.
DynamoDB table UptimeBotMonitors is active.
Creating Lambda deployment package...
Lambda deployment package created successfully.
Deploying Lambda function: UptimeBotMonitor...
Lambda function UptimeBotMonitor deployed.
Creating CloudWatch Event Rule: UptimeBotScheduler...
CloudWatch Event Rule UptimeBotScheduler created/updated.
Lambda invocation permission added.
Target added to CloudWatch Event Rule UptimeBotScheduler.

UptimeBot deployment complete!
Lambda Function ARN: arn:aws:lambda:us-east-1:123456789012:function:UptimeBotMonitor
SNS Topic ARN: arn:aws:sns:us-east-1:123456789012:UptimeBotAlerts
DynamoDB Table ARN: arn:aws:dynamodb:us-east-1:123456789012:table/UptimeBotMonitors
CloudWatch Rule Name: UptimeBotScheduler
```

### `add-monitor` command output:
```
--- Adding Monitor from monitor_config.json ---
Monitor 'my-website-homepage' added/updated successfully.
Monitor 'my-api-healthcheck' added/updated successfully.
```

### `list-monitors` command output:
```
--- Listing Monitors ---
{
  "id": "my-website-homepage",
  "type": "http",
  "url": "https://www.example.com",
  "method": "GET",
  "expected_status": "200",
  "expected_content": "Welcome",
  "alert_threshold": "2",
  "alert_topic_arn": "arn:aws:sns:us-east-1:123456789012:UptimeBotAlerts",
  "status": "UNKNOWN",
  "last_checked": "0",
  "consecutive_failures": "0"
}
--------------------
{
  "id": "my-api-healthcheck",
  "type": "http",
  "url": "https://api.example.com/health",
  "method": "GET",
  "expected_status": "200",
  "alert_threshold": "3",
  "alert_topic_arn": "arn:aws:sns:us-east-1:123456789012:UptimeBotAlerts",
  "status": "UNKNOWN",
  "last_checked": "0",
  "consecutive_failures": "0"
}
--------------------
```

## Best Practices
- **Least Privilege**: Ensure the IAM role used by UptimeBot Lambda has only the necessary permissions.
- **SNS Subscriptions**: Configure subscriptions for your `UptimeBotAlerts` SNS topic to receive notifications (e.g., email, SMS, PagerDuty integration).
- **Monitor Granularity**: Break down complex applications into smaller, independent monitoring targets for better fault isolation.
- **Alert Thresholds**: Adjust `alert_threshold` based on the criticality of the service and acceptable downtime to avoid alert fatigue.
- **Cost Optimization**: UptimeBot is serverless and generally cost-effective. Monitor your AWS usage to ensure it aligns with your expectations.

## Troubleshooting
- **Deployment Errors**: If `deploy` fails, check the output for specific AWS API errors. Ensure your AWS credentials have sufficient permissions.
- **Lambda Invocation Issues**: Check CloudWatch Logs for the `UptimeBotMonitor` Lambda function for execution errors or issues with monitor checks.
- **No Alerts Received**: Verify your SNS topic subscriptions. Ensure the `alert_topic_arn` in your monitor configuration is correct and the Lambda role has `sns:Publish` permissions.
- **DynamoDB Issues**: If monitors are not being added or listed, check CloudWatch Logs for DynamoDB-related errors and ensure the Lambda role has `dynamodb:*` permissions on the `UptimeBotMonitors` table.
- **`module 'http.client' has no attribute 'HTTPSConnection'`**: This error might occur if the Python version in the Lambda environment is older or if there's an issue with the standard library. Ensure `LAMBDA_RUNTIME` is set to a recent Python version (e.g., `python3.9` or `python3.11`).

## License
This project is licensed under the MIT License - see the LICENSE file for details. (Note: A `LICENSE` file is not provided in this output, but would typically be included in a full project.)

