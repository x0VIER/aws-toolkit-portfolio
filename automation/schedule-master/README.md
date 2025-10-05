# ScheduleMaster

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![AWS](https://img.shields.io/badge/AWS-Automation-orange?logo=amazon-aws&logoColor=white)](https://aws.amazon.com/)
[![License](https://img.shields.io/badge/License-MIT-green)](https://opensource.org/licenses/MIT)

## Overview

**ScheduleMaster** is a powerful and flexible AWS automation tool designed to optimize cloud costs by centrally managing the start and stop schedules of your EC2 instances and RDS databases. By leveraging AWS resource tagging, ScheduleMaster ensures that your non-production resources are only running when needed, leading to significant savings and improved operational efficiency.

This tool is built with Python and utilizes the `boto3` AWS SDK, providing a robust and reliable solution for scheduling your AWS resources.

## Key Features

*   **Cost Optimization**: Automatically stops resources during off-hours and starts them during business hours.
*   **Tag-Based Scheduling**: Define start and stop times directly on your AWS resources using simple tags (`ScheduleStart`, `ScheduleStop`, `ScheduleTimezone`).
*   **Multi-Service Support**: Supports both Amazon EC2 instances and Amazon RDS databases.
*   **Timezone Awareness**: Handles scheduling across different timezones by respecting the `ScheduleTimezone` tag.
*   **Command-Line Interface (CLI)**: Easy-to-use CLI for executing schedules for specific services or all services.
*   **Logging**: Comprehensive logging for monitoring and troubleshooting.

## Installation

1.  **Prerequisites**
    *   Python 3.8 or higher
    *   `pip` (Python package installer)
    *   AWS Account with appropriate permissions to describe, start, and stop EC2 instances and RDS databases.
    *   AWS CLI configured with credentials, or IAM roles for EC2 instances.

2.  **Clone the Repository**

    ```bash
    git clone https://github.com/your-repo/schedulemaster.git
    cd schedulemaster
    ```

    *(Note: Replace `https://github.com/your-repo/schedulemaster.git` with the actual repository URL if available.)*

3.  **Install Dependencies**

    ```bash
    pip install boto3 pytz
    ```

## Usage Examples

ScheduleMaster operates by looking for specific tags on your AWS resources. You need to tag your EC2 instances and RDS databases with the following tags:

*   `ScheduleStart`: The time in `HH:MM` format (e.g., `09:00`) when the resource should start.
*   `ScheduleStop`: The time in `HH:MM` format (e.g., `17:00`) when the resource should stop.
*   `ScheduleTimezone`: The [IANA timezone name](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones) (e.g., `America/New_York`, `Europe/London`) for the schedule.

### Example EC2 Instance Tags:

| Key              | Value             |
| :--------------- | :---------------- |
| `ScheduleStart`  | `08:00`           |
| `ScheduleStop`   | `18:00`           |
| `ScheduleTimezone` | `America/Los_Angeles` |

### Example RDS Database Tags:

| Key              | Value             |
| :--------------- | :---------------- |
| `ScheduleStart`  | `09:00`           |
| `ScheduleStop`   | `17:00`           |
| `ScheduleTimezone` | `Europe/Berlin`   |

### Running ScheduleMaster

Execute the script from your terminal:

```bash
python schedulemaster.py --help
```

#### Process all services (EC2 and RDS) in the default configured region:

```bash
python schedulemaster.py
```

#### Process only EC2 instances in a specific region:

```bash
python schedulemaster.py --service ec2 --region us-east-1
```

#### Process only RDS databases in a specific region:

```bash
python schedulemaster.py --service rds --region eu-west-1
```

## Command-Line Options

| Option      | Type   | Choices       | Default | Description                                                              |
| :---------- | :----- | :------------ | :------ | :----------------------------------------------------------------------- |
| `--region`  | `str`  | -             | -       | AWS region to operate in (e.g., `us-east-1`). Overrides default Boto3 region. |
| `--service` | `str`  | `ec2`, `rds`, `all` | `all`   | Specify which service to process.                                        |

## Example Output

```
2025-10-05 10:00:01,123 - INFO - ScheduleMaster initialized for region: us-east-1
2025-10-05 10:00:01,124 - INFO - Processing EC2 instances...
2025-10-05 10:00:01,500 - INFO - EC2 instance i-0abcdef1234567890 scheduled to stop at 10:00 in America/New_York.
2025-10-05 10:00:01,550 - INFO - Stopping EC2 instances: [i-0abcdef1234567890]
2025-10-05 10:00:02,000 - INFO - Processing RDS instances...
2025-10-05 10:00:02,300 - INFO - No RDS instances to start.
2025-10-05 10:00:02,350 - INFO - RDS instance my-db-instance scheduled to start at 10:00 in Europe/London.
2025-10-05 10:00:02,400 - INFO - Starting RDS instances: [my-db-instance]
```

## Best Practices

*   **IAM Permissions**: Ensure the IAM role or user running ScheduleMaster has the minimum necessary permissions (`ec2:DescribeInstances`, `ec2:StartInstances`, `ec2:StopInstances`, `rds:DescribeDBInstances`, `rds:ListTagsForResource`, `rds:StartDBInstance`, `rds:StopDBInstance`).
*   **CloudWatch Events/Lambda**: For continuous automation, deploy ScheduleMaster as an AWS Lambda function triggered by CloudWatch Events (e.g., every 5-15 minutes).
*   **Tagging Strategy**: Implement a consistent tagging strategy across your AWS environment. Consider using AWS Tag Editor or Resource Groups for bulk tagging.
*   **Monitoring**: Monitor the logs generated by ScheduleMaster (e.g., in CloudWatch Logs) to ensure schedules are being executed as expected.
*   **Testing**: Thoroughly test your schedules in a non-production environment before applying them to critical resources.

## Troubleshooting

*   **Instances not starting/stopping**: 
    *   Verify that the `ScheduleStart`, `ScheduleStop`, and `ScheduleTimezone` tags are correctly applied to your resources.
    *   Check the `ScheduleTimezone` value against the [IANA timezone database](https://en.wikipedia.org/wiki/List_of_tz_database_time_zones).
    *   Ensure the IAM role/user has the necessary permissions.
    *   Review the script logs for any errors or warnings.
*   **`UnknownTimeZoneError`**: This error indicates an invalid timezone name in the `ScheduleTimezone` tag. Refer to the IANA timezone database link above for correct names.
*   **`botocore.exceptions.ClientError`**: This usually points to issues with AWS credentials or insufficient IAM permissions. Double-check your AWS CLI configuration and IAM policies.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
