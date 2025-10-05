# SnapshotHero

SnapshotHero is a command-line tool designed to simplify the management of AWS EBS (Elastic Block Store) and RDS (Relational Database Service) snapshots. It provides functionalities for creating, applying retention policies, copying snapshots across regions, and testing restoration processes.

## Features

### EBS Snapshot Management
- **Create Snapshots**: Generate snapshots of EBS volumes with custom descriptions and tags.
- **Retention Policy**: Automatically delete old EBS snapshots based on age (retention days) and count, ensuring cost optimization and compliance.
- **Cross-Region Copy**: Copy EBS snapshots to different AWS regions for disaster recovery or geographical expansion.
- **Restoration Testing**: Simulate EBS volume restoration by creating a temporary volume and attaching it to a temporary EC2 instance, then cleaning up the resources.

### RDS Snapshot Management
- **Create Snapshots**: Generate snapshots of RDS instances with custom tags.
- **Retention Policy**: Automatically delete old RDS snapshots based on age (retention days) and count.
- **Cross-Region Copy**: Copy RDS snapshots to different AWS regions.
- **Restoration Testing**: Simulate RDS instance restoration by creating a temporary RDS instance from a snapshot, then cleaning up the resources.

## Installation

1.  **Prerequisites**:
    - Python 3.6 or higher
    - AWS CLI configured with appropriate credentials and default region.
    - Boto3 library: `pip install boto3`

2.  **Clone the repository**:
    ```bash
    git clone https://github.com/your-repo/snapshothero.git
    cd snapshothero
    ```

3.  **Make the script executable**:
    ```bash
    chmod +x snapshothero.py
    ```

## Usage

SnapshotHero uses a subcommand structure. The main command is `python snapshothero.py`, followed by the service (`ebs` or `rds`) and then the specific command (e.g., `create`, `retention`, `copy`, `test-restore`).

### Global Arguments

`--region <AWS_REGION>`: Specify the AWS region to operate in (e.g., `us-east-1`). Defaults to `us-east-1`.

### EBS Commands

#### Create EBS Snapshot

```bash
python snapshothero.py ebs create \
    --volume-id <VOLUME_ID> \
    --description "My daily backup" \
    --tags '[{"Key": "Name", "Value": "MySnapshot"}, {"Key": "Environment", "Value": "Prod"}]'
```

- `--volume-id` (required): ID of the EBS volume to snapshot.
- `--description`: Description for the EBS snapshot. Defaults to "SnapshotHero automated EBS snapshot".
- `--tags`: JSON string of tags, e.g., `'[{"Key": "Name", "Value": "MySnapshot"}]'`.

#### Apply EBS Retention Policy

```bash
python snapshothero.py ebs retention \
    --retention-days 7 \
    --retention-count 5 \
    --tags '[{"Key": "AutoSnapshot", "Value": "True"}]'
```

- `--retention-days`: Delete snapshots older than this many days.
- `--retention-count`: Retain at least this many recent snapshots.
- `--tags`: JSON string of tags to filter snapshots, e.g., `'[{"Key": "AutoSnapshot", "Value": "True"}]'`.

#### Copy EBS Snapshot Cross-Region

```bash
python snapshothero.py ebs copy \
    --snapshot-id <SNAPSHOT_ID> \
    --source-region us-east-1 \
    --destination-region us-west-2 \
    --description "DR copy" \
    --tags '[{"Key": "Name", "Value": "CopiedSnapshot"}]'
```

- `--snapshot-id` (required): ID of the EBS snapshot to copy.
- `--source-region` (required): Source AWS region of the snapshot.
- `--destination-region` (required): Destination AWS region for the copy.
- `--description`: Description for the copied EBS snapshot. Defaults to "SnapshotHero automated EBS snapshot copy".
- `--tags`: JSON string of tags, e.g., `'[{"Key": "Name", "Value": "CopiedSnapshot"}]'`.

#### Test EBS Snapshot Restoration

```bash
python snapshothero.py ebs test-restore \
    --snapshot-id <SNAPSHOT_ID> \
    --instance-type t2.micro \
    --key-name <EC2_KEY_PAIR_NAME> \
    --security-group-ids sg-xxxxxxxxxxxxxxxxx \
    --subnet-id subnet-xxxxxxxxxxxxxxxxx
```

- `--snapshot-id` (required): ID of the EBS snapshot to test.
- `--instance-type`: EC2 instance type for the temporary instance. Defaults to `t2.micro`.
- `--key-name` (required): EC2 key pair name for the temporary instance.
- `--security-group-ids` (required): Space-separated list of security group IDs for the temporary instance.
- `--subnet-id` (required): Subnet ID for the temporary instance.

### RDS Commands

#### Create RDS Snapshot

```bash
python snapshothero.py rds create \
    --db-instance-identifier <DB_INSTANCE_IDENTIFIER> \
    --tags '[{"Key": "Name", "Value": "MyRDSSnapshot"}]'
```

- `--db-instance-identifier` (required): The DB instance identifier.
- `--tags`: JSON string of tags, e.g., `'[{"Key": "Name", "Value": "MyRDSSnapshot"}]'`.

#### Apply RDS Retention Policy

```bash
python snapshothero.py rds retention \
    --retention-days 7 \
    --retention-count 5 \
    --tags '[{"Key": "AutoSnapshot", "Value": "True"}]'
```

- `--retention-days`: Delete snapshots older than this many days.
- `--retention-count`: Retain at least this many recent snapshots.
- `--tags`: JSON string of tags to filter snapshots, e.g., `'[{"Key": "AutoSnapshot", "Value": "True"}]'`.

#### Copy RDS Snapshot Cross-Region

```bash
python snapshothero.py rds copy \
    --snapshot-id <SNAPSHOT_ID> \
    --source-region us-east-1 \
    --destination-region us-west-2 \
    --tags '[{"Key": "Name", "Value": "CopiedRDSSnapshot"}]'
```

- `--snapshot-id` (required): ID of the RDS snapshot to copy.
- `--source-region` (required): Source AWS region of the snapshot.
- `--destination-region` (required): Destination AWS region for the copy.
- `--tags`: JSON string of tags, e.g., `'[{"Key": "Name", "Value": "CopiedRDSSnapshot"}]'`.

#### Test RDS Snapshot Restoration

```bash
python snapshothero.py rds test-restore \
    --snapshot-id <SNAPSHOT_ID> \
    --db-instance-class db.t2.micro \
    --db-subnet-group-name <DB_SUBNET_GROUP_NAME> \
    --vpc-security-group-ids sg-xxxxxxxxxxxxxxxxx
```

- `--snapshot-id` (required): ID of the RDS snapshot to test.
- `--db-instance-class`: DB instance class for the temporary instance. Defaults to `db.t2.micro`.
- `--db-subnet-group-name` (required): DB subnet group name for the temporary instance.
- `--vpc-security-group-ids` (required): Space-separated list of VPC security group IDs for the temporary instance.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

