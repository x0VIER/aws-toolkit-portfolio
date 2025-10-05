
import boto3
import argparse
import logging
from datetime import datetime, timedelta
import sys
import json

# Configure logging
def configure_logging():
    logging.basicConfig(
        level=logging.INFO,
        format=\'%(asctime)s - %(levelname)s - %(message)s\',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )
    return logging.getLogger(__name__)

logger = configure_logging()

def get_aws_client(service_name, region):
    """
    Helper function to get a Boto3 client for a given service and region.
    """
    try:
        client = boto3.client(service_name, region_name=region)
        logger.debug(f"Successfully created {service_name} client for region {region}")
        return client
    except Exception as e:
        logger.error(f"Error creating AWS client for {service_name} in {region}: {e}")
        raise




# EBS Snapshot Management

def create_ebs_snapshot(volume_id, description, tags, region):
    """
    Creates a snapshot of an EBS volume.

    Args:
        volume_id (str): The ID of the EBS volume to snapshot.
        description (str): A description for the snapshot.
        tags (list): A list of dictionaries for tags, e.g., [{'Key': 'Name', 'Value': 'MySnapshot'}].
        region (str): The AWS region of the EBS volume.

    Returns:
        dict: The created snapshot's details.
    """
    ec2_client = get_aws_client('ec2', region)
    try:
        response = ec2_client.create_snapshot(
            VolumeId=volume_id,
            Description=description,
            TagSpecifications=[
                {
                    'ResourceType': 'snapshot',
                    'Tags': tags
                },
            ]
        )
        logger.info(f"Successfully initiated snapshot creation for volume {volume_id}: {response['SnapshotId']}")
        return response
    except Exception as e:
        logger.error(f"Error creating EBS snapshot for volume {volume_id}: {e}")
        raise

def apply_ebs_retention_policy(region, retention_days, retention_count, tags):
    """
    Deletes old EBS snapshots based on retention policies (days and count).

    Args:
        region (str): The AWS region to operate in.
        retention_days (int): Snapshots older than this many days will be considered for deletion.
        retention_count (int): Retain at least this many recent snapshots.
        tags (list): A list of dictionaries for tags to filter snapshots, e.g., [{'Key': 'AutoSnapshot', 'Value': 'True'}].
    """
    ec2_client = get_aws_client('ec2', region)
    try:
        filters = [{'Name': f'tag:{tag["Key"]}', 'Values': [tag['Value']]} for tag in tags]
        response = ec2_client.describe_snapshots(OwnerIds=['self'], Filters=filters)
        snapshots = sorted(response['Snapshots'], key=lambda x: x['StartTime'], reverse=True)

        snapshots_to_delete = []
        if retention_days:
            cutoff_date = datetime.now(snapshots[0]['StartTime'].tzinfo) - timedelta(days=retention_days)
            for snapshot in snapshots:
                if snapshot['StartTime'] < cutoff_date:
                    snapshots_to_delete.append(snapshot)
        
        # Ensure at least retention_count snapshots are kept, if specified
        if retention_count is not None and len(snapshots) - len(snapshots_to_delete) < retention_count:
            # Adjust snapshots_to_delete to keep more recent ones if needed
            snapshots_to_delete = [s for s in snapshots_to_delete if s not in snapshots[:retention_count]]

        for snapshot in snapshots_to_delete:
            try:
                ec2_client.delete_snapshot(SnapshotId=snapshot['SnapshotId'])
                logger.info(f"Deleted EBS snapshot {snapshot['SnapshotId']} (older than {retention_days} days or exceeding retention count).")
            except Exception as e:
                logger.error(f"Error deleting EBS snapshot {snapshot['SnapshotId']}: {e}")
        logger.info(f"EBS retention policy applied in {region}. {len(snapshots_to_delete)} snapshots deleted.")
    except Exception as e:
        logger.error(f"Error applying EBS retention policy in {region}: {e}")
        raise

def copy_ebs_snapshot_cross_region(snapshot_id, source_region, destination_region, description, tags):
    """
    Copies an EBS snapshot to another AWS region.

    Args:
        snapshot_id (str): The ID of the snapshot to copy.
        source_region (str): The source AWS region of the snapshot.
        destination_region (str): The destination AWS region for the copy.
        description (str): A description for the copied snapshot.
        tags (list): A list of dictionaries for tags.

    Returns:
        dict: The copied snapshot's details.
    """
    source_ec2_client = get_aws_client('ec2', source_region)
    destination_ec2_client = get_aws_client('ec2', destination_region)
    try:
        response = destination_ec2_client.copy_snapshot(
            SourceSnapshotId=snapshot_id,
            SourceRegion=source_region,
            Description=description,
            TagSpecifications=[
                {
                    'ResourceType': 'snapshot',
                    'Tags': tags
                },
            ]
        )
        logger.info(f"Successfully initiated cross-region copy of EBS snapshot {snapshot_id} to {destination_region}: {response['SnapshotId']}")
        return response
    except Exception as e:
        logger.error(f"Error copying EBS snapshot {snapshot_id} from {source_region} to {destination_region}: {e}")
        raise

def test_ebs_snapshot_restoration(snapshot_id, region, instance_type, key_name, security_group_ids, subnet_id):
    """
    Tests restoration of an EBS snapshot by creating a volume and attaching it to a temporary EC2 instance.
    The created resources are tagged for easy cleanup.

    Args:
        snapshot_id (str): The ID of the EBS snapshot to test.
        region (str): The AWS region to perform the test in.
        instance_type (str): The EC2 instance type for the temporary instance (e.g., 't2.micro').
        key_name (str): The EC2 key pair name for the temporary instance.
        security_group_ids (list): List of security group IDs for the temporary instance.
        subnet_id (str): The subnet ID for the temporary instance.

    Returns:
        bool: True if restoration test was successful, False otherwise.
    """
    ec2_client = get_aws_client('ec2', region)
    test_tags = [{'Key': 'SnapshotHeroTest', 'Value': 'True'}]
    temp_volume_id = None
    temp_instance_id = None

    try:
        # 1. Create a volume from the snapshot
        snapshot_info = ec2_client.describe_snapshots(SnapshotIds=[snapshot_id])['Snapshots'][0]
        volume_size = snapshot_info['VolumeSize']
        volume_type = snapshot_info.get('VolumeType', 'gp2') # Default to gp2 if not specified

        logger.info(f"Creating volume from snapshot {snapshot_id}...")
        volume_response = ec2_client.create_volume(
            SnapshotId=snapshot_id,
            AvailabilityZone=f'{region}a', # Assuming 'a' zone for simplicity, could be made dynamic
            Size=volume_size,
            VolumeType=volume_type,
            TagSpecifications=[
                {
                    'ResourceType': 'volume',
                    'Tags': test_tags
                },
            ]
        )
        temp_volume_id = volume_response['VolumeId']
        logger.info(f"Created temporary volume {temp_volume_id} from snapshot {snapshot_id}.")

        # Wait for volume to be available
        waiter = ec2_client.get_waiter('volume_available')
        waiter.wait(VolumeIds=[temp_volume_id])
        logger.info(f"Temporary volume {temp_volume_id} is available.")

        # 2. Launch a temporary EC2 instance
        # Find a suitable AMI (e.g., latest Amazon Linux 2)
        ami_response = ec2_client.describe_images(
            Owners=['amazon'],
            Filters=[
                {'Name': 'name', 'Values': ['amzn2-ami-hvm-*-x86_64-gp2']},
                {'Name': 'state', 'Values': ['available']},
            ],
            MaxResults=1
        )
        ami_id = ami_response['Images'][0]['ImageId']
        logger.info(f"Using AMI {ami_id} for temporary instance.")

        logger.info(f"Launching temporary EC2 instance...")
        instance_response = ec2_client.run_instances(
            ImageId=ami_id,
            MinCount=1,
            MaxCount=1,
            InstanceType=instance_type,
            KeyName=key_name,
            SecurityGroupIds=security_group_ids,
            SubnetId=subnet_id,
            TagSpecifications=[
                {
                    'ResourceType': 'instance',
                    'Tags': test_tags
                },
            ]
        )
        temp_instance_id = instance_response['Instances'][0]['InstanceId']
        logger.info(f"Launched temporary EC2 instance {temp_instance_id}.")

        # Wait for instance to be running
        waiter = ec2_client.get_waiter('instance_running')
        waiter.wait(InstanceIds=[temp_instance_id])
        logger.info(f"Temporary EC2 instance {temp_instance_id} is running.")

        # 3. Attach the volume to the instance
        logger.info(f"Attaching volume {temp_volume_id} to instance {temp_instance_id}...")
        ec2_client.attach_volume(
            VolumeId=temp_volume_id,
            InstanceId=temp_instance_id,
            Device='/dev/sdf' # Standard device name for secondary volumes
        )
        waiter = ec2_client.get_waiter('volume_in_use')
        waiter.wait(VolumeIds=[temp_volume_id])
        logger.info(f"Volume {temp_volume_id} attached to instance {temp_instance_id}.")

        logger.info(f"EBS snapshot restoration test for {snapshot_id} completed successfully. Resources created: Volume {temp_volume_id}, Instance {temp_instance_id}.")
        return True

    except Exception as e:
        logger.error(f"EBS snapshot restoration test for {snapshot_id} failed: {e}")
        return False

    finally:
        # Cleanup: Detach volume, terminate instance, delete volume
        logger.info("Initiating cleanup of temporary resources...")
        if temp_volume_id and temp_instance_id:
            try:
                logger.info(f"Detaching volume {temp_volume_id} from instance {temp_instance_id}...")
                ec2_client.detach_volume(
                    VolumeId=temp_volume_id,
                    InstanceId=temp_instance_id,
                    Device='/dev/sdf'
                )
                waiter = ec2_client.get_waiter('volume_available')
                waiter.wait(VolumeIds=[temp_volume_id])
                logger.info(f"Volume {temp_volume_id} detached.")
            except Exception as e:
                logger.warning(f"Error detaching volume {temp_volume_id}: {e}")

        if temp_instance_id:
            try:
                logger.info(f"Terminating instance {temp_instance_id}...")
                ec2_client.terminate_instances(InstanceIds=[temp_instance_id])
                waiter = ec2_client.get_waiter('instance_terminated')
                waiter.wait(InstanceIds=[temp_instance_id])
                logger.info(f"Instance {temp_instance_id} terminated.")
            except Exception as e:
                logger.warning(f"Error terminating instance {temp_instance_id}: {e}")

        if temp_volume_id:
            try:
                logger.info(f"Deleting volume {temp_volume_id}...")
                ec2_client.delete_volume(VolumeId=temp_volume_id)
                logger.info(f"Volume {temp_volume_id} deleted.")
            except Exception as e:
                logger.warning(f"Error deleting volume {temp_volume_id}: {e}")
        logger.info("Cleanup of temporary resources completed.")



# RDS Snapshot Management

def create_rds_snapshot(db_instance_identifier, tags, region):
    """
    Creates a snapshot of an RDS instance.

    Args:
        db_instance_identifier (str): The DB instance identifier.
        tags (list): A list of dictionaries for tags, e.g., [{'Key': 'Name', 'Value': 'MyRDSSnapshot'}].
        region (str): The AWS region of the RDS instance.

    Returns:
        dict: The created snapshot's details.
    """
    rds_client = get_aws_client('rds', region)
    snapshot_identifier = f"{db_instance_identifier}-snapshot-{datetime.now().strftime('%Y%m%d%H%M%S')}"
    try:
        response = rds_client.create_db_snapshot(
            DBInstanceIdentifier=db_instance_identifier,
            DBSnapshotIdentifier=snapshot_identifier,
            Tags=tags
        )
        logger.info(f"Successfully initiated snapshot creation for RDS instance {db_instance_identifier}: {response['DBSnapshot']['DBSnapshotIdentifier']}")
        return response
    except Exception as e:
        logger.error(f"Error creating RDS snapshot for instance {db_instance_identifier}: {e}")
        raise

def apply_rds_retention_policy(region, retention_days, retention_count, tags):
    """
    Deletes old RDS snapshots based on retention policies (days and count).

    Args:
        region (str): The AWS region to operate in.
        retention_days (int): Snapshots older than this many days will be considered for deletion.
        retention_count (int): Retain at least this many recent snapshots.
        tags (list): A list of dictionaries for tags to filter snapshots.
    """
    rds_client = get_aws_client('rds', region)
    try:
        # Convert tags list to a dictionary for easier lookup
        tag_dict = {tag["Key"]: tag["Value"] for tag in tags}

        response = rds_client.describe_db_snapshots(SnapshotType='manual') # Only consider manual snapshots for retention
        snapshots = []
        for snapshot in response['DBSnapshots']:
            # Filter by tags if provided
            if tags:
                snapshot_tags = rds_client.list_tags_for_resource(ResourceName=snapshot['DBSnapshotArn'])[
                    'TagList']
                snapshot_tag_dict = {t["Key"]: t["Value"] for t in snapshot_tags}
                if all(item in snapshot_tag_dict.items() for item in tag_dict.items()):
                    snapshots.append(snapshot)
            else:
                snapshots.append(snapshot)

        snapshots = sorted(snapshots, key=lambda x: x['SnapshotCreateTime'], reverse=True)

        snapshots_to_delete = []
        if retention_days:
            cutoff_time = datetime.now(snapshots[0]['SnapshotCreateTime'].tzinfo) - timedelta(days=retention_days)
            for snapshot in snapshots:
                if snapshot['SnapshotCreateTime'] < cutoff_time:
                    snapshots_to_delete.append(snapshot)
        
        # Ensure at least retention_count snapshots are kept, if specified
        if retention_count is not None and len(snapshots) - len(snapshots_to_delete) < retention_count:
            # Adjust snapshots_to_delete to keep more recent ones if needed
            snapshots_to_delete = [s for s in snapshots_to_delete if s not in snapshots[:retention_count]]

        for snapshot in snapshots_to_delete:
            try:
                rds_client.delete_db_snapshot(DBSnapshotIdentifier=snapshot['DBSnapshotIdentifier'])
                logger.info(f"Deleted RDS snapshot {snapshot['DBSnapshotIdentifier']} (older than {retention_days} days or exceeding retention count).")
            except Exception as e:
                logger.error(f"Error deleting RDS snapshot {snapshot['DBSnapshotIdentifier']}: {e}")
        logger.info(f"RDS retention policy applied in {region}. {len(snapshots_to_delete)} snapshots deleted.")
    except Exception as e:
        logger.error(f"Error applying RDS retention policy in {region}: {e}")
        raise

def copy_rds_snapshot_cross_region(snapshot_id, source_region, destination_region, tags):
    """
    Copies an RDS snapshot to another AWS region.

    Args:
        snapshot_id (str): The ID of the snapshot to copy.
        source_region (str): The source AWS region of the snapshot.
        destination_region (str): The destination AWS region for the copy.
        tags (list): A list of dictionaries for tags.

    Returns:
        dict: The copied snapshot's details.
    """
    source_rds_client = get_aws_client('rds', source_region)
    destination_rds_client = get_aws_client('rds', destination_region)
    try:
        # Get snapshot ARN from snapshot ID
        source_snapshot = source_rds_client.describe_db_snapshots(DBSnapshotIdentifier=snapshot_id)['DBSnapshots'][0]
        source_snapshot_arn = source_snapshot['DBSnapshotArn']

        target_snapshot_id = f"{snapshot_id}-copy-{datetime.now().strftime('%Y%m%d%H%M%S')}"

        response = destination_rds_client.copy_db_snapshot(
            SourceDBSnapshotIdentifier=source_snapshot_arn,
            TargetDBSnapshotIdentifier=target_snapshot_id,
            SourceRegion=source_region,
            Tags=tags
        )
        logger.info(f"Successfully initiated cross-region copy of RDS snapshot {snapshot_id} to {destination_region}: {response['DBSnapshot']['DBSnapshotIdentifier']}")
        return response
    except Exception as e:
        logger.error(f"Error copying RDS snapshot {snapshot_id} from {source_region} to {destination_region}: {e}")
        raise

def test_rds_snapshot_restoration(snapshot_id, region, db_instance_class, db_subnet_group_name, vpc_security_group_ids):
    """
    Tests restoration of an RDS snapshot by creating a new RDS instance from it.
    The created instance is tagged for easy cleanup.

    Args:
        snapshot_id (str): The ID of the RDS snapshot to test.
        region (str): The AWS region to perform the test in.
        db_instance_class (str): The DB instance class for the temporary instance (e.g., 'db.t2.micro').
        db_subnet_group_name (str): The DB subnet group name for the temporary instance.
        vpc_security_group_ids (list): List of VPC security group IDs for the temporary instance.

    Returns:
        bool: True if restoration test was successful, False otherwise.
    """
    rds_client = get_aws_client('rds', region)
    test_tags = [{'Key': 'SnapshotHeroTest', 'Value': 'True'}]
    temp_db_instance_identifier = f"snapshothero-test-{datetime.now().strftime('%Y%m%d%H%M%S')}"

    try:
        logger.info(f"Restoring RDS snapshot {snapshot_id} to new instance {temp_db_instance_identifier}...")
        rds_client.restore_db_instance_from_db_snapshot(
            DBInstanceIdentifier=temp_db_instance_identifier,
            DBSnapshotIdentifier=snapshot_id,
            DBInstanceClass=db_instance_class,
            DBSubnetGroupName=db_subnet_group_name,
            VpcSecurityGroupIds=vpc_security_group_ids,
            Tags=test_tags,
            MultiAZ=False,
            PubliclyAccessible=False
        )

        # Wait for the instance to become available
        waiter = rds_client.get_waiter('db_instance_available')
        waiter.wait(DBInstanceIdentifier=temp_db_instance_identifier)
        logger.info(f"Temporary RDS instance {temp_db_instance_identifier} is available.")

        logger.info(f"RDS snapshot restoration test for {snapshot_id} completed successfully. Instance {temp_db_instance_identifier} created.")
        return True

    except Exception as e:
        logger.error(f"RDS snapshot restoration test for {snapshot_id} failed: {e}")
        return False

    finally:
        # Cleanup: Delete the temporary RDS instance
        logger.info(f"Initiating cleanup of temporary RDS instance {temp_db_instance_identifier}...")
        try:
            # To delete, we must first disable deletion protection if it's enabled
            instance_details = rds_client.describe_db_instances(DBInstanceIdentifier=temp_db_instance_identifier)['DBInstances'][0]
            if instance_details.get('DeletionProtection', False):
                rds_client.modify_db_instance(
                    DBInstanceIdentifier=temp_db_instance_identifier,
                    DeletionProtection=False
                )
                logger.info(f"Disabled deletion protection for {temp_db_instance_identifier}.")

            rds_client.delete_db_instance(
                DBInstanceIdentifier=temp_db_instance_identifier,
                SkipFinalSnapshot=True
            )
            logger.info(f"Deletion of temporary RDS instance {temp_db_instance_identifier} initiated.")
        except Exception as e:
            logger.warning(f"Error deleting temporary RDS instance {temp_db_instance_identifier}: {e}")


def main():
    parser = argparse.ArgumentParser(description="SnapshotHero: A tool for managing AWS EBS and RDS snapshots.")
    parser.add_argument("--region", type=str, default='us-east-1', help="The AWS region to operate in.")
    subparsers = parser.add_subparsers(dest="service", help="Service to manage (ebs or rds)")

    # EBS Subcommands
    ebs_parser = subparsers.add_parser("ebs", help="EBS snapshot management")
    ebs_subparsers = ebs_parser.add_subparsers(dest="command", help="EBS command")

    # EBS Create
    ebs_create_parser = ebs_subparsers.add_parser("create", help="Create an EBS snapshot")
    ebs_create_parser.add_argument(
        "--volume-id",
        type=str,
        required=True,
        help="ID of the EBS volume to snapshot"
    )
    ebs_create_parser.add_argument(
        "--description",
        type=str,
        default="SnapshotHero automated EBS snapshot",
        help="Description for the EBS snapshot"
    )
    ebs_create_parser.add_argument(
        "--tags",
        type=json.loads,
        default='[]',
        help='JSON string of tags, e.g., "[{\"Key\": \"Name\", \"Value\": \"MySnapshot\"}]"'
    )


    # EBS Retention
    ebs_retention_parser = ebs_subparsers.add_parser("retention", help="Apply EBS snapshot retention policy")
    ebs_retention_parser.add_argument(
        "--retention-days",
        type=int,
        help="Delete snapshots older than this many days"
    )
    ebs_retention_parser.add_argument(
        "--retention-count",
        type=int,
        help="Retain at least this many recent snapshots"
    )
    ebs_retention_parser.add_argument(
        "--tags",
        type=json.loads,
        default='[]',
        help='JSON string of tags to filter snapshots, e.g., "[{\"Key\": \"AutoSnapshot\", \"Value\": \"True\"}]"'
    )

    # EBS Copy
    ebs_copy_parser = ebs_subparsers.add_parser("copy", help="Copy an EBS snapshot cross-region")
    ebs_copy_parser.add_argument(
        "--snapshot-id",
        type=str,
        required=True,
        help="ID of the EBS snapshot to copy"
    )
    ebs_copy_parser.add_argument(
        "--source-region",
        type=str,
        required=True,
        help="Source AWS region of the snapshot"
    )
    ebs_copy_parser.add_argument(
        "--destination-region",
        type=str,
        required=True,
        help="Destination AWS region for the copy"
    )
    ebs_copy_parser.add_argument(
        "--description",
        type=str,
        default="SnapshotHero automated EBS snapshot copy",
        help="Description for the copied EBS snapshot"
    )
    ebs_copy_parser.add_argument(
        "--tags",
        type=json.loads,
        default='[]',
        help='JSON string of tags, e.g., "[{\"Key\": \"Name\", \"Value\": \"CopiedSnapshot\"}]"'
    )

    # EBS Test Restoration
    ebs_test_parser = ebs_subparsers.add_parser("test-restore", help="Test EBS snapshot restoration")
    ebs_test_parser.add_argument(
        "--snapshot-id",
        type=str,
        required=True,
        help="ID of the EBS snapshot to test"
    )
    ebs_test_parser.add_argument(
        "--instance-type",
        type=str,
        default='t2.micro',
        help="EC2 instance type for the temporary instance"
    )
    ebs_test_parser.add_argument(
        "--key-name",
        type=str,
        required=True,
        help="EC2 key pair name for the temporary instance"
    )
    ebs_test_parser.add_argument(
        "--security-group-ids",
        type=str,
        nargs='+',
        required=True,
        help="Security group IDs for the temporary instance"
    )
    ebs_test_parser.add_argument(
        "--subnet-id",
        type=str,
        required=True,
        help="Subnet ID for the temporary instance"
    )

    # RDS Subcommands
    rds_parser = subparsers.add_parser("rds", help="RDS snapshot management")
    rds_subparsers = rds_parser.add_subparsers(dest="command", help="RDS command")

    # RDS Create
    rds_create_parser = rds_subparsers.add_parser("create", help="Create an RDS snapshot")
    rds_create_parser.add_argument(
        "--db-instance-identifier",
        type=str,
        required=True,
        help="DB instance identifier"
    )
    rds_create_parser.add_argument(
        "--tags",
        type=json.loads,
        default='[]',
        help='JSON string of tags, e.g., "[{\"Key\": \"Name\", \"Value\": \"MyRDSSnapshot\"}]"'
    )

    # RDS Retention
    rds_retention_parser = rds_subparsers.add_parser("retention", help="Apply RDS snapshot retention policy")
    rds_retention_parser.add_argument(
        "--retention-days",
        type=int,
        help="Delete snapshots older than this many days"
    )
    rds_retention_parser.add_argument(
        "--retention-count",
        type=int,
        help="Retain at least this many recent snapshots"
    )
    rds_retention_parser.add_argument(
        "--tags",
        type=json.loads,
        default='[]',
        help='JSON string of tags to filter snapshots, e.g., "[{\"Key\": \"AutoSnapshot\", \"Value\": \"True\"}]"'
    )

    # RDS Copy
    rds_copy_parser = rds_subparsers.add_parser("copy", help="Copy an RDS snapshot cross-region")
    rds_copy_parser.add_argument(
        "--snapshot-id",
        type=str,
        required=True,
        help="ID of the RDS snapshot to copy"
    )
    rds_copy_parser.add_argument(
        "--source-region",
        type=str,
        required=True,
        help="Source AWS region of the snapshot"
    )
    rds_copy_parser.add_argument(
        "--destination-region",
        type=str,
        required=True,
        help="Destination AWS region for the copy"
    )
    rds_copy_parser.add_argument(
        "--tags",
        type=json.loads,
        default='[]',
        help='JSON string of tags, e.g., "[{\"Key\": \"Name\", \"Value\": \"CopiedRDSSnapshot\"}]"'
    )

    # RDS Test Restoration
    rds_test_parser = rds_subparsers.add_parser("test-restore", help="Test RDS snapshot restoration")
    rds_test_parser.add_argument(
        "--snapshot-id",
        type=str,
        required=True,
        help="ID of the RDS snapshot to test"
    )
    rds_test_parser.add_argument(
        "--db-instance-class",
        type=str,
        default='db.t2.micro',
        help="DB instance class for the temporary instance"
    )
    rds_test_parser.add_argument(
        "--db-subnet-group-name",
        type=str,
        required=True,
        help="DB subnet group name for the temporary instance"
    )
    rds_test_parser.add_argument(
        "--vpc-security-group-ids",
        type=str,
        nargs='+',
        required=True,
        help="VPC security group IDs for the temporary instance"
    )

    args = parser.parse_args()
    args.region = getattr(args, 'region', 'us-east-1') # Ensure region is always present

    if args.service == "ebs":
        if args.command == "create":
            create_ebs_snapshot(args.volume_id, args.description, args.tags, args.region)
        elif args.command == "retention":
            apply_ebs_retention_policy(args.region, args.retention_days, args.retention_count, args.tags)
        elif args.command == "copy":
            copy_ebs_snapshot_cross_region(args.snapshot_id, args.source_region, args.destination_region, args.description, args.tags)
        elif args.command == "test-restore":
            test_ebs_snapshot_restoration(args.snapshot_id, args.region, args.instance_type, args.key_name, args.security_group_ids, args.subnet_id)
    elif args.service == "rds":
        if args.command == "create":
            create_rds_snapshot(args.db_instance_identifier, args.tags, args.region)
        elif args.command == "retention":
            apply_rds_retention_policy(args.region, args.retention_days, args.retention_count, args.tags)
        elif args.command == "copy":
            copy_rds_snapshot_cross_region(args.snapshot_id, args.source_region, args.destination_region, args.tags)
        elif args.command == "test-restore":
            test_rds_snapshot_restoration(args.snapshot_id, args.region, args.db_instance_class, args.db_subnet_group_name, args.vpc_security_group_ids)

if __name__ == "__main__":
    main()

