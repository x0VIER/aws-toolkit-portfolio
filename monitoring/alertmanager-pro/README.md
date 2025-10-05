# AlertManager Pro

![Python](https://img.shields.io/badge/python-3.9%2B-blue?style=for-the-badge&logo=python)
![AWS](https://img.shields.io/badge/AWS-Cloud-orange?style=for-the-badge&logo=amazon-aws)
![License](https://img.shields.io/badge/License-MIT-yellow?style=for-the-badge)

## Overview

**AlertManager Pro** is an intelligent alert routing and escalation system designed for AWS CloudWatch alarms. It provides robust capabilities for managing, deduplicating, and escalating alerts, integrating seamlessly with AWS services like SNS, Lambda, EventBridge, and Systems Manager OpsCenter. This tool aims to reduce alert fatigue, ensure critical alerts reach the right teams, and streamline incident management workflows.

## Key Features

*   **Intelligent Routing**: Route CloudWatch alarms to appropriate destinations (e.g., email, SMS, Lambda functions) based on severity or custom logic.
*   **Escalation Policies**: Implement multi-tier escalation paths to ensure alerts are acknowledged and addressed.
*   **Deduplication**: Prevent alert storms by deduplicating similar or recurring alerts, especially when integrating with AWS Systems Manager OpsCenter.
*   **Incident Management Integration**: Automatically create OpsItems in AWS Systems Manager OpsCenter for critical alerts, facilitating structured incident response.
*   **Modular Design**: Utilizes AWS SNS for notifications, Lambda for custom logic, EventBridge for rule-based routing, and OpsCenter for incident tracking.
*   **Command-Line Interface (CLI)**: Easy-to-use CLI for managing SNS topics, Lambda functions, EventBridge rules, and OpsItems.

## Installation

1.  **Prerequisites**:
    *   Python 3.9 or higher
    *   `pip` package manager
    *   AWS CLI configured with appropriate credentials and permissions.
    *   `boto3` AWS SDK for Python.

2.  **Clone the repository**:

    ```bash
    git clone https://github.com/your-repo/alert-manager-pro.git
    cd alert-manager-pro
    ```

3.  **Install dependencies**:

    ```bash
    pip install boto3
    ```

## Usage Examples

### 1. Create an SNS Topic

```bash
python alert_manager_pro.py sns create-topic --name "CriticalAlarms" --display-name "Critical AWS Alarms"
```

### 2. Subscribe an Email Endpoint to an SNS Topic

```bash
python alert_manager_pro.py sns subscribe-topic --topic-arn "arn:aws:sns:REGION:ACCOUNT_ID:CriticalAlarms" --protocol "email" --endpoint "your-email@example.com"
```

### 3. Publish a Message to an SNS Topic

```bash
python alert_manager_pro.py sns publish-message --topic-arn "arn:aws:sns:REGION:ACCOUNT_ID:CriticalAlarms" --subject "Test Critical Alert" --message "This is a test critical alert from AlertManager Pro."
```

### 4. Create a Lambda Function (Requires a deployment package `lambda_function.zip` and an IAM Role ARN)

First, create a `lambda_function.py` (e.g., a simple handler):

```python
# lambda_function.py
import json

def handler(event, context):
    print("Received event: " + json.dumps(event, indent=2))
    # Process the CloudWatch alarm event here
    return {
        'statusCode': 200,
        'body': json.dumps('Hello from Lambda!')
    }
```

Then, zip it:

```bash
zip lambda_function.zip lambda_function.py
```

Finally, create the Lambda function:

```bash
python alert_manager_pro.py lambda create-function \
    --name "AlertProcessorLambda" \
    --runtime "python3.9" \
    --role-arn "arn:aws:iam::ACCOUNT_ID:role/LambdaExecutionRole" \
    --handler "lambda_function.handler" \
    --zip-file "lambda_function.zip" \
    --description "Processes CloudWatch alarms for AlertManager Pro"
```

### 5. Add Permission for SNS to Invoke Lambda

```bash
python alert_manager_pro.py lambda add-permission \
    --function-name "AlertProcessorLambda" \
    --statement-id "SNSToLambdaPermission" \
    --principal "sns.amazonaws.com" \
    --source-arn "arn:aws:sns:REGION:ACCOUNT_ID:CriticalAlarms"
```

### 6. Create an EventBridge Rule to Route CloudWatch Alarms to Lambda

This example routes all CloudWatch alarm state changes to the `AlertProcessorLambda`.

```bash
python alert_manager_pro.py eventbridge put-rule \
    --name "CloudWatchAlarmToLambda" \
    --event-pattern '{"source":["aws.cloudwatch"],"detail-type":["CloudWatch Alarm State Change"],"detail":{"state":{"value":["ALARM"]}}}' \
    --description "Routes CloudWatch ALARM state changes to AlertProcessorLambda"
```

### 7. Add Lambda as a Target for the EventBridge Rule

```bash
python alert_manager_pro.py eventbridge put-target \
    --rule-name "CloudWatchAlarmToLambda" \
    --target-id "1" \
    --arn "arn:aws:lambda:REGION:ACCOUNT_ID:function:AlertProcessorLambda"
```

### 8. Create an OpsItem in Systems Manager OpsCenter

```bash
python alert_manager_pro.py opscenter create-opsitem \
    --source "CloudWatch" \
    --title "High CPU Utilization on EC2 Instance" \
    --description "EC2 instance i-xxxxxxxxxxxxxxxxx is experiencing high CPU utilization (over 90%) for 5 minutes." \
    --severity "1" \
    --category "Performance" \
    --dedupe-string "EC2-HighCPU-i-xxxxxxxxxxxxxxxxx"
```

## Command-Line Options

| Command       | Subcommand        | Option          | Description                                                                 | Required | Default             |
| :------------ | :---------------- | :-------------- | :-------------------------------------------------------------------------- | :------- | :------------------ |
| `sns`         | `create-topic`    | `--name`        | Name of the SNS topic.                                                      | Yes      | -                   |
|               |                   | `--display-name`| Display name for the SNS topic.                                             | Yes      | -                   |
| `sns`         | `subscribe-topic` | `--topic-arn`   | ARN of the SNS topic.                                                       | Yes      | -                   |
|               |                   | `--protocol`    | Protocol for the subscription (email, sms, lambda, sqs, http, https).       | Yes      | -                   |
|               |                   | `--endpoint`    | Endpoint to subscribe (e.g., email address, phone number, Lambda ARN).      | Yes      | -                   |
| `sns`         | `publish-message` | `--topic-arn`   | ARN of the SNS topic.                                                       | Yes      | -                   |
|               |                   | `--subject`     | Subject of the message.                                                     | Yes      | -                   |
|               |                   | `--message`     | Body of the message.                                                        | Yes      | -                   |
| `lambda`      | `create-function` | `--name`        | Name of the Lambda function.                                                | Yes      | -                   |
|               |                   | `--runtime`     | Runtime for the Lambda function.                                            | No       | `python3.9`         |
|               |                   | `--role-arn`    | ARN of the IAM role for the Lambda function.                                | Yes      | -                   |
|               |                   | `--handler`     | Handler function.                                                           | No       | `lambda_function.handler` |
|               |                   | `--zip-file`    | Path to the deployment package zip file.                                    | Yes      | -                   |
|               |                   | `--description` | Description for the Lambda function.                                        | No       | `AlertManager Pro Lambda function` |
| `lambda`      | `add-permission`  | `--function-name`| Name of the Lambda function.                                                | Yes      | -                   |
|               |                   | `--statement-id`| Statement ID for the permission.                                            | Yes      | -                   |
|               |                   | `--action`      | API action.                                                                 | No       | `lambda:InvokeFunction` |
|               |                   | `--principal`   | AWS service or account that grants permission (e.g., `sns.amazonaws.com`).  | Yes      | -                   |
|               |                   | `--source-arn`  | ARN of the source invoking the function.                                    | Yes      | -                   |
| `eventbridge` | `put-rule`        | `--name`        | Name of the rule.                                                           | Yes      | -                   |
|               |                   | `--event-pattern`| Event pattern for the rule (JSON string).                                   | Yes      | -                   |
|               |                   | `--description` | Description for the rule.                                                   | No       | `EventBridge rule for AlertManager Pro` |
|               |                   | `--state`       | State of the rule (`ENABLED` or `DISABLED`).                                | No       | `ENABLED`           |
| `eventbridge` | `put-target`      | `--rule-name`   | Name of the rule.                                                           | Yes      | -                   |
|               |                   | `--target-id`   | ID of the target.                                                           | Yes      | -                   |
|               |                   | `--arn`         | ARN of the target.                                                          | Yes      | -                   |
|               |                   | `--input-transformer`| InputTransformer object as JSON string.                                     | No       | -                   |
| `opscenter`   | `create-opsitem`  | `--source`      | Origin of the OpsItem.                                                      | Yes      | -                   |
|               |                   | `--title`       | Title of the OpsItem.                                                       | Yes      | -                   |
|               |                   | `--description` | Description of the OpsItem.                                                 | Yes      | -                   |
|               |                   | `--severity`    | Severity of the OpsItem (1-5).                                              | Yes      | -                   |
|               |                   | `--category`    | Category of the OpsItem.                                                    | Yes      | -                   |
|               |                   | `--dedupe-string`| Deduplication string for the OpsItem.                                       | No       | -                   |

## Example Output

### Creating an SNS Topic

```
SNS Topic 'CriticalAlarms' created or already exists: arn:aws:sns:REGION:ACCOUNT_ID:CriticalAlarms
```

### Subscribing an Email

```
Subscribed your-email@example.com to SNS topic arn:aws:sns:REGION:ACCOUNT_ID:CriticalAlarms. Subscription ARN: arn:aws:sns:REGION:ACCOUNT_ID:CriticalAlarms:xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
```

### Creating an OpsItem

```
OpsItem created: opsitem-xxxxxxxxxxxxxxxxx
```

## Best Practices

*   **IAM Least Privilege**: Ensure that the IAM roles and users interacting with AlertManager Pro have only the necessary permissions to perform their tasks.
*   **CloudWatch Alarm Configuration**: Configure CloudWatch alarms with appropriate thresholds and evaluation periods to minimize false positives and negatives.
*   **SNS Topic Security**: Restrict access to SNS topics to authorized principals. Consider using KMS for encryption of sensitive notifications.
*   **Lambda Function Idempotency**: Design Lambda functions to be idempotent, meaning they can be invoked multiple times with the same input without causing unintended side effects.
*   **EventBridge Rule Granularity**: Create specific EventBridge rules for different types of alarms or services to maintain clarity and control over routing logic.
*   **OpsCenter Deduplication**: Utilize the `--dedupe-string` option when creating OpsItems to prevent the creation of multiple identical incidents for the same underlying issue.
*   **Testing**: Thoroughly test your alert routing and escalation paths in a non-production environment before deploying to production.

## License

This project is licensed under the MIT License - see the LICENSE file for details. (Note: A `LICENSE` file is not included in this output, but should be created in a real project.)

