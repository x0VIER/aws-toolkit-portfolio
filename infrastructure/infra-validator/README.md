
# InfraValidator

![Python Version](https://img.shields.io/badge/Python-3.x-blue.svg)
![AWS Compatibility](https://img.shields.io/badge/AWS-Compatible-orange.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## Overview

InfraValidator is a robust, pre-deployment validation tool designed for AWS infrastructure. It automates the process of identifying potential security vulnerabilities, cost inefficiencies, and compliance deviations within your AWS environment before they are deployed. By integrating InfraValidator into your development or CI/CD pipeline, you can proactively ensure your infrastructure code adheres to best practices and organizational standards.

## Key Features

*   **Automated Security Checks:** Scans for common security misconfigurations, including overly permissive IAM policies, publicly accessible S3 buckets, and insecure security group rules.
*   **Cost Optimization Insights:** Identifies potential cost savings by detecting unattached EBS volumes and unassociated Elastic IPs.
*   **Compliance Validation:** Verifies adherence to foundational compliance standards, such as ensuring multi-region CloudTrail logging and MFA for the root account.
*   **Customizable Checks:** Allows users to specify which checks to run, providing flexibility for different environments and requirements.
*   **Detailed, Actionable Reports:** Generates clear and structured output in both human-readable text and machine-parseable JSON formats, highlighting findings with severity levels and affected resources.
*   **Boto3 Integration:** Leverages the official AWS SDK for Python (Boto3) for reliable and efficient interaction with AWS services.

## Installation

To get started with InfraValidator, follow these steps:

### Prerequisites

*   **Python 3.x:** Ensure you have Python 3.x installed on your system.
*   **pip:** Python's package installer, usually comes with Python.
*   **AWS CLI Configured:** You need to have the AWS Command Line Interface (CLI) installed and configured with appropriate credentials and default region. InfraValidator uses these credentials to interact with your AWS account.

### Steps

1.  **Clone the repository:**

    ```bash
    git clone https://github.com/your-repo/infravalidator.git
    cd infravalidator
    ```
    *(Note: Replace `https://github.com/your-repo/infravalidator.git` with the actual repository URL if this tool were hosted on GitHub.)*

2.  **Install dependencies:**

    ```bash
    pip install boto3
    ```

## Usage Examples

InfraValidator is designed to be easy to use via the command line. Below are several examples demonstrating its capabilities.

### Basic Scan

Run all available checks in a specified AWS region using your default AWS CLI profile:

```bash
python infravalidator.py --region us-east-1
```

### Scan with Specific Checks

Execute only a subset of checks, for instance, to focus on S3 public access and IAM wildcard policies:

```bash
python infravalidator.py --region us-east-1 --checks S3_PUBLIC_ACCESS,IAM_WILDCARDS
```

### Scan with a Specific AWS Profile

If you manage multiple AWS accounts or roles, you can specify an AWS CLI profile:

```bash
python infravalidator.py --region us-east-1 --profile dev-account
```

### Output to JSON

For programmatic consumption or integration with other tools, you can output findings in JSON format:

```bash
python infravalidator.py --region us-east-1 --output-format json > report.json
```

### Verbose Output (Future Enhancement)

While currently not fully implemented for detailed logging, the `--verbose` flag is available for future enhancements to provide more granular output:

```bash
python infravalidator.py --region us-east-1 --verbose
```

## Command-Line Options

The following table details the command-line arguments available for InfraValidator:

| Option            | Description                                                               | Type       | Required |
| :---------------- | :------------------------------------------------------------------------ | :--------- | :------- |
| `--region`        | The AWS region to perform checks in (e.g., `us-east-1`).                  | `string`   | Yes      |
| `--profile`       | The AWS CLI profile to use for authentication (e.g., `dev-account`).      | `string`   | No       |
| `--checks`        | A comma-separated list of specific checks to run (e.g., `S3_PUBLIC_ACCESS,IAM_WILDCARDS`). If omitted, all checks will be executed. | `list`     | No       |
| `--output-format` | The desired output format for findings (`text` or `json`). Default is `text`. | `string`   | No       |
| `--verbose`       | Enable verbose output. Currently a placeholder for future detailed logging. | `boolean`  | No       |

## Example Output

### Text Output Example

```text
Running S3_PUBLIC_ACCESS check...
Running S3_ENCRYPTION check...
Running IAM_WILDCARDS check...
Running SECURITY_GROUP_INGRESS check...
Running UNATTACHED_EBS_VOLUMES check...
Running UNASSOCIATED_ELASTIC_IPS check...
Running CLOUDTRAIL_ALL_REGIONS check...
Running ROOT_ACCOUNT_MFA check...

--- InfraValidator Findings ---
Severity: HIGH
Check: S3_PUBLIC_ACCESS
Message: S3 bucket does not have all Block Public Access settings enabled.
Resource ID: my-public-bucket-123
Resource Type: AWS::S3::Bucket
Region: us-east-1
-------------------------------
Severity: HIGH
Check: IAM_WILDCARDS
Message: IAM policy allows all actions ('*') on Managed Policy: AdministratorAccess.
Resource ID: Managed Policy: AdministratorAccess
Resource Type: AWS::IAM::Policy
Region: us-east-1
-------------------------------
Severity: LOW
Check: UNATTACHED_EBS_VOLUMES
Message: Unattached EBS volume found.
Resource ID: vol-0abcdef1234567890
Resource Type: AWS::EC2::Volume
Region: us-east-1
-------------------------------
```

### JSON Output Example

```json
[
  {
    "severity": "HIGH",
    "check_name": "S3_PUBLIC_ACCESS",
    "message": "S3 bucket does not have all Block Public Access settings enabled.",
    "resource_id": "my-public-bucket-123",
    "resource_type": "AWS::S3::Bucket",
    "region": "us-east-1"
  },
  {
    "severity": "HIGH",
    "check_name": "IAM_WILDCARDS",
    "message": "IAM policy allows all actions ('*') on Managed Policy: AdministratorAccess.",
    "resource_id": "Managed Policy: AdministratorAccess",
    "resource_type": "AWS::IAM::Policy",
    "region": "us-east-1"
  },
  {
    "severity": "LOW",
    "check_name": "UNATTACHED_EBS_VOLUMES",
    "message": "Unattached EBS volume found.",
    "resource_id": "vol-0abcdef1234567890",
    "resource_type": "AWS::EC2::Volume",
    "region": "us-east-1"
  }
]
```

## Best Practices

To maximize the effectiveness of InfraValidator, consider the following best practices:

*   **Integrate into CI/CD Pipelines:** Automate InfraValidator runs as part of your continuous integration and continuous deployment workflows to catch issues early.
*   **Regularly Review Findings:** Periodically review the reports generated by InfraValidator to understand your infrastructure's security posture, cost efficiency, and compliance status.
*   **Prioritize High-Severity Issues:** Address findings with `HIGH` or `CRITICAL` severity first, as these often represent the most significant risks.
*   **Customize Checks:** Tailor the checks to your organization's specific needs and compliance requirements.
*   **Maintain Least Privilege:** Ensure the AWS credentials used by InfraValidator follow the principle of least privilege, granting only the necessary permissions to perform its checks.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

*(Note: A `LICENSE` file would typically be included in the root of the repository.)*

