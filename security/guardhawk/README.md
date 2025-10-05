# GuardHawk: GuardDuty Findings Automation System

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white) ![AWS](https://img.shields.io/badge/AWS-GuardDuty-orange?logo=amazon-aws&logoColor=white) ![License](https://img.shields.io/badge/License-MIT-green)

## Overview

GuardHawk is a robust and automated solution designed to streamline the processing and notification of AWS GuardDuty security findings. It allows security teams and DevOps engineers to quickly identify and respond to potential threats by filtering findings based on severity and delivering formatted alerts to popular communication platforms such as Slack, Microsoft Teams, and PagerDuty. This tool enhances operational efficiency by reducing manual oversight and ensuring timely awareness of critical security events.

## Key Features

- **Automated GuardDuty Finding Retrieval**: Connects to AWS GuardDuty to fetch security findings across specified regions.
- **Severity-Based Filtering**: Configurable severity threshold to focus on the most critical alerts.
- **Time-Based Filtering**: Retrieve findings within a specified timeframe (e.g., last 24 hours).
- **Multi-Platform Notifications**: Sends detailed, formatted notifications to:
    - **Slack**: Richly formatted messages with finding details and direct links to the AWS console.
    - **Microsoft Teams**: Adaptive cards for clear, actionable alerts.
    - **PagerDuty**: Triggers incidents with comprehensive payload for immediate response.
- **Error Handling**: Robust error handling for AWS API calls and notification delivery.
- **Command-Line Interface (CLI)**: Easy-to-use CLI for flexible execution and integration into CI/CD pipelines or scheduled tasks.
- **Professional Code Structure**: Adheres to Python and AWS best practices for maintainability and scalability.

## Installation

### Prerequisites

- Python 3.8 or higher
- AWS Account with GuardDuty enabled
- AWS CLI configured with appropriate credentials and permissions to access GuardDuty (e.g., `guardduty:ListDetectors`, `guardduty:ListFindings`, `guardduty:GetFindings`).
- Internet connectivity for sending notifications.

### Steps

1.  **Clone the repository (or download the script):**

    ```bash
    git clone https://github.com/your-repo/guardhawk.git
    cd guardhawk
    ```

2.  **Install dependencies:**

    ```bash
    pip install -r requirements.txt
    ```

    *(Note: A `requirements.txt` file will be provided in the example section.)*

## Usage Examples

### Basic Usage

To fetch GuardDuty findings with a severity of 7.0 or higher from the `us-east-1` region and print them to the console (without sending notifications):

```bash
python guardhawk.py --region us-east-1 --severity 7.0
```

### Sending to Slack

To send findings to a Slack channel using a webhook URL:

```bash
python guardhawk.py --region us-east-1 --severity 7.0 --slack-webhook "https://hooks.slack.com/services/YOUR_WEBHOOK_URL_WEBHOOK_URL_WEBHOOK_URL"
```

### Sending to Microsoft Teams

To send findings to a Microsoft Teams channel using a webhook URL:

```bash
python guardhawk.py --region us-east-1 --severity 7.0 --teams-webhook "https://outlook.office.com/webhook/xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx@xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx/IncomingWebhook/xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx/xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx"
```

### Sending to PagerDuty

To trigger an incident in PagerDuty using a routing key:

```bash
python guardhawk.py --region us-east-1 --severity 7.0 --pagerduty-routing-key "YOUR_PAGERDUTY_ROUTING_KEY"
```

### Combining Notifications and Customizing Timeframe

To send findings from the last 12 hours with severity 5.0 or higher to both Slack and PagerDuty:

```bash
python guardhawk.py --region us-east-1 --severity 5.0 --hours-ago 12 \
                    --slack-webhook "YOUR_SLACK_WEBHOOK_URL" \
                    --pagerduty-routing-key "YOUR_PAGERDUTY_ROUTING_KEY"
```

## Command-Line Options

| Option                      | Type    | Default      | Description                                                               |
| :-------------------------- | :------ | :----------- | :------------------------------------------------------------------------ |
| `--region`                  | `str`   | `us-east-1`  | AWS region to operate in. Uses `AWS_REGION` environment variable if set.  |
| `--severity`                | `float` | `7.0`        | Minimum severity level (0.0-10.0) to report findings.                     |
| `--hours-ago`               | `int`   | `24`         | Look for findings created/updated in the last N hours.                    |
| `--slack-webhook`           | `str`   | `None`       | Slack webhook URL for notifications.                                      |
| `--teams-webhook`           | `str`   | `None`       | Microsoft Teams webhook URL for notifications.                            |
| `--pagerduty-routing-key`   | `str`   | `None`       | PagerDuty routing key for events.                                         |

## Example Output

When GuardHawk runs and finds relevant GuardDuty findings, you will see log messages similar to these:

```
2025-10-05 10:30:00,123 - INFO - Found 1 GuardDuty detectors.
2025-10-05 10:30:00,456 - INFO - Fetching findings for detector: a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6
2025-10-05 10:30:01,789 - INFO - Fetched 1 findings for detector a1b2c3d4e5f6a7b8c9d0e1f2a3b4c5d6.
2025-10-05 10:30:01,800 - INFO - Found 1 relevant GuardDuty findings.
2025-10-05 10:30:02,100 - INFO - Slack notification sent successfully.
2025-10-05 10:30:02,300 - INFO - GuardHawk execution completed.
```

If no findings are found or no detectors are configured:

```
2025-10-05 10:35:00,123 - WARNING - No GuardDuty detectors found in region us-east-1. Exiting.
```

Or:

```
2025-10-05 10:40:00,123 - INFO - No new GuardDuty findings above the specified severity threshold found.
2025-10-05 10:40:00,150 - INFO - GuardHawk execution completed.
```

## Best Practices

- **Least Privilege**: Ensure the AWS credentials used by GuardHawk have only the necessary permissions to access GuardDuty and nothing more.
- **Environment Variables**: For sensitive information like webhook URLs or PagerDuty routing keys, use environment variables instead of directly passing them as command-line arguments, especially in automated environments.
- **Scheduled Execution**: Deploy GuardHawk as a scheduled Lambda function, EC2 cron job, or Fargate task to regularly check for new findings.
- **Monitoring**: Monitor the execution logs of GuardHawk for any errors or warnings to ensure continuous operation.
- **Testing**: Thoroughly test notification integrations with dummy findings or a dedicated test environment before deploying to production.

## Troubleshooting

- **`ClientError` (AWS API issues)**:
    - **Problem**: The script fails with `botocore.exceptions.ClientError`.
    - **Solution**: Check your AWS credentials and ensure they have the necessary permissions (`guardduty:ListDetectors`, `guardduty:ListFindings`, `guardduty:GetFindings`). Verify the `--region` argument is correct and GuardDuty is enabled in that region.
- **Notification Failures (Slack, Teams, PagerDuty)**:
    - **Problem**: Notifications are not being received.
    - **Solution**: Double-check the webhook URLs or PagerDuty routing key for correctness. Ensure there are no network restrictions preventing outbound requests from your execution environment to the notification service endpoints. Check the GuardHawk logs for specific error messages from the `requests` library.
- **No Findings Reported**: 
    - **Problem**: GuardHawk runs but reports "No new GuardDuty findings..." even when you expect findings.
    - **Solution**: Verify the `--severity` and `--hours-ago` parameters. Lower the severity threshold or increase the `hours-ago` value to broaden the search. Ensure GuardDuty is actively generating findings in the specified region and account.
- **Python Environment Issues**: 
    - **Problem**: `ModuleNotFoundError` or other Python-related errors.
    - **Solution**: Ensure all dependencies are installed using `pip install -r requirements.txt`. Use a Python virtual environment to manage dependencies.

## License

This project is licensed under the MIT License - see the `LICENSE` file for details. (A `LICENSE` file will be provided in the example section.)

