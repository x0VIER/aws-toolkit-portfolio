
import argparse
import logging
import os
import hashlib
from datetime import datetime

import boto3
from botocore.exceptions import ClientError

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class S3Syncer:
    """A tool for automated S3 bucket backup and cross-region replication with versioning, 
    lifecycle policies, and integrity verification.
    """

    def __init__(self, region_name=None):
        """Initializes the S3Syncer with an optional AWS region.

        Args:
            region_name (str, optional): The AWS region to use. Defaults to None, 
                                         which means boto3 will use the default configured region.
        """
        try:
            self.s3_client = boto3.client('s3', region_name=region_name)
            self.s3_resource = boto3.resource('s3', region_name=region_name)
            logger.info(f"S3Syncer initialized for region: {self.s3_client.meta.region_name}")
        except ClientError as e:
            logger.error(f"Error initializing S3 client: {e}")
            raise

    def _calculate_md5(self, file_path):
        """Calculates the MD5 hash of a local file.

        Args:
            file_path (str): The path to the local file.

        Returns:
            str: The MD5 hash of the file in hexadecimal format.
        """
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()

    def _verify_etag(self, local_file_path, s3_object_key, bucket_name):
        """Verifies the integrity of an S3 object by comparing its ETag with the local file's MD5.
        Note: S3 ETags for multi-part uploads are not simple MD5 hashes.

        Args:
            local_file_path (str): Path to the local file.
            s3_object_key (str): Key of the S3 object.
            bucket_name (str): Name of the S3 bucket.

        Returns:
            bool: True if ETag matches (for single-part uploads), False otherwise.
        """
        try:
            response = self.s3_client.head_object(Bucket=bucket_name, Key=s3_object_key)
            etag = response['ETag'].strip('"')
            local_md5 = self._calculate_md5(local_file_path)

            if '-' in etag: # Multi-part upload ETag
                logger.warning(f"Cannot directly compare ETag for multi-part upload {s3_object_key}. "
                               f"S3 ETag: {etag}, Local MD5: {local_md5}")
                return False # Or implement more complex verification if needed
            
            if etag == local_md5:
                logger.info(f"Integrity verified for {s3_object_key}. ETag matches local MD5.")
                return True
            else:
                logger.warning(f"Integrity mismatch for {s3_object_key}. S3 ETag: {etag}, Local MD5: {local_md5}")
                return False
        except ClientError as e:
            logger.error(f"Error verifying ETag for {s3_object_key} in {bucket_name}: {e}")
            return False

    def upload_file(self, local_file_path, bucket_name, s3_object_key, verify_integrity=False):
        """Uploads a file to an S3 bucket.

        Args:
            local_file_path (str): The path to the local file to upload.
            bucket_name (str): The name of the target S3 bucket.
            s3_object_key (str): The desired key (path) for the object in S3.
            verify_integrity (bool): Whether to verify integrity after upload. Defaults to False.

        Returns:
            bool: True if upload is successful, False otherwise.
        """
        try:
            logger.info(f"Uploading {local_file_path} to s3://{bucket_name}/{s3_object_key}")
            self.s3_client.upload_file(local_file_path, bucket_name, s3_object_key)
            logger.info(f"Successfully uploaded {s3_object_key}")

            if verify_integrity:
                return self._verify_etag(local_file_path, s3_object_key, bucket_name)
            return True
        except ClientError as e:
            logger.error(f"Error uploading {local_file_path} to {bucket_name}/{s3_object_key}: {e}")
            return False

    def download_file(self, bucket_name, s3_object_key, local_file_path, verify_integrity=False):
        """Downloads a file from an S3 bucket.

        Args:
            bucket_name (str): The name of the source S3 bucket.
            s3_object_key (str): The key (path) of the object in S3.
            local_file_path (str): The path to save the downloaded file locally.
            verify_integrity (bool): Whether to verify integrity after download. Defaults to False.

        Returns:
            bool: True if download is successful, False otherwise.
        """
        try:
            logger.info(f"Downloading s3://{bucket_name}/{s3_object_key} to {local_file_path}")
            # Ensure the local directory exists
            os.makedirs(os.path.dirname(local_file_path), exist_ok=True)
            self.s3_client.download_file(bucket_name, s3_object_key, local_file_path)
            logger.info(f"Successfully downloaded {s3_object_key}")

            if verify_integrity:
                return self._verify_etag(local_file_path, s3_object_key, bucket_name)
            return True
        except ClientError as e:
            logger.error(f"Error downloading {s3_object_key} from {bucket_name}: {e}")
            return False

    def list_objects(self, bucket_name, prefix=''):
        """Lists objects in an S3 bucket with a given prefix.

        Args:
            bucket_name (str): The name of the S3 bucket.
            prefix (str, optional): The prefix to filter objects. Defaults to ''.

        Returns:
            list: A list of object keys.
        """
        objects = []
        try:
            paginator = self.s3_client.get_paginator('list_objects_v2')
            pages = paginator.paginate(Bucket=bucket_name, Prefix=prefix)
            for page in pages:
                if 'Contents' in page:
                    for obj in page['Contents']:
                        objects.append(obj['Key'])
            logger.info(f"Listed {len(objects)} objects in s3://{bucket_name}/{prefix}")
        except ClientError as e:
            logger.error(f"Error listing objects in {bucket_name}/{prefix}: {e}")
        return objects

    def sync_bucket_to_bucket(self, source_bucket, destination_bucket, source_prefix='', dest_prefix='', 
                              delete_missing=False, verify_integrity=False):
        """Synchronizes objects from a source S3 bucket to a destination S3 bucket.

        Args:
            source_bucket (str): The name of the source S3 bucket.
            destination_bucket (str): The name of the destination S3 bucket.
            source_prefix (str, optional): Prefix to filter objects in the source bucket. Defaults to ''.
            dest_prefix (str, optional): Prefix to apply to objects in the destination bucket. Defaults to ''.
            delete_missing (bool): If True, objects in the destination not present in the source will be deleted.
                                   Defaults to False.
            verify_integrity (bool): Whether to verify integrity after copying. Defaults to False.

        Returns:
            bool: True if synchronization is successful, False otherwise.
        """
        logger.info(f"Starting sync from s3://{source_bucket}/{source_prefix} to s3://{destination_bucket}/{dest_prefix}")
        success = True
        source_objects = self.list_objects(source_bucket, source_prefix)
        destination_objects = self.list_objects(destination_bucket, dest_prefix)

        # Map destination objects to their source equivalent keys for comparison
        dest_obj_map = {}
        for obj_key in destination_objects:
            if obj_key.startswith(dest_prefix):
                # Calculate the equivalent source key
                relative_key = obj_key[len(dest_prefix):]
                source_equivalent_key = source_prefix + relative_key
                dest_obj_map[source_equivalent_key] = obj_key

        # Upload/Update objects
        for s_obj_key in source_objects:
            dest_obj_key = dest_prefix + s_obj_key[len(source_prefix):] if s_obj_key.startswith(source_prefix) else dest_prefix + s_obj_key
            try:
                source_head = self.s3_client.head_object(Bucket=source_bucket, Key=s_obj_key)
                source_etag = source_head['ETag'].strip('"')
                source_last_modified = source_head['LastModified']

                needs_copy = True
                if dest_obj_key in destination_objects:
                    dest_head = self.s3_client.head_object(Bucket=destination_bucket, Key=dest_obj_key)
                    dest_etag = dest_head['ETag'].strip('"')
                    dest_last_modified = dest_head['LastModified']

                    if source_etag == dest_etag and source_last_modified <= dest_last_modified:
                        logger.info(f"Object {s_obj_key} already exists and is up-to-date in destination. Skipping.")
                        needs_copy = False

                if needs_copy:
                    logger.info(f"Copying {s_obj_key} from {source_bucket} to {destination_bucket}/{dest_obj_key}")
                    self.s3_client.copy_object(
                        CopySource={'Bucket': source_bucket, 'Key': s_obj_key},
                        Bucket=destination_bucket,
                        Key=dest_obj_key
                    )
                    logger.info(f"Successfully copied {s_obj_key}")
                    if verify_integrity:
                        # For S3 to S3 copy, ETag comparison is more reliable if not multi-part
                        # For multi-part, S3 handles integrity internally during copy.
                        copied_head = self.s3_client.head_object(Bucket=destination_bucket, Key=dest_obj_key)
                        copied_etag = copied_head['ETag'].strip('"')
                        if copied_etag != source_etag:
                            logger.warning(f"Integrity mismatch after copy for {s_obj_key}. Source ETag: {source_etag}, Dest ETag: {copied_etag}")
                            success = False

            except ClientError as e:
                logger.error(f"Error processing {s_obj_key}: {e}")
                success = False

        # Delete missing objects in destination if delete_missing is True
        if delete_missing:
            for d_obj_key in destination_objects:
                # Calculate the equivalent source key
                relative_key = d_obj_key[len(dest_prefix):]
                source_equivalent_key = source_prefix + relative_key

                if source_equivalent_key not in source_objects:
                    try:
                        logger.info(f"Deleting missing object {d_obj_key} from {destination_bucket}")
                        self.s3_client.delete_object(Bucket=destination_bucket, Key=d_obj_key)
                        logger.info(f"Successfully deleted {d_obj_key}")
                    except ClientError as e:
                        logger.error(f"Error deleting {d_obj_key} from {destination_bucket}: {e}")
                        success = False
        
        logger.info(f"Sync from {source_bucket} to {destination_bucket} completed.")
        return success

    def enable_bucket_versioning(self, bucket_name):
        """Enables versioning for an S3 bucket.

        Args:
            bucket_name (str): The name of the S3 bucket.

        Returns:
            bool: True if versioning is enabled successfully, False otherwise.
        """
        try:
            self.s3_client.put_bucket_versioning(
                Bucket=bucket_name,
                VersioningConfiguration={'Status': 'Enabled'}
            )
            logger.info(f"Versioning enabled for bucket: {bucket_name}")
            return True
        except ClientError as e:
            logger.error(f"Error enabling versioning for bucket {bucket_name}: {e}")
            return False

    def set_bucket_lifecycle_policy(self, bucket_name, policy_config):
        """Sets a lifecycle policy for an S3 bucket.

        Args:
            bucket_name (str): The name of the S3 bucket.
            policy_config (dict): A dictionary representing the lifecycle configuration.
                                  See AWS S3 documentation for format.

        Returns:
            bool: True if policy is set successfully, False otherwise.
        """
        try:
            self.s3_client.put_bucket_lifecycle_configuration(
                Bucket=bucket_name,
                LifecycleConfiguration=policy_config
            )
            logger.info(f"Lifecycle policy set for bucket: {bucket_name}")
            return True
        except ClientError as e:
            logger.error(f"Error setting lifecycle policy for bucket {bucket_name}: {e}")
            return False

    def get_bucket_lifecycle_policy(self, bucket_name):
        """Gets the lifecycle policy for an S3 bucket.

        Args:
            bucket_name (str): The name of the S3 bucket.

        Returns:
            dict or None: The lifecycle policy configuration if found, None otherwise.
        """
        try:
            response = self.s3_client.get_bucket_lifecycle_configuration(Bucket=bucket_name)
            logger.info(f"Retrieved lifecycle policy for bucket: {bucket_name}")
            return response['LifecycleConfiguration']
        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchLifecycleConfiguration':
                logger.info(f"No lifecycle policy found for bucket: {bucket_name}")
            else:
                logger.error(f"Error getting lifecycle policy for bucket {bucket_name}: {e}")
            return None

