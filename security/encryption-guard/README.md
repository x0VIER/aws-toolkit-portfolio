# EncryptionGuard

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python)](https://www.python.org/)
[![AWS](https://img.shields.io/badge/AWS-CLI%20&%20SDK-orange?logo=amazon-aws)](https://aws.amazon.com/)
[![License](https://img.shields.io/badge/License-MIT-green)](LICENSE)

## Overview

EncryptionGuard is an automated tool designed to help enforce encryption standards across critical AWS services: S3 buckets, EBS volumes, and RDS instances. It provides capabilities to check the current encryption status of these resources and, for S3 buckets, to automatically enforce default encryption (SSE-S3).

Ensuring data encryption at rest is a fundamental security best practice and often a compliance requirement. EncryptionGuard simplifies the process of identifying non-compliant resources and taking corrective action, thereby enhancing your AWS security posture.

## Key Features

*   **S3 Bucket Encryption Check**: Scans all S3 buckets in a specified region to identify those without default encryption.
*   **S3 Bucket Encryption Enforcement**: Automatically applies Server-Side Encryption with Amazon S3-managed keys (SSE-S3) as the default encryption for non-compliant S3 buckets.
*   **EBS Volume Encryption Check**: Identifies EBS volumes that are not encrypted.
*   **RDS Instance Encryption Check**: Verifies the encryption status of RDS database instances.
*   **Region and Profile Support**: Allows specifying AWS region and CLI profile for flexible execution.
*   **Comprehensive Logging**: Provides detailed output for auditing and troubleshooting.

## Installation

1.  **Prerequisites**:
    *   Python 3.8 or higher.
    *   `pip` (Python package installer).
    *   AWS CLI configured with appropriate credentials and permissions. The IAM user or role executing this tool requires the following permissions:
        *   `s3:ListAllMyBuckets`
        *   `s3:GetBucketEncryption`
        *   `s3:PutBucketEncryption` (if using `--enforce-s3`)
        *   `ec2:DescribeVolumes`
        *   `rds:DescribeDBInstances`

2.  **Clone the repository**:

    ```bash
    git clone https://github.com/your-org/encryptionguard.git # Replace with actual repo URL
    cd encryptionguard
    ```

3.  **Install dependencies**:

    ```bash
    pip install boto3
    ```

## Usage Examples

### Check S3 Bucket Encryption

To check the encryption status of all S3 buckets in `us-east-1`:

```bash
python encryption_guard.py --region us-east-1 --check-s3
```

### Enforce S3 Bucket Encryption

To check and enforce default encryption (SSE-S3) on all non-compliant S3 buckets in `us-east-1`:

```bash
python encryption_guard.py --region us-east-1 --enforce-s3
```

### Check EBS Volume Encryption

To check the encryption status of all EBS volumes in `us-east-1`:

```bash
python encryption_guard.py --region us-east-1 --check-ebs
```

### Check RDS Instance Encryption

To check the encryption status of all RDS instances in `us-east-1`:

```bash
python encryption_guard.py --region us-east-1 --check-rds
```

### Using a Specific AWS Profile

If you have multiple AWS CLI profiles configured, you can specify one using the `--profile` argument:

```bash
python encryption_guard.py --profile dev-account --check-s3
```

### Combining Checks

You can combine multiple checks in a single run:

```bash
python encryption_guard.py --region us-east-1 --check-s3 --check-ebs --check-rds
```

## Command-Line Options

| Option          | Type    | Description                                                                 | Default Value |
| :-------------- | :------ | :-------------------------------------------------------------------------- | :------------ |
| `--region`      | `str`   | AWS region to operate in (e.g., `us-east-1`).                               | None          |
| `--profile`     | `str`   | AWS CLI profile to use (e.g., `default`, `dev-account`).                    | None          |
| `--check-s3`    | `flag`  | Check S3 bucket encryption status.                                          | False         |
| `--enforce-s3`  | `flag`  | Enforce default encryption (SSE-S3) on non-compliant S3 buckets.            | False         |
| `--check-ebs`   | `flag`  | Check EBS volume encryption status.                                         | False         |
| `--check-rds`   | `flag`  | Check RDS instance encryption status.                                       | False         |

## Example Output

```
2025-10-05 10:30:01,123 - INFO - AWS session initialized for region: us-east-1
2025-10-05 10:30:01,124 - INFO - Checking S3 bucket encryption...
2025-10-05 10:30:01,500 - INFO - S3 bucket 'my-encrypted-bucket' has default encryption enabled.
2025-10-05 10:30:01,800 - WARNING - S3 bucket 'my-unencrypted-bucket' does NOT have default encryption enabled.
2025-10-05 10:30:01,801 - INFO - S3 bucket 'my-unencrypted-bucket' is not encrypted. Use --enforce to fix.
2025-10-05 10:30:02,000 - INFO - Checking EBS volume encryption...
2025-10-05 10:30:02,300 - INFO - EBS volume 'vol-0abcdef1234567890' is encrypted.
2025-10-05 10:30:02,600 - WARNING - EBS volume 'vol-0fedcba9876543210' is NOT encrypted.
2025-10-05 10:30:02,800 - INFO - Checking RDS instance encryption...
2025-10-05 10:30:03,100 - INFO - RDS instance 'my-encrypted-db' is encrypted.
2025-10-05 10:30:03,400 - WARNING - RDS instance 'my-unencrypted-db' is NOT encrypted.
```

## Best Practices

*   **Principle of Least Privilege**: Always grant the minimum necessary IAM permissions to the user or role executing EncryptionGuard.
*   **Regular Audits**: Schedule regular runs of EncryptionGuard to continuously monitor and enforce encryption standards.
*   **Backup Before Enforcement**: While S3 encryption enforcement is generally safe, always ensure you have proper backup and recovery strategies in place before making changes to production resources.
*   **Understand Limitations**: EBS volumes and RDS instances cannot be encrypted after creation. Non-compliant resources of these types must be replaced with encrypted versions. EncryptionGuard only *checks* their status.
*   **Version Control**: Keep your `encryption_guard.py` script under version control.

## Troubleshooting

*   **`botocore.exceptions.ClientError: An error occurred (AccessDenied) when calling the ...`**:
    This error indicates that your AWS credentials lack the necessary permissions to perform the requested action. Review the "Installation" section for required IAM permissions and ensure your AWS CLI profile or environment variables are correctly configured.
*   **No output for a resource type (e.g., S3 buckets)**:
    Ensure you have specified the correct AWS region and that there are resources of that type in the region. Also, verify that the `--check-s3`, `--check-ebs`, or `--check-rds` flags are correctly used.
*   **`Unknown options: --region` or `--profile`**:
    This usually means you are running an older version of Python or `argparse` is not correctly parsing arguments. Ensure you are using Python 3.8+ and `boto3` is installed correctly.
*   **S3 bucket enforcement fails**: If an S3 bucket already has a bucket policy that conflicts with encryption settings, enforcement might fail. Review the bucket policy or manually apply encryption.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
