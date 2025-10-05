
import argparse
import logging
import sys

import boto3
from botocore.exceptions import ClientError

# Configure logging
logging.basicConfig(level=logging.INFO, format=\'%(asctime)s - %(levelname)s - %(message)s\')
logger = logging.getLogger(__name__)

class EncryptionGuard:
    """
    EncryptionGuard automates the enforcement of encryption standards across AWS resources
    including S3 buckets, EBS volumes, and RDS instances.
    """

    def __init__(self, region_name=None, profile_name=None):
        """
        Initializes the EncryptionGuard with AWS session details.

        Args:
            region_name (str, optional): The AWS region to operate in. Defaults to None.
            profile_name (str, optional): The AWS CLI profile to use. Defaults to None.
        """
        try:
            self.session = boto3.Session(region_name=region_name, profile_name=profile_name)
            self.s3_client = self.session.client(\'s3\')
            self.ec2_client = self.session.client(\'ec2\')
            self.rds_client = self.session.client(\'rds\')
            logger.info(f"AWS session initialized for region: {self.session.region_name}")
        except ClientError as e:
            logger.error(f"Failed to initialize AWS session: {e}")
            sys.exit(1)

    def _check_s3_bucket_encryption(self, bucket_name):
        """
        Checks if an S3 bucket has default encryption enabled.

        Args:
            bucket_name (str): The name of the S3 bucket.

        Returns:
            bool: True if the bucket has default encryption, False otherwise.
        """
        try:
            response = self.s3_client.get_bucket_encryption(Bucket=bucket_name)
            if \'ServerSideEncryptionConfiguration\' in response:
                logger.info(f"S3 bucket \'{bucket_name}\' has default encryption enabled.")
                return True
            else:
                logger.warning(f"S3 bucket \'{bucket_name}\' does NOT have default encryption enabled.")
                return False
        except ClientError as e:
            if e.response[\'Error\'][\'Code\'] == \'ServerSideEncryptionConfigurationNotFoundError\':
                logger.warning(f"S3 bucket \'{bucket_name}\' does NOT have default encryption enabled.")
                return False
            else:
                logger.error(f"Error checking S3 bucket \'{bucket_name}\' encryption: {e}")
                return False

    def _enforce_s3_bucket_encryption(self, bucket_name):
        """
        Enforces default encryption (SSE-S3) on an S3 bucket.

        Args:
            bucket_name (str): The name of the S3 bucket.

        Returns:
            bool: True if encryption was enforced successfully, False otherwise.
        """
        try:
            self.s3_client.put_bucket_encryption(
                Bucket=bucket_name,
                ServerSideEncryptionConfiguration={
                    \'Rules\': [
                        {
                            \'ApplyServerSideEncryptionByDefault\': {
                                \'SSEAlgorithm\': \'AES256\'
                            }
                        },
                    ]
                }
            )
            logger.info(f"Successfully enforced default encryption (SSE-S3) on S3 bucket \'{bucket_name}\'.")
            return True
        except ClientError as e:
            logger.error(f"Failed to enforce encryption on S3 bucket \'{bucket_name}\': {e}")
            return False

    def check_s3_encryption(self, enforce=False):
        """
        Checks and optionally enforces encryption for all S3 buckets in the region.

        Args:
            enforce (bool): If True, enforce encryption on non-compliant buckets.
        """
        logger.info("Checking S3 bucket encryption...")
        buckets = self.s3_client.list_buckets()
        for bucket in buckets[\'Buckets\']:
            bucket_name = bucket[\'Name\']
            if not self._check_s3_bucket_encryption(bucket_name):
                if enforce:
                    logger.info(f"Attempting to enforce encryption on S3 bucket \'{bucket_name}\'.")
                    self._enforce_s3_bucket_encryption(bucket_name)
                else:
                    logger.info(f"S3 bucket \'{bucket_name}\' is not encrypted. Use --enforce to fix.")

    def _check_ebs_volume_encryption(self, volume_id):
        """
        Checks if an EBS volume is encrypted.

        Args:
            volume_id (str): The ID of the EBS volume.

        Returns:
            bool: True if the volume is encrypted, False otherwise.
        """
        try:
            response = self.ec2_client.describe_volumes(VolumeIds=[volume_id])
            volume = response[\'Volumes\'][0]
            if volume[\'Encrypted\']:
                logger.info(f"EBS volume \'{volume_id}\' is encrypted.")
                return True
            else:
                logger.warning(f"EBS volume \'{volume_id}\' is NOT encrypted.")
                return False
        except ClientError as e:
            logger.error(f"Error checking EBS volume \'{volume_id}\' encryption: {e}")
            return False

    def check_ebs_encryption(self):
        """
        Checks encryption for all EBS volumes in the region.
        Note: EBS volumes cannot be encrypted after creation. Unencrypted volumes must be replaced.
        """
        logger.info("Checking EBS volume encryption...")
        response = self.ec2_client.describe_volumes()
        for volume in response[\'Volumes\']:
            volume_id = volume[\'VolumeId\']
            self._check_ebs_volume_encryption(volume_id)

    def _check_rds_instance_encryption(self, db_instance_identifier):
        """
        Checks if an RDS instance is encrypted.

        Args:
            db_instance_identifier (str): The identifier of the RDS instance.

        Returns:
            bool: True if the instance is encrypted, False otherwise.
        """
        try:
            response = self.rds_client.describe_db_instances(DBInstanceIdentifier=db_instance_identifier)
            instance = response[\'DBInstances\'][0]
            if instance[\'StorageEncrypted\']:
                logger.info(f"RDS instance \'{db_instance_identifier}\' is encrypted.")
                return True
            else:
                logger.warning(f"RDS instance \'{db_instance_identifier}\' is NOT encrypted.")
                return False
        except ClientError as e:
            logger.error(f"Error checking RDS instance \'{db_instance_identifier}\' encryption: {e}")
            return False

    def check_rds_encryption(self):
        """
        Checks encryption for all RDS instances in the region.
        Note: RDS instances cannot be encrypted after creation. Unencrypted instances must be replaced.
        """
        logger.info("Checking RDS instance encryption...")
        response = self.rds_client.describe_db_instances()
        for instance in response[\'DBInstances\']:
            db_instance_identifier = instance[\'DBInstanceIdentifier\']
            self._check_rds_instance_encryption(db_instance_identifier)

def main():
    parser = argparse.ArgumentParser(
        description="Automated encryption enforcement tool for AWS S3, EBS, and RDS."
    )
    parser.add_argument(\'--region\', type=str, help=\'AWS region to operate in.\')
    parser.add_argument(\'--profile\', type=str, help=\'AWS CLI profile to use.\')
    parser.add_argument(\'--check-s3\', action=\'store_true\', help=\'Check S3 bucket encryption.\')
    parser.add_argument(\'--enforce-s3\', action=\'store_true\', help=\'Enforce default encryption (SSE-S3) on S3 buckets.\')
    parser.add_argument(\'--check-ebs\', action=\'store_true\', help=\'Check EBS volume encryption.\')
    parser.add_argument(\'--check-rds\', action=\'store_true\', help=\'Check RDS instance encryption.\')

    args = parser.parse_args()

    if not any([args.check_s3, args.enforce_s3, args.check_ebs, args.check_rds]):
        parser.print_help()
        sys.exit(1)

    guard = EncryptionGuard(region_name=args.region, profile_name=args.profile)

    if args.check_s3 or args.enforce_s3:
        guard.check_s3_encryption(enforce=args.enforce_s3)

    if args.check_ebs:
        guard.check_ebs_encryption()

    if args.check_rds:
        guard.check_rds_encryption()

if __name__ == \'__main__\':
    main()