def main():
    parser = argparse.ArgumentParser(
        description="S3Syncer: Automated S3 bucket backup and cross-region replication tool."
    )

    parser.add_argument('--region', type=str, help='AWS region to operate in (e.g., us-east-1).')

    subparsers = parser.add_subparsers(dest='command', required=True, help='Available commands')

    # Subparser for 'sync' command
    sync_parser = subparsers.add_parser('sync', help='Synchronize objects between two S3 buckets.')
    sync_parser.add_argument('--source-bucket', required=True, help='Source S3 bucket name.')
    sync_parser.add_argument('--destination-bucket', required=True, help='Destination S3 bucket name.')
    sync_parser.add_argument('--source-prefix', default='', help='Prefix for source objects to sync.')
    sync_parser.add_argument('--dest-prefix', default='', help='Prefix for destination objects.')
    sync_parser.add_argument('--delete-missing', action='store_true', 
                             help='Delete objects in destination not present in source.')
    sync_parser.add_argument('--verify-integrity', action='store_true', 
                             help='Verify object integrity after copy (ETag comparison).')

    # Subparser for 'enable-versioning' command
    versioning_parser = subparsers.add_parser('enable-versioning', help='Enable versioning for an S3 bucket.')
    versioning_parser.add_argument('--bucket', required=True, help='S3 bucket name to enable versioning on.')

    # Subparser for 'set-lifecycle' command
    set_lifecycle_parser = subparsers.add_parser('set-lifecycle', help='Set a lifecycle policy for an S3 bucket.')
    set_lifecycle_parser.add_argument('--bucket', required=True, help='S3 bucket name to apply policy to.')
    set_lifecycle_parser.add_argument('--rule-id', required=True, help='ID for the lifecycle rule.')
    set_lifecycle_parser.add_argument('--prefix', default='', help='Prefix for objects to apply rule to.')
    set_lifecycle_parser.add_argument('--days-to-ia', type=int, 
                                      help='Number of days after creation to transition to Standard-IA.')
    set_lifecycle_parser.add_argument('--days-to-glacier', type=int, 
                                       help='Number of days after creation to transition to Glacier.')
    set_lifecycle_parser.add_argument('--days-to-expire', type=int, 
                                      help='Number of days after creation to expire objects.')
    set_lifecycle_parser.add_argument('--days-to-expire-noncurrent', type=int, 
                                      help='Number of days after objects become noncurrent to expire them.')

    # Subparser for 'get-lifecycle' command
    get_lifecycle_parser = subparsers.add_parser('get-lifecycle', help='Get the lifecycle policy for an S3 bucket.')
    get_lifecycle_parser.add_argument('--bucket', required=True, help='S3 bucket name to get policy from.')

    args = parser.parse_args()

    syncer = S3Syncer(region_name=args.region)

    if args.command == 'sync':
        syncer.sync_bucket_to_bucket(
            source_bucket=args.source_bucket,
            destination_bucket=args.destination_bucket,
            source_prefix=args.source_prefix,
            dest_prefix=args.dest_prefix,
            delete_missing=args.delete_missing,
            verify_integrity=args.verify_integrity
        )
    elif args.command == 'enable-versioning':
        syncer.enable_bucket_versioning(args.bucket)
    elif args.command == 'set-lifecycle':
        rules = []
        rule = {
            'ID': args.rule_id,
            'Status': 'Enabled',
            'Filter': {'Prefix': args.prefix}
        }
        transitions = []
        if args.days_to_ia:
            transitions.append({'Days': args.days_to_ia, 'StorageClass': 'STANDARD_IA'})
        if args.days_to_glacier:
            transitions.append({'Days': args.days_to_glacier, 'StorageClass': 'GLACIER'})
        if transitions:
            rule['Transitions'] = transitions
        
        expirations = {}
        if args.days_to_expire:
            expirations['Days'] = args.days_to_expire
        if args.days_to_expire_noncurrent:
            rule['NoncurrentVersionExpiration'] = {'NoncurrentDays': args.days_to_expire_noncurrent}
        if expirations:
            rule['Expiration'] = expirations

        if not transitions and not expirations and not args.days_to_expire_noncurrent:
            logger.error("At least one lifecycle action (transition or expiration) must be specified.")
            parser.print_help(sys.stderr)
            exit(1)

        rules.append(rule)
        policy_config = {'Rules': rules}
        syncer.set_bucket_lifecycle_policy(args.bucket, policy_config)
    elif args.command == 'get-lifecycle':
        policy = syncer.get_bucket_lifecycle_policy(args.bucket)
        if policy:
            import json
            logger.info(f"Lifecycle policy for {args.bucket}:\n{json.dumps(policy, indent=2)}")

if __name__ == '__main__':
    import sys
    try:
        main()
    except Exception as e:
        logger.critical(f"An unhandled error occurred: {e}")
        sys.exit(1)

