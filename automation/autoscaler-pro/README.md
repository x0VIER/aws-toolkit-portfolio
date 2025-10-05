# AutoScaler Pro

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![AWS](https://img.shields.io/badge/AWS-Automation-orange?logo=amazon-aws&logoColor=white)](https://aws.amazon.com/)
[![License](https://img.shields.io/badge/License-MIT-green)](https://opensource.org/licenses/MIT)

## Overview

**AutoScaler Pro** is an intelligent command-line tool designed to automate the scaling of AWS EC2 Auto Scaling Groups (ASGs) and ECS Services. It leverages custom CloudWatch metrics and a simple predictive algorithm (moving average) to make informed scaling decisions, helping to optimize resource utilization and maintain application performance. This tool provides a flexible and robust solution for managing dynamic workloads in your AWS environment.

## Key Features

*   **Intelligent Scaling Decisions**: Utilizes CloudWatch metrics and a moving average prediction to anticipate capacity needs.
*   **EC2 Auto Scaling Group Management**: Adjusts the desired capacity of EC2 ASGs based on defined thresholds.
*   **ECS Service Scaling**: Modifies the desired task count for ECS services within specified clusters.
*   **Custom Metric Support**: Works with any CloudWatch metric, allowing for highly tailored scaling policies.
*   **Command-Line Interface (CLI)**: Easy-to-use interface for executing scaling operations.
*   **Robust Error Handling**: Includes comprehensive error handling and logging for operational visibility.
*   **Boto3 Integration**: Built on the official AWS SDK for Python, ensuring reliable interaction with AWS services.

## Installation

1.  **Prerequisites**:
    *   Python 3.8 or higher.
    *   AWS CLI configured with appropriate credentials and default region. Ensure your AWS credentials have permissions to:
        *   `cloudwatch:GetMetricStatistics`
        *   `autoscaling:DescribeAutoScalingGroups`
        *   `autoscaling:SetDesiredCapacity`
        *   `ecs:DescribeServices`
        *   `ecs:UpdateService`

2.  **Clone the repository**:

    ```bash
    git clone https://github.com/your-repo/autoscaler-pro.git # Replace with actual repo URL
    cd autoscaler-pro
    ```

3.  **Install dependencies**:

    ```bash
    pip install boto3
    ```

4.  **Make the script executable**:

    ```bash
    chmod +x autoscaler_pro.py
    ```

## Usage Examples

### EC2 Auto Scaling Group

Scale an EC2 ASG based on CPU Utilization:

```bash
./autoscaler_pro.py ec2 \
  --asg-name my-web-app-asg \
  --metric-name CPUUtilization \
  --namespace AWS/EC2 \
  --statistic Average \
  --period 300 \
  --scale-up-threshold 70.0 \
  --scale-down-threshold 30.0 \
  --adjustment-type ChangeInCapacity \
  --adjustment-value 1 \
  --region us-east-1
```

Scale an EC2 ASG based on a custom metric (e.g., `RequestCount` from an ALB):

```bash
./autoscaler_pro.py ec2 \
  --asg-name my-api-asg \
  --metric-name RequestCount \
  --namespace AWS/ApplicationELB \
  --statistic Sum \
  --period 60 \
  --scale-up-threshold 1000.0 \
  --scale-down-threshold 200.0 \
  --adjustment-type PercentChangeInCapacity \
  --adjustment-value 10 \
  --region us-west-2
```

### ECS Service

Scale an ECS service based on Memory Utilization:

```bash
./autoscaler_pro.py ecs \
  --cluster-name production-cluster \
  --service-name frontend-service \
  --metric-name MemoryUtilization \
  --namespace AWS/ECS \
  --statistic Average \
  --period 300 \
  --scale-up-threshold 75.0 \
  --scale-down-threshold 25.0 \
  --adjustment-value 1 \
  --region eu-west-1
```

## Command-Line Options

### Global Options

| Option    | Type    | Default             | Description                                       |
| :-------- | :------ | :------------------ | :------------------------------------------------ |
| `--region`| `str`   | Environment/Config  | AWS region (e.g., `us-east-1`).                   |
| `--debug` | `flag`  | `False`             | Enable debug logging for verbose output.          |

### `ec2` Subcommand Options

| Option                   | Type    | Default            | Description                                                                 |
| :----------------------- | :------ | :----------------- | :-------------------------------------------------------------------------- |
| `--asg-name`             | `str`   | *Required*         | Name of the EC2 Auto Scaling Group.                                         |
| `--metric-name`          | `str`   | `CPUUtilization`   | CloudWatch metric name (e.g., `CPUUtilization`, `NetworkIn`).               |
| `--namespace`            | `str`   | `AWS/EC2`          | CloudWatch metric namespace (e.g., `AWS/EC2`, `AWS/ApplicationELB`).        |
| `--statistic`            | `str`   | `Average`          | CloudWatch statistic (`Average`, `Sum`, `Maximum`, `Minimum`, `SampleCount`). |
| `--period`               | `int`   | `300`              | Period in seconds for metric data points (e.g., `300` for 5 minutes).       |
| `--scale-up-threshold`   | `float` | *Required*         | Metric value to trigger a scale-up action.                                  |
| `--scale-down-threshold` | `float` | *Required*         | Metric value to trigger a scale-down action.                                |
| `--adjustment-type`      | `str`   | `ChangeInCapacity` | Type of capacity adjustment (`ChangeInCapacity`, `ExactCapacity`, `PercentChangeInCapacity`). |
| `--adjustment-value`     | `int`   | `1`                | The value to adjust capacity by (e.g., number of instances).                |

### `ecs` Subcommand Options

| Option                   | Type    | Default            | Description                                                                 |
| :----------------------- | :------ | :----------------- | :-------------------------------------------------------------------------- |\n| `--cluster-name`         | `str`   | *Required*         | Name of the ECS cluster.                                                    |
| `--service-name`         | `str`   | *Required*         | Name of the ECS service.                                                    |
| `--metric-name`          | `str`   | `CPUUtilization`   | CloudWatch metric name (e.g., `CPUUtilization`, `MemoryUtilization`).       |
| `--namespace`            | `str`   | `AWS/ECS`          | CloudWatch metric namespace (e.g., `AWS/ECS`).                              |
| `--statistic`            | `str`   | `Average`          | CloudWatch statistic (`Average`, `Sum`, `Maximum`, `Minimum`, `SampleCount`). |
| `--period`               | `int`   | `300`              | Period in seconds for metric data points (e.g., `300` for 5 minutes).       |
| `--scale-up-threshold`   | `float` | *Required*         | Metric value to trigger a scale-up action.                                  |
| `--scale-down-threshold` | `float` | *Required*         | Metric value to trigger a scale-down action.                                |
| `--adjustment-value`     | `int`   | `1`                | The number of tasks to adjust by.                                           |

## Example Output

**Successful EC2 Scale-Up:**

```
2025-10-05 10:30:00,123 - INFO - Processing EC2 ASG: my-web-app-asg with metric: CPUUtilization
2025-10-05 10:30:00,456 - INFO - Predicted value (72.50) is above scale-up threshold (70.0).
2025-10-05 10:30:00,789 - INFO - Scaling up ASG 'my-web-app-asg' from 3 to 4.
2025-10-05 10:30:01,112 - INFO - Successfully updated desired capacity for ASG 'my-web-app-asg' to 4.
```

**No Scaling Action Required for ECS:**

```
2025-10-05 10:35:00,123 - INFO - Processing ECS Service: frontend-service in cluster: production-cluster with metric: MemoryUtilization
2025-10-05 10:35:00,456 - INFO - Predicted value (45.20) is within thresholds (up: 75.0, down: 25.0). No action.
2025-10-05 10:35:00,789 - INFO - No scaling action required for ECS service 'frontend-service'. Current desired: 3.
```

**Error Example:**

```
2025-10-05 10:40:00,123 - ERROR - Auto Scaling Group 'non-existent-asg' not found.
```

## Best Practices

1.  **IAM Permissions**: Always follow the principle of least privilege. Grant only the necessary CloudWatch, Auto Scaling, and ECS permissions to the IAM role or user executing this script.
2.  **CloudWatch Alarms**: While this tool provides intelligent scaling, consider setting up CloudWatch Alarms for critical metrics to act as a fallback or for notification purposes.
3.  **Testing**: Thoroughly test your scaling configurations in a non-production environment before deploying to production.
4.  **Monitoring**: Monitor the effects of your auto-scaling policies. Observe changes in resource utilization, application performance, and costs.
5.  **Cooldown Periods**: AWS Auto Scaling Groups and ECS services have built-in cooldown periods. Be mindful of these when configuring your `adjustment-value` and execution frequency to prevent rapid, oscillatory scaling.
6.  **Predictive Algorithm**: The current moving average is a basic predictive model. For highly volatile workloads, consider integrating with more advanced forecasting services or custom machine learning models.

## Troubleshooting

*   **`Failed to initialize AWS clients`**: This usually indicates an issue with your AWS credentials or region configuration. Ensure your `~/.aws/credentials` and `~/.aws/config` files are correctly set up, or provide the `--region` argument.
*   **`No metric data found`**: Verify the `metric-name`, `namespace`, `dimensions` (implicitly derived from ASG/ECS name), and `period` are correct. Ensure CloudWatch is collecting data for the specified resource.
*   **`Auto Scaling Group '...' not found` or `ECS Service '...' not found`**: Double-check the `--asg-name`, `--cluster-name`, and `--service-name` arguments for typos or incorrect values.
*   **Unexpected Scaling Behavior**: Review your `--scale-up-threshold` and `--scale-down-threshold` values. Also, check the `adjustment-type` and `adjustment-value` to ensure they align with your desired scaling increments.
*   **Permissions Errors**: If you encounter `AccessDenied` errors, update your IAM policy to grant the necessary permissions as outlined in the [Installation](#installation) section.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details. (Note: A `LICENSE` file is not provided here, but would typically be included in a real project.)

