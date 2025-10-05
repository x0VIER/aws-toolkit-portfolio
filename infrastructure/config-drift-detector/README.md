
# ConfigDrift Detector

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?style=for-the-badge&logo=python)
![AWS](https://img.shields.io/badge/AWS-CLI%20&%20Boto3-orange?style=for-the-badge&logo=amazon-aws)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

## Overview

The **ConfigDrift Detector** is a powerful AWS automation tool designed to monitor your AWS resources for configuration drift from their Infrastructure as Code (IaC) definitions. It helps maintain the desired state of your cloud infrastructure by identifying discrepancies between your defined configurations (e.g., in JSON files) and the actual configurations of your AWS resources. This tool generates comprehensive reconciliation reports, enabling you to quickly pinpoint and address unauthorized changes or misconfigurations.

## Key Features

*   **Drift Detection**: Compares the desired state defined in IaC files with the current state of AWS resources.
*   **Multi-Resource Support**: Currently supports S3 buckets and EC2 instances, with extensibility for more AWS services.
*   **Customizable IaC Definitions**: Uses simple JSON files to define the expected configuration of your resources.
*   **Region-Aware**: Allows specifying the AWS region for resource monitoring.
*   **Detailed Reporting**: Generates easy-to-read reports highlighting all detected configuration drifts.
*   **Command-Line Interface (CLI)**: Simple and intuitive CLI for easy execution and integration into CI/CD pipelines.

## Installation

1.  **Prerequisites**:
    *   Python 3.8 or higher.
    *   `pip` (Python package installer).
    *   AWS CLI configured with appropriate credentials and permissions to access the resources you intend to monitor.

2.  **Clone the Repository**:
    ```bash
    git clone https://github.com/your-org/config-drift-detector.git # Replace with actual repo URL
    cd config-drift-detector
    ```

3.  **Install Dependencies**:
    ```bash
    pip install boto3
    ```

## Usage Examples

### 1. Define Your IaC Configuration

Create a JSON file (e.g., `iac_definitions.json`) that specifies the desired state of your AWS resources. The `Type` field should correspond to the Boto3 client name (e.g., `s3`, `ec2`). The `Properties` field should contain the desired configuration attributes.

**`iac_definitions.json` example:**

```json
{
    "my-s3-bucket": {
        "Type": "s3",
        "Name": "my-unique-application-bucket",
        "Properties": {
            "LocationConstraint": "us-east-1"
        }
    },
    "my-web-server": {
        "Type": "ec2",
        "Name": "web-server-prod",
        "Properties": {
            "InstanceType": "t2.micro",
            "State": {"Name": "running"}
        }
    }
}
```

### 2. Run the Drift Detector

Execute the script, providing the path to your IaC definition file and optionally the AWS region.

```bash
python config_drift_detector.py --iac-file iac_definitions.json --region us-east-1
```

### 3. Get JSON Output

To get the output in a compact JSON format, use the `--output-format json` option.

```bash
python config_drift_detector.py --iac-file iac_definitions.json --output-format json
```

## Command-Line Options

| Option            | Type   | Required | Default             | Description                                                               |
| :---------------- | :----- | :------- | :------------------ | :------------------------------------------------------------------------ |
| `--iac-file`      | `str`  | Yes      | None                | Path to the IaC definition file (JSON format).                            |
| `--region`        | `str`  | No       | `us-east-1`         | AWS region to operate in. Overrides `AWS_REGION` environment variable.    |
| `--output-format` | `str`  | No       | `pretty-json`       | Output format for the drift report. Choices: `json`, `pretty-json`.       |

## Example Output

### No Drift Detected

```
INFO:root:Checking s3 'my-unique-application-bucket' for drift...
INFO:root:Resource s3 'my-unique-application-bucket' is IN_SYNC.
INFO:root:Checking ec2 'web-server-prod' for drift...
INFO:root:Resource ec2 'web-server-prod' is IN_SYNC.
INFO:root:No drift detected for any monitored resources.
```

### Drift Detected (pretty-json format)

```json
{
    "my-s3-bucket": {
        "ResourceType": "s3",
        "ResourceName": "my-unique-application-bucket",
        "DriftDetails": {
            "LocationConstraint": {
                "desired": "us-east-1",
                "current": "eu-west-1",
                "status": "DRIFTED"
            }
        }
    },
    "my-web-server": {
        "ResourceType": "ec2",
        "ResourceName": "web-server-prod",
        "DriftDetails": {
            "InstanceType": {
                "desired": "t2.micro",
                "current": "m5.large",
                "status": "DRIFTED"
            }
        }
    }
}
```

## Best Practices

*   **Least Privilege**: Ensure the AWS credentials used by this tool have only the necessary read-only permissions to describe the resources you are monitoring.
*   **Version Control IaC**: Always keep your `iac_definitions.json` files under version control (e.g., Git) to track changes and maintain a history of your desired infrastructure state.
*   **Automate with CI/CD**: Integrate the ConfigDrift Detector into your CI/CD pipeline to automatically check for drift after deployments or on a scheduled basis.
*   **Regular Monitoring**: Schedule regular runs of this tool (e.g., hourly or daily) to quickly detect and respond to configuration changes.
*   **Extend Resource Support**: The `get_aws_resource_config` function is designed to be extensible. Add logic for more AWS resource types as needed to cover your entire infrastructure.

## License

This project is licensed under the MIT License - see the LICENSE file for details. (Note: A `LICENSE` file is not included in this example, but should be added in a real project.)

