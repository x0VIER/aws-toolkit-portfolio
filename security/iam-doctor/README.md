
# IAM Doctor

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![AWS](https://img.shields.io/badge/AWS-IAM-orange?logo=amazon-aws&logoColor=white)](https://aws.amazon.com/iam/)
[![License](https://img.shields.io/badge/License-MIT-green)](https://opensource.org/licenses/MIT)

## Overview

**IAM Doctor** is a comprehensive, production-ready AWS Identity and Access Management (IAM) audit tool designed to enhance the security posture of your AWS accounts. It automates the detection of common IAM security vulnerabilities, including unused credentials, overly permissive policies, and security misconfigurations. Beyond identification, IAM Doctor provides actionable auto-fix recommendations to guide you in remediating these issues, promoting the principle of least privilege and improving overall cloud security.

## Key Features

*   **Unused Credential Detection**: Identifies IAM user access keys and console passwords that have not been used for a configurable period, helping to reduce attack surface.
*   **Overly Permissive Policy Analysis**: Scans customer-managed IAM policies for statements that grant excessive permissions, such as wildcard actions on all resources (`"Action": "*", "Resource": "*"`).
*   **Security Misconfiguration Checks**: Detects common security misconfigurations, starting with IAM users lacking Multi-Factor Authentication (MFA).
*   **Auto-Fix Recommendations**: Generates clear, actionable recommendations for each identified finding, assisting in the remediation process.
*   **Command-Line Interface (CLI)**: Easy-to-use CLI built with `argparse` for flexible execution and integration into CI/CD pipelines or security workflows.
*   **Boto3 Integration**: Leverages the official AWS SDK for Python (`boto3`) for reliable and secure interaction with AWS services.
*   **Professional Code Structure**: Written in Python with comprehensive docstrings, comments, and robust error handling, adhering to AWS and Python best practices.

## Installation

1.  **Prerequisites**:
    *   Python 3.8 or higher
    *   AWS CLI configured with appropriate credentials and permissions to perform IAM read actions (`iam:List*`, `iam:Get*`).

2.  **Clone the repository**:
    ```bash
    git clone https://github.com/your-org/iam-doctor.git # Replace with actual repo URL
    cd iam-doctor
    ```

3.  **Install dependencies**:
    ```bash
    pip install boto3
    ```

## Usage Examples

### Basic Audit

To run a full audit for unused credentials, overly permissive policies, and security misconfigurations:

```bash
python iam_doctor.py --audit-unused-credentials --audit-overly-permissive-policies --audit-security-misconfigurations
```

### Audit with Specific AWS Profile and Region

If you manage multiple AWS accounts or need to specify a region:

```bash
python iam_doctor.py --profile my-dev-account --region us-east-1 --audit-unused-credentials
```

### Customize Inactivity Threshold

Change the number of days after which credentials are considered unused (default is 90 days):

```bash
python iam_doctor.py --audit-unused-credentials --inactivity-threshold 180
```

### Audit for Overly Permissive Policies Only

```bash
python iam_doctor.py --audit-overly-permissive-policies
```

## Command-Line Options

| Option                               | Type    | Description                                                                                             | Default   |
| :----------------------------------- | :------ | :------------------------------------------------------------------------------------------------------ | :-------- |
| `--profile`                          | `str`   | Use a specific AWS profile from your credentials file.                                                  | `None`    |
| `--region`                           | `str`   | Specify the AWS region to audit.                                                                        | `None`    |
| `--audit-unused-credentials`         | `flag`  | Audit for unused IAM credentials (access keys and console passwords).                                   | `False`   |
| `--audit-overly-permissive-policies` | `flag`  | Audit for overly permissive IAM policies (e.g., wildcard permissions).                                  | `False`   |
| `--audit-security-misconfigurations` | `flag`  | Audit for common IAM security misconfigurations (e.g., users without MFA).                              | `False`   |
| `--inactivity-threshold`             | `int`   | Number of days after which credentials are considered unused. Applies to `--audit-unused-credentials`. | `90`      |

## Example Output

```json
Finding unused credentials...
Finding overly permissive policies...
Finding security misconfigurations...

--- Audit Findings ---
[
  {
    "type": "unused_access_key",
    "user": "test-user",
    "access_key_id": "AKIAIOSFODNN7EXAMPLE",
    "last_used": "2025-01-01T12:00:00+00:00",
    "message": "Access key not used in 278 days."
  },
  {
    "type": "mfa_not_enabled",
    "user": "admin-user",
    "message": "IAM user does not have MFA enabled."
  },
  {
    "type": "overly_permissive_policy",
    "policy_name": "AllAccessPolicy",
    "policy_arn": "arn:aws:iam::123456789012:policy/AllAccessPolicy",
    "statement": {
      "Action": "*",
      "Resource": "*",
      "Effect": "Allow"
    },
    "message": "Policy allows all actions on all resources (wildcard access)."
  }
]

--- Fix Recommendations ---
[
  {
    "finding_type": "unused_access_key",
    "user": "test-user",
    "access_key_id": "AKIAIOSFODNN7EXAMPLE",
    "recommendation": "Consider deactivating or deleting access key AKIAIOSFODNN7EXAMPLE for user test-user."
  },
  {
    "finding_type": "mfa_not_enabled",
    "user": "admin-user",
    "recommendation": "Enforce MFA for user admin-user to enhance security. Use `aws iam enable-mfa-device`."
  },
  {
    "finding_type": "overly_permissive_policy",
    "policy_name": "AllAccessPolicy",
    "policy_arn": "arn:aws:iam::123456789012:policy/AllAccessPolicy",
    "recommendation": "Revise policy AllAccessPolicy to follow the principle of least privilege. Avoid wildcard actions and resources."
  }
]
```

## Best Practices

*   **Principle of Least Privilege**: Always grant only the permissions required to perform a task. IAM Doctor helps identify deviations from this principle.
*   **Regular Audits**: Schedule regular audits with IAM Doctor to continuously monitor your IAM environment for new vulnerabilities.
*   **MFA Everywhere**: Enforce Multi-Factor Authentication (MFA) for all IAM users, especially those with elevated privileges.
*   **Rotate Credentials**: Regularly rotate access keys and passwords. IAM Doctor can help identify credentials that are not being used, which can then be safely rotated or removed.
*   **Avoid Root User**: Never use the AWS account root user for daily tasks. Create administrative IAM users instead and secure them with strong passwords and MFA.
*   **Managed Policies**: Prefer AWS managed policies or customer-managed policies over inline policies for better reusability and centralized management.

## Troubleshooting

*   **`NoCredentialsError`**: This error indicates that `boto3` cannot find your AWS credentials. Ensure your AWS CLI is configured (`aws configure`) or that `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, and `AWS_SESSION_TOKEN` environment variables are set.
*   **`AccessDenied` Error**: If you encounter `AccessDenied` errors, your AWS credentials lack the necessary permissions to perform the IAM actions. Ensure the IAM user or role running IAM Doctor has at least `iam:List*` and `iam:Get*` permissions for all IAM resources.
*   **Empty Findings**: If IAM Doctor reports "No issues found" but you suspect there are issues, double-check that you have enabled the relevant audit options (e.g., `--audit-unused-credentials`). Also, verify the `inactivity-threshold` if auditing for unused credentials.
*   **Slow Execution**: For large AWS accounts with many IAM users and policies, the audit might take some time. This is expected as the tool needs to make multiple API calls to AWS.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details. (Note: A `LICENSE` file should be created in the project root.)

