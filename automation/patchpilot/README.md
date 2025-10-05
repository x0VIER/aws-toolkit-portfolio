# PatchPilot

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python)](https://www.python.org/)
[![AWS](https://img.shields.io/badge/AWS-CLI%20&%20SDK-orange?logo=amazon-aws)](https://aws.amazon.com/)
[![License](https://img.shields.io/badge/License-MIT-green)](https://opensource.org/licenses/MIT)

## Overview

**PatchPilot** is a robust, command-line interface (CLI) tool designed to automate OS and package patching for Amazon EC2 fleets using AWS Systems Manager (SSM). It streamlines the process of maintaining instance compliance, offering functionalities for initiating patch scans, performing installations, retrieving compliance status, generating detailed reports, and scheduling recurring patching operations. This tool is built with `boto3`, the AWS SDK for Python, ensuring seamless integration with your AWS environment.

## Key Features

*   **Automated Patching**: Initiate on-demand patch scans and installations across your EC2 instances.
*   **Targeting Flexibility**: Target instances by explicit Instance IDs or by AWS tags, allowing for granular control over patching operations.
*   **Compliance Reporting**: Retrieve and generate detailed patch compliance reports in JSON or CSV format.
*   **Scheduled Operations**: Schedule recurring patch scans or installations using AWS Systems Manager State Manager associations with cron expressions.
*   **Patch Baseline Management**: List available patch baselines and specify a custom baseline for operations.
*   **Error Handling**: Robust error handling and logging for reliable operation.
*   **Command-Line Interface**: Easy-to-use CLI built with `argparse` for straightforward execution.

## Installation

### Prerequisites

*   **Python 3.8+**: Ensure Python is installed on your system.
*   **AWS CLI Configured**: You need to have the AWS CLI installed and configured with appropriate credentials and a default region. PatchPilot uses these credentials to interact with AWS services.
    ```bash
    aws configure
    ```
*   **IAM Permissions**: The AWS credentials used by PatchPilot must have permissions for the following SSM and EC2 actions:
    *   `ssm:SendCommand`
    *   `ssm:DescribeInstanceInformation`
    *   `ssm:DescribeInstancePatchStates`
    *   `ssm:DescribePatchBaselines`
    *   `ssm:GetPatchBaseline`
    *   `ssm:CreateAssociation`
    *   `ec2:DescribeInstances`

### Steps

1.  **Clone the repository (or download the script)**:
    ```bash
    git clone https://github.com/your-repo/patchpilot.git # Replace with actual repo URL
    cd patchpilot
    ```

2.  **Install dependencies**:
    ```bash
    pip install boto3
    ```

## Usage

PatchPilot provides several commands to manage your patching operations. All commands support a `--region` argument to specify the AWS region, overriding your default configured region.

### General Syntax

```bash
python patchpilot.py [command] [options]
```

### Commands

#### `scan` - Initiate a patch scan

Scans target instances for missing patches without installing them.

```bash
python patchpilot.py scan --instance-ids i-0abcdef1234567890 i-0fedcba9876543210
python patchpilot.py scan --tags Environment=Production
python patchpilot.py scan --tags Environment=Development Project=WebApp --baseline-id pb-0abcdef1234567890
```

#### `install` - Initiate patch installation

Installs missing patches on target instances.

```bash
python patchpilot.py install --instance-ids i-0abcdef1234567890
python patchpilot.py install --tags Role=WebServer
```

#### `compliance` - Retrieve patch compliance status

Gets the current patch compliance status for specified instances.

```bash
python patchpilot.py compliance --instance-ids i-0abcdef1234567890
python patchpilot.py compliance --tags Environment=Staging
python patchpilot.py compliance # Get compliance for all managed instances
```

#### `report` - Generate a detailed compliance report

Generates a comprehensive report of patch compliance. Supports JSON (default) and CSV output formats.

```bash
python patchpilot.py report --tags Environment=Production --output-format json
python patchpilot.py report --instance-ids i-0abcdef1234567890 --output-format csv > compliance_report.csv
python patchpilot.py report --output-format csv # Report for all managed instances
```

#### `schedule` - Schedule patch operations

Creates an SSM State Manager association to schedule recurring patch scans or installations.

```bash
python patchpilot.py schedule scan --tags Environment=Development --cron-expression "cron(0 2 * * ? *)"
python patchpilot.py schedule install --instance-ids i-0abcdef1234567890 --cron-expression "cron(0 3 ? * MON-FRI *)" --baseline-id pb-0abcdef1234567890
```

#### `list-baselines` - List available patch baselines

Lists all patch baselines configured in your AWS account.

```bash
python patchpilot.py list-baselines
```

### Command-Line Options

| Option            | Description                                                                 | Required | Default             |
| :---------------- | :-------------------------------------------------------------------------- | :------- | :------------------ |
| `--region`        | AWS region to operate in (e.g., `us-east-1`).                               | No       | Configured AWS CLI  |
| `--instance-ids`  | Space-separated list of EC2 instance IDs (e.g., `i-1234567890abcdef0`).     | No       | All managed instances |
| `--tags`          | Space-separated list of `Key=Value` pairs to filter instances (e.g., `Environment=Production`). | No       | All managed instances |
| `--baseline-id`   | ID of the patch baseline to use (e.g., `pb-0abcdef1234567890`).             | No       | Account default     |
| `--output-format` | Output format for reports (`json` or `csv`).                                | No       | `json`              |
| `--cron-expression` | Cron expression for scheduling (e.g., `"cron(0 2 * * ? *)"`).             | Yes (for `schedule`) | N/A                 |

## Example Output

### `compliance` command (JSON output)

```json
[
    {
        "InstanceId": "i-0abcdef1234567890",
        "PatchGroup": "production-servers",
        "BaselineId": "pb-0abcdef1234567890",
        "OperationStartTime": "2025-10-05T10:00:00+00:00",
        "OperationEndTime": "2025-10-05T10:15:00+00:00",
        "Operation": "Scan",
        "RebootOption": "NoReboot",
        "CriticalNonCompliantCount": 0,
        "SecurityNonCompliantCount": 1,
        "OtherNonCompliantCount": 2,
        "CompliantCount": 15,
        "FailedCount": 0,
        "MissingCount": 3
    },
    {
        "InstanceId": "i-0fedcba9876543210",
        "PatchGroup": "development-servers",
        "BaselineId": "pb-0fedcba9876543210",
        "OperationStartTime": "2025-10-05T09:00:00+00:00",
        "OperationEndTime": "2025-10-05T09:10:00+00:00",
        "Operation": "Scan",
        "RebootOption": "NoReboot",
        "CriticalNonCompliantCount": 0,
        "SecurityNonCompliantCount": 0,
        "OtherNonCompliantCount": 0,
        "CompliantCount": 20,
        "FailedCount": 0,
        "MissingCount": 0
    }
]
```

### `report` command (CSV output)

```csv
InstanceId,PatchGroup,BaselineId,OperationStartTime,OperationEndTime,Operation,RebootOption,CriticalNonCompliantCount,SecurityNonCompliantCount,OtherNonCompliantCount,CompliantCount,FailedCount,MissingCount
i-0abcdef1234567890,production-servers,pb-0abcdef1234567890,2025-10-05T10:00:00+00:00,2025-10-05T10:15:00+00:00,Scan,NoReboot,0,1,2,15,0,3
i-0fedcba9876543210,development-servers,pb-0fedcba9876543210,2025-10-05T09:00:00+00:00,2025-10-05T09:10:00+00:00,Scan,NoReboot,0,0,0,20,0,0
```

## Best Practices

*   **Least Privilege IAM**: Always adhere to the principle of least privilege when configuring IAM roles and policies for PatchPilot. Grant only the necessary permissions.
*   **Tagging Strategy**: Implement a consistent tagging strategy for your EC2 instances. This allows for effective targeting and management of patching operations.
*   **Patch Baselines**: Utilize custom patch baselines to define approved patches for your environments. This provides greater control over what gets installed.
*   **Testing**: Always test patching operations in a non-production environment before deploying to production.
*   **Monitoring**: Monitor SSM Command execution status and CloudWatch logs for any issues during patching operations.
*   **Maintenance Windows**: For production environments, consider using SSM Maintenance Windows for more controlled and scheduled patching, especially for operations that might require reboots. While PatchPilot uses State Manager for scheduling, Maintenance Windows offer more advanced features for coordinating tasks.

## Troubleshooting

*   **`AccessDeniedException`**: Ensure your AWS credentials have the necessary IAM permissions as listed in the [Prerequisites](#prerequisites) section.
*   **Instances not found**: Verify that the instance IDs are correct and that instances targeted by tags actually have those tags applied. Also, ensure the instances are managed by SSM (SSM Agent is installed and running).
*   **Command fails to execute**: Check the SSM Command output for specific error messages. Ensure the SSM Agent on the target instances is healthy and can communicate with the SSM service.
*   **Invalid cron expression**: Double-check the cron expression format. AWS SSM State Manager uses a specific cron syntax. Refer to the [AWS documentation for cron expressions](https://docs.aws.amazon.com/systems-manager/latest/userguide/reference-cron-and-rate-expressions.html).
*   **`ValueError: No instance IDs provided or found`**: This typically means that the `--instance-ids` or `--tags` arguments did not resolve to any active EC2 instances managed by SSM. Verify your inputs.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details. (Note: A `LICENSE` file is not provided in this task, but would typically be included in a real project.)

