# S3Syncer: Automated S3 Bucket Management

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?style=flat-square&logo=python)
![AWS](https://img.shields.io/badge/AWS-S3-orange?style=flat-square&logo=amazon-aws)
![License](https://img.shields.io/badge/License-MIT-green?style=flat-square)

## Overview

**S3Syncer** is a robust and versatile command-line interface (CLI) tool designed to streamline Amazon S3 bucket management. It provides essential functionalities for automated S3 bucket backup, cross-region replication, and ensures data integrity through various mechanisms. With S3Syncer, you can easily synchronize data between buckets, enable versioning for data protection, and implement intelligent lifecycle policies to optimize storage costs and compliance.

This tool is built using Python and leverages the `boto3` AWS SDK, offering a reliable and efficient solution for managing your S3 resources programmatically.

## Key Features

- **Bucket Synchronization**: Efficiently synchronize objects between two S3 buckets, including options for deleting missing objects in the destination.
- **Cross-Region Replication**: Facilitate data replication across different AWS regions for disaster recovery and reduced latency.
- **Versioning Management**: Easily enable versioning on S3 buckets to preserve, retrieve, and restore every version of every object stored.
- **Lifecycle Policy Management**: Define and apply lifecycle rules to transition objects to different storage classes (e.g., Standard-IA, Glacier) or expire them after a specified period, optimizing storage costs.
- **Integrity Verification**: Optionally verify data integrity using ETag comparison during synchronization and upload operations.
- **Command-Line Interface**: User-friendly CLI built with `argparse` for easy execution and automation.
- **Comprehensive Logging**: Detailed logging for all operations to aid in monitoring and troubleshooting.

## Installation

To use S3Syncer, you need Python 3.8+ and `pip` installed. It's recommended to use a virtual environment.

1. **Clone the repository (or download the script):**

   ```bash
   git clone https://github.com/your-repo/s3syncer.git # Replace with actual repo URL
   cd s3syncer
   ```

2. **Create and activate a virtual environment:**

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**

   ```bash
   pip install boto3
   ```

4. **Configure AWS Credentials:**

   Ensure your AWS credentials are configured. You can do this via:
   - AWS CLI (`aws configure`)
   - Environment variables (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION`)
   - IAM roles for EC2 instances or other AWS services.

   For more details, refer to the [boto3 documentation on credentials](https://boto3.amazonaws.com/v1/documentation/api/latest/guide/credentials.html).

## Usage Examples

All commands start with `python s3syncer.py` followed by the command and its arguments. You can specify the AWS region using `--region` for any command.

### 1. Synchronize Objects Between S3 Buckets

Synchronize `my-source-bucket` to `my-destination-bucket`. Only new or modified objects will be copied.

```bash
python s3syncer.py sync \
  --source-bucket my-source-bucket \
  --destination-bucket my-destination-bucket
```

Synchronize a specific prefix (`data/`) from `my-source-bucket` to `my-destination-bucket/backup/`, deleting objects in the destination that are no longer in the source, and verifying integrity.

```bash
python s3syncer.py sync \
  --source-bucket my-source-bucket \
  --destination-bucket my-destination-bucket \
  --source-prefix data/ \
  --dest-prefix backup/ \
  --delete-missing \
  --verify-integrity \
  --region us-west-2
```

### 2. Enable Versioning for an S3 Bucket

Enable versioning on `my-backup-bucket`.

```bash
python s3syncer.py enable-versioning \
  --bucket my-backup-bucket
```

### 3. Set a Lifecycle Policy for an S3 Bucket

Set a policy on `my-data-archive` to transition objects under the `logs/` prefix to Standard-IA after 30 days, then to Glacier after 90 days, and expire them after 365 days.

```bash
python s3syncer.py set-lifecycle \
  --bucket my-data-archive \
  --rule-id ArchiveLogsPolicy \
  --prefix logs/ \
  --days-to-ia 30 \
  --days-to-glacier 90 \
  --days-to-expire 365
```

Set a policy to expire noncurrent versions after 7 days for all objects in `my-versioned-bucket`.

```bash
python s3syncer.py set-lifecycle \
  --bucket my-versioned-bucket \
  --rule-id ExpireOldVersions \
  --days-to-expire-noncurrent 7
```

### 4. Get a Lifecycle Policy for an S3 Bucket

Retrieve and display the lifecycle policy for `my-data-archive`.

```bash
python s3syncer.py get-lifecycle \
  --bucket my-data-archive
```

## Command-Line Options

| Command           | Option                  | Type    | Default | Description                                                              |
| :---------------- | :---------------------- | :------ | :------ | :----------------------------------------------------------------------- |
| `sync`            | `--source-bucket`       | `str`   |         | **Required**. Name of the source S3 bucket.                              |
|                   | `--destination-bucket`  | `str`   |         | **Required**. Name of the destination S3 bucket.                         |
|                   | `--source-prefix`       | `str`   | `''`    | Prefix for objects in the source bucket to sync.                         |
|                   | `--dest-prefix`         | `str`   | `''`    | Prefix to apply to objects in the destination bucket.                    |
|                   | `--delete-missing`      | `flag`  | `False` | If set, deletes objects in destination not present in source.            |
|                   | `--verify-integrity`    | `flag`  | `False` | If set, verifies object integrity after copy (ETag comparison).          |
| `enable-versioning` | `--bucket`            | `str`   |         | **Required**. S3 bucket name to enable versioning on.                    |
| `set-lifecycle`   | `--bucket`            | `str`   |         | **Required**. S3 bucket name to apply policy to.                         |
|                   | `--rule-id`             | `str`   |         | **Required**. ID for the lifecycle rule.                                 |
|                   | `--prefix`              | `str`   | `''`    | Prefix for objects to apply rule to.                                     |
|                   | `--days-to-ia`          | `int`   |         | Days after creation to transition to Standard-IA.                        |
|                   | `--days-to-glacier`     | `int`   |         | Days after creation to transition to Glacier.                            |
|                   | `--days-to-expire`      | `int`   |         | Days after creation to expire objects.                                   |
|                   | `--days-to-expire-noncurrent` | `int` |         | Days after objects become noncurrent to expire them.                     |
| `get-lifecycle`   | `--bucket`            | `str`   |         | **Required**. S3 bucket name to retrieve policy from.                    |
| Global            | `--region`              | `str`   |         | AWS region to operate in (e.g., `us-east-1`). Overrides default config.  |

## Example Output

**Successful Sync Operation:**

```
2025-10-05 10:30:01,123 - INFO - S3Syncer initialized for region: us-east-1
2025-10-05 10:30:01,500 - INFO - Starting sync from s3://my-source-bucket/data/ to s3://my-destination-bucket/backup/
2025-10-05 10:30:01,800 - INFO - Listed 2 objects in s3://my-source-bucket/data/
2025-10-05 10:30:02,100 - INFO - Listed 1 objects in s3://my-destination-bucket/backup/
2025-10-05 10:30:02,500 - INFO - Copying data/file1.txt from my-source-bucket to my-destination-bucket/backup/file1.txt
2025-10-05 10:30:02,900 - INFO - Successfully copied data/file1.txt
2025-10-05 10:30:03,200 - INFO - Deleting missing object backup/old_file.txt from my-destination-bucket
2025-10-05 10:30:03,500 - INFO - Successfully deleted backup/old_file.txt
2025-10-05 10:30:03,800 - INFO - Sync from my-source-bucket to my-destination-bucket completed.
```

**Error during Upload:**

```
2025-10-05 10:35:10,000 - INFO - S3Syncer initialized for region: us-east-1
2025-10-05 10:35:10,300 - ERROR - Error uploading /path/to/local/file.txt to non-existent-bucket/file.txt: An error occurred (NoSuchBucket) when calling the PutObject operation: The specified bucket does not exist
2025-10-05 10:35:10,301 - CRITICAL - An unhandled error occurred: An error occurred (NoSuchBucket) when calling the PutObject operation: The specified bucket does not exist
```

## Best Practices

- **Least Privilege**: Always grant your AWS credentials the minimum necessary permissions required for S3Syncer to perform its operations. For example, if only syncing, grant `s3:GetObject` on source and `s3:PutObject`, `s3:DeleteObject` on destination.
- **Versioning**: For critical data, always enable versioning on your S3 buckets to protect against accidental deletions or overwrites.
- **Lifecycle Policies**: Regularly review and optimize your S3 lifecycle policies to manage storage costs effectively by transitioning data to cheaper storage classes or expiring old data.
- **Cross-Region Replication**: For business continuity and disaster recovery, consider setting up cross-region replication between buckets in different AWS regions.
- **Integrity Verification**: While S3 provides strong data durability, using the `--verify-integrity` flag for critical synchronization tasks adds an extra layer of confidence, especially for single-part uploads where ETag matches MD5.
- **Logging**: Monitor the logs generated by S3Syncer to track operations, identify potential issues, and ensure successful data management.
- **Testing**: Before deploying to production, thoroughly test your S3Syncer commands in a staging environment with non-critical data.

## License

This project is licensed under the MIT License - see the LICENSE file for details. (Note: A `LICENSE` file is not provided in this output, but should be created in a real project.)

