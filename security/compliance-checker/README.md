# AWS Compliance Checker

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white) ![AWS](https://img.shields.io/badge/AWS-CLI%20&%20Boto3-orange?logo=amazon-aws&logoColor=white) ![License](https://img.shields.io/badge/License-MIT-green)

## Overview

The **AWS Compliance Checker** is a powerful command-line tool designed to scan your AWS environment against multiple industry-standard compliance frameworks, including CIS Benchmarks, PCI-DSS, and HIPAA. It helps identify non-compliant resources and provides detailed reports with remediation guidance, enabling you to maintain a secure and compliant cloud infrastructure.

## Key Features

*   **Multi-Framework Scanning**: Supports CIS, PCI-DSS, and HIPAA compliance checks.
*   **Region Flexibility**: Scan specific AWS regions or all available regions.
*   **Detailed Reporting**: Generates compliance reports in text, JSON, or CSV formats.
*   **Remediation Guidance**: Provides actionable steps to address identified compliance issues.
*   **Boto3 Integration**: Leverages the AWS SDK for Python (Boto3) for robust interaction with AWS services.
*   **Command-Line Interface**: Easy-to-use CLI for quick and efficient scans.

## Installation

### Prerequisites

*   **Python 3.8+**: Ensure Python is installed on your system.
*   **AWS CLI**: Configured with appropriate credentials and permissions to access your AWS environment. The tool will use the credentials configured for your AWS CLI.

    ```bash
    aws configure
    ```

### Steps

1.  **Clone the repository (or download the script)**:

    ```bash
    git clone https://github.com/your-org/aws-compliance-checker.git
    cd aws-compliance-checker
    ```

2.  **Install dependencies**:

    ```bash
    pip install boto3
    ```

## Usage Examples

### Basic Scan (CIS and HIPAA in all regions, text output)

```bash
python main.py --framework cis hipaa
```

### Scan a Specific Region (PCI-DSS in `us-east-1`, JSON output to file)

```bash
python main.py --framework pci-dss --region us-east-1 --output-format json --output-file pci-dss-report-us-east-1.json
```

### Scan Multiple Frameworks and Regions (CIS, PCI-DSS, HIPAA in `eu-west-1`, CSV output)

```bash
python main.py --framework cis pci-dss hipaa --region eu-west-1 --output-format csv
```

## Command-Line Options

| Option            | Description                                                                 | Required | Choices                  | Default     |
| :---------------- | :-------------------------------------------------------------------------- | :------- | :----------------------- | :---------- |
| `--framework`     | Specify one or more compliance frameworks to check.                         | Yes      | `cis`, `pci-dss`, `hipaa` | None        |
| `--region`        | Specify the AWS region to scan. Scans all regions if not provided.          | No       | AWS Region Codes         | All regions |
| `--output-format` | Specify the output format for the compliance report.                        | No       | `json`, `csv`, `text`    | `text`      |
| `--output-file`   | Specify a file to write the report to. Prints to stdout if not provided.    | No       | File Path                | stdout      |

## Example Output

```text
2025-10-05 10:00:00,000 - INFO - Starting AWS Compliance Checker for frameworks: cis, hipaa
2025-10-05 10:00:00,000 - INFO - Scanning across all available regions: us-east-1, us-west-2
2025-10-05 10:00:00,000 - INFO - Scanning region: us-east-1
2025-10-05 10:00:00,000 - INFO - Executing CIS compliance checks in us-east-1...
2025-10-05 10:00:00,000 - INFO - [CIS] Performing checks in us-east-1...
2025-10-05 10:00:00,000 - INFO - Executing HIPAA compliance checks in us-east-1...
2025-10-05 10:00:00,000 - INFO - [HIPAA] Performing checks in us-east-1...
2025-10-05 10:00:00,000 - INFO - Scanning region: us-west-2
2025-10-05 10:00:00,000 - INFO - Executing CIS compliance checks in us-west-2...
2025-10-05 10:00:00,000 - INFO - [CIS] Performing checks in us-west-2...
2025-10-05 10:00:00,000 - INFO - Executing HIPAA compliance checks in us-west-2...
2025-10-05 10:00:00,000 - INFO - [HIPAA] Performing checks in us-west-2...
2025-10-05 10:00:00,000 - INFO - Generating report in text format...

AWS Compliance Report
==============================

Framework: CIS
Region: us-east-1
Resource: S3 Bucket A
Status: Non-Compliant
Details: Public access enabled
Remediation: Disable public access
--------------------

Framework: CIS
Region: us-east-1
Resource: IAM User X
Status: Compliant
Details: MFA enabled
Remediation: N/A
--------------------

Framework: HIPAA
Region: us-east-1
Resource: RDS Instance Z
Status: Non-Compliant
Details: No encryption at rest
Remediation: Enable RDS encryption
--------------------

Framework: HIPAA
Region: us-east-1
Resource: CloudTrail
Status: Compliant
Details: Logging enabled
Remediation: N/A
--------------------

Framework: CIS
Region: us-west-2
Resource: S3 Bucket A
Status: Non-Compliant
Details: Public access enabled
Remediation: Disable public access
--------------------

Framework: CIS
Region: us-west-2
Resource: IAM User X
Status: Compliant
Details: MFA enabled
Remediation: N/A
--------------------

Framework: HIPAA
Region: us-west-2
Resource: RDS Instance Z
Status: Non-Compliant
Details: No encryption at rest
Remediation: Enable RDS encryption
--------------------

Framework: HIPAA
Region: us-west-2
Resource: CloudTrail
Status: Compliant
Details: Logging enabled
Remediation: N/A
--------------------

2025-10-05 10:00:00,000 - INFO - Report successfully written to stdout
2025-10-05 10:00:00,000 - INFO - Compliance check completed.
```

## Best Practices

*   **Least Privilege**: Ensure the AWS credentials used by this tool have only the necessary permissions to perform compliance checks. Avoid using root credentials or overly permissive IAM roles.
*   **Regular Scans**: Schedule regular compliance scans to continuously monitor your AWS environment for deviations from compliance standards.
*   **Automated Remediation (Caution)**: While this tool provides remediation guidance, consider automating remediation steps only after thorough testing and understanding of their impact. Manual review is often recommended for critical findings.
*   **Version Control**: Keep your `main.py` script and `README.md` under version control (e.g., Git) to track changes and collaborate effectively.
*   **Logging**: Review the tool's log output for detailed information on scan progress and any errors encountered.

## Troubleshooting

*   **`botocore.exceptions.ClientError: An error occurred (AuthFailure)`**: This usually indicates that your AWS credentials are not configured correctly or lack the necessary permissions. Run `aws configure` and verify your IAM user/role policies.
*   **`No module named 'boto3'`**: The `boto3` library is not installed. Run `pip install boto3`.
*   **No regions found**: Ensure your AWS CLI is configured and you have access to at least one AWS region. The tool queries EC2 to get available regions.
*   **Incomplete report**: If the report seems incomplete, check the logs for any errors during the scanning process. Ensure the IAM role has permissions to describe all relevant resources for the chosen frameworks.

## License

This project is licensed under the MIT License - see the `LICENSE` file for details. (Note: A `LICENSE` file is not included in this submission but would typically be present in a full project.)

