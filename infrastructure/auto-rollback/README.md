
# AutoRollback: Intelligent AWS Deployment Monitoring and Rollback

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white) 
![AWS](https://img.shields.io/badge/AWS-Cloud-orange?logo=amazon-aws&logoColor=white) 
![License](https://img.shields.io/badge/License-MIT-green)

## Overview

`AutoRollback` is a robust and intelligent command-line tool designed to enhance the reliability of your AWS deployments. It actively monitors specified AWS deployments (currently supporting CodeDeploy) and CloudWatch alarms for failure conditions. Upon detecting a failure, `AutoRollback` automatically initiates a rollback procedure and can send notifications via AWS SNS, ensuring minimal downtime and operational stability.

This tool is ideal for DevOps teams and engineers looking to automate the detection and remediation of deployment issues, reducing the need for manual intervention during critical deployment phases.

## Key Features

- **Automated Deployment Monitoring**: Continuously tracks the status of AWS CodeDeploy deployments.
- **CloudWatch Alarm Integration**: Monitors specified CloudWatch alarms for `ALARM` states, indicating potential issues.
- **Intelligent Failure Detection**: Identifies failed deployments based on CodeDeploy status or CloudWatch alarm states.
- **Automated Rollback**: Triggers rollback procedures for failed CodeDeploy deployments.
- **SNS Notifications**: Sends real-time alerts on deployment status, failures, and rollback actions.
- **Configurable Monitoring**: Allows customization of monitoring intervals and maximum duration.
- **Comprehensive Logging**: Provides detailed logs for auditing and troubleshooting.
- **Command-Line Interface**: Easy to use with `argparse` for flexible execution.

## Installation

1.  **Prerequisites**:
    *   Python 3.8 or higher.
    *   `pip` (Python package installer).
    *   AWS CLI configured with appropriate credentials and permissions to interact with CodeDeploy, CloudWatch, and SNS.

2.  **Clone the repository**:
    ```bash
    git clone https://github.com/your-repo/autorollback.git # Replace with actual repo URL
    cd autorollback
    ```

3.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```
    *(Create a `requirements.txt` file with `boto3` inside the `autorollback` directory)*

    ```bash
    echo "boto3" > requirements.txt
    ```

## Usage Examples

### Example 1: Monitor a CodeDeploy deployment and trigger rollback

This example monitors a CodeDeploy deployment and will trigger a simulated rollback if the deployment fails. Notifications will be sent to the specified SNS topic.

```bash
python autorollback.py \
  --deployment-id d-XXXXXXXXX \
  --deployment-type CodeDeploy \
  --region us-east-1 \
  --sns-topic-arn arn:aws:sns:us-east-1:123456789012:MyDeploymentAlerts
```

### Example 2: Monitor a CodeDeploy deployment and a CloudWatch alarm

This example monitors a CodeDeploy deployment and also checks a CloudWatch alarm. If either indicates a failure, a rollback is initiated.

```bash
python autorollback.py \
  --deployment-id d-YYYYYYYYY \
  --deployment-type CodeDeploy \
  --region us-west-2 \
  --cloudwatch-alarm-name "MyApplicationErrorsAlarm" \
  --monitor-interval 60
```

### Example 3: Basic monitoring without SNS notifications

Monitors a CodeDeploy deployment with default settings and no SNS notifications.

```bash
python autorollback.py \
  --deployment-id d-ZZZZZZZZZ \
  --deployment-type CodeDeploy \
  --region eu-central-1
```

## Command-Line Options

| Option                      | Description                                                                                             | Required | Default        |
| :-------------------------- | :------------------------------------------------------------------------------------------------------ | :------- | :------------- |
| `--deployment-id`           | Identifier for the deployment (e.g., CodeDeploy deployment ID).                                         | Yes      | None           |
| `--deployment-type`         | Type of deployment to monitor. Currently only `CodeDeploy` is supported.                                | Yes      | None           |
| `--region`                  | AWS region where the deployment is located (e.g., `us-east-1`).                                         | Yes      | None           |
| `--cloudwatch-alarm-name`   | Optional: Name of a CloudWatch alarm to monitor for failure (e.g., in `ALARM` state).                   | No       | None           |
| `--sns-topic-arn`           | Optional: ARN of an SNS topic for sending notifications.                                                | No       | None           |
| `--monitor-interval`        | Interval in seconds to check deployment status or CloudWatch alarm state.                               | No       | 30             |
| `--max-monitor-duration`    | Maximum duration in seconds to monitor the deployment before timing out.                                | No       | 3600 (1 hour)  |

## Example Output

```
2025-10-05 10:00:01,123 - INFO - Starting AutoRollback monitoring for deployment d-XXXXXXXXX (CodeDeploy) in us-east-1...
2025-10-05 10:00:01,123 - INFO - CodeDeploy Deployment d-XXXXXXXXX status: InProgress
2025-10-05 10:00:31,123 - INFO - CodeDeploy Deployment d-XXXXXXXXX status: InProgress
2025-10-05 10:01:01,123 - ERROR - CodeDeploy deployment d-XXXXXXXXX detected as Failed.
2025-10-05 10:01:01,123 - WARNING - Deployment d-XXXXXXXXX detected as failed. Initiating rollback...
2025-10-05 10:01:01,123 - WARNING - Simulating rollback for CodeDeploy deployment d-XXXXXXXXX. In a real scenario, you would deploy the last known good revision.
2025-10-05 10:01:01,123 - INFO - SNS notification sent to arn:aws:sns:us-east-1:123456789012:MyDeploymentAlerts with subject: AutoRollback: Deployment d-XXXXXXXXX Failed - Rollback Initiated
```

## Best Practices

-   **Least Privilege**: Ensure the AWS credentials used by `AutoRollback` have only the necessary permissions for CodeDeploy (read/write), CloudWatch (read), and SNS (publish).
-   **Idempotency**: Design your rollback procedures to be idempotent, meaning they can be run multiple times without causing unintended side effects.
-   **Testing**: Thoroughly test your `AutoRollback` configurations in a staging environment before applying them to production.
-   **Monitoring**: Complement `AutoRollback` with broader monitoring and alerting systems to get a holistic view of your deployment health.
-   **Version Control**: Keep your `autorollback.py` script and `requirements.txt` under version control.

## License

This project is licensed under the MIT License - see the LICENSE file for details. (Note: A `LICENSE` file is not provided in this output, but should be created in a real project.)

