# VPCGuardian

![Python Version](https://img.shields.io/badge/python-3.7%2B-blue.svg)
![AWS SDK](https://img.shields.io/badge/boto3-1.26%2B-orange.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

## Overview

**VPCGuardian** is a powerful and production-ready AWS automation tool designed for real-time monitoring and security of your Virtual Private Clouds (VPCs). It proactively detects common security vulnerabilities such as overly permissive security groups, misconfigured network ACLs, and other network-related risks. With its automated remediation capabilities, VPCGuardian helps you maintain a secure and compliant AWS environment with minimal manual intervention.

This tool is essential for DevOps engineers, security professionals, and cloud administrators who need to enforce security best practices and respond to potential threats in their AWS infrastructure swiftly.

## Key Features

- **Security Group Scanning:** Identifies security groups with inbound or outbound rules that are open to the world (`0.0.0.0/0` or `::/0`), which can expose your instances to unnecessary risks.
- **Network ACL Analysis:** Scans Network Access Control Lists (NACLs) for overly permissive rules that could allow unrestricted traffic into or out of your subnets.
- **VPC Flow Logs Monitoring:** Checks whether VPC Flow Logs are enabled for your VPCs, which is crucial for traffic monitoring and security forensics.
- **Public IP Identification:** Discovers all public IP addresses (including Elastic IPs) within your VPCs, helping you track your network's exposure to the internet.
- **Automated Remediation:** Provides an option to automatically revoke dangerous security group rules, with a `dry-run` mode to review changes before they are applied.
- **Command-Line Interface:** Offers a user-friendly CLI built with `argparse` for easy integration into your scripts and CI/CD pipelines.
- **Region-Specific Scans:** Allows you to target specific AWS regions for your security assessments.
- **Detailed Reporting:** Generates clear and concise reports directly in your terminal, making it easy to understand the security posture of your VPCs.

## Installation

To use VPCGuardian, you need to have Python 3.7+ and `boto3` installed. You also need to have your AWS credentials configured in your environment.

1.  **Clone the repository (or download the script):**

    ```bash
    git clone https://github.com/your-username/vpcguardian.git
    cd vpcguardian
    ```

2.  **Install the required Python packages:**

    ```bash
    pip install -r requirements.txt
    ```

    *(Note: A `requirements.txt` file would typically contain `boto3`. For this example, you can just run `pip install boto3`)*

3.  **Configure your AWS Credentials:**

    Ensure your AWS credentials are set up correctly. You can do this by:
    -   Using the AWS CLI: `aws configure`
    -   Setting environment variables (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`)
    -   Using an IAM role attached to your EC2 instance or ECS task.

## Usage Examples

Here are some examples of how to use VPCGuardian from the command line.

### 1. Perform a Full Scan of a Region

This command will scan for all supported vulnerability types (security groups, network ACLs, flow logs, and public IPs) in the `us-east-1` region.

```bash
python vpcguardian.py --region us-east-1 scan --type all
```

### 2. Scan for Misconfigured Security Groups in a Specific VPC

This command narrows the scan to only look for vulnerable security groups within the specified VPC.

```bash
python vpcguardian.py --region us-west-2 scan --type sgs --vpc-id vpc-12345678
```

### 3. Check the Status of VPC Flow Logs

This command will check if VPC Flow Logs are enabled for all VPCs in the default region.

```bash
python vpcguardian.py scan --type flowlogs
```

### 4. Remediate Insecure Security Groups (Dry Run)

This command will identify and report on overly permissive security group rules that it *would* revoke, without actually making any changes. This is highly recommended before running a live remediation.

```bash
python vpcguardian.py --region ap-southeast-2 remediate --dry-run
```

### 5. Apply Remediation to Insecure Security Groups

After reviewing the dry run, you can run the remediation command without the `--dry-run` flag to have VPCGuardian automatically revoke the insecure rules.

**Warning:** This will modify your AWS infrastructure. Use with caution.

```bash
python vpcguardian.py --region ap-southeast-2 remediate
```

## Command-Line Options

The following table details the command-line options available in VPCGuardian.

| Option          | Argument        | Description                                                                                             | Required |
| --------------- | --------------- | ------------------------------------------------------------------------------------------------------- | -------- |
| `--region`      | `aws-region`    | Specifies the AWS region to operate in (e.g., `us-east-1`).                                             | No       |
| `command`       | `scan` or `remediate` | The main command to execute.                                                                            | Yes      |
| `--type`        | `scan-type`     | For the `scan` command. Specifies the type of scan: `all`, `sgs`, `acls`, `flowlogs`, or `publicips`. | No       |
| `--vpc-id`      | `vpc-id`        | Optional VPC ID to narrow down the scope of a scan.                                                     | No       |
| `--dry-run`     | (None)          | For the `remediate` command. If present, it reports actions without making changes.                     | No       |

## Example Output

Here is a sample of what the output looks like when running a full scan.

```
$ python vpcguardian.py --region us-east-1 scan --type all

--- Vulnerable Security Groups ---
  Ingress All Ports Open:
    SG ID: sg-0123456789abcdef, Name: launch-wizard-1, VPC: vpc-abcdef12, Permissions: {...}
  Ingress Specific Ports Open:
    SG ID: sg-fedcba9876543210, Name: web-server-sg, VPC: vpc-abcdef12, Permissions: {...}
  No Egress All Ports Open found.
  No Egress Specific Ports Open found.

--- Vulnerable Network ACLs ---
  NACL ID: acl-1122334455667788, VPC: vpc-abcdef12, Rule: 100, Direction: ingress, Description: Allows all traffic from/to 0.0.0.0/0 on all ports

--- VPC Flow Logs Status ---
  VPC ID: vpc-abcdef12, Status: ACTIVE, Destination Type: cloud-watch-logs
  VPC ID: vpc-87654321, Status: NOT_CONFIGURED, Destination Type: N/A

--- Public IP Addresses ---
  Type: Elastic IP, IP: 54.12.34.56, VPC: vpc-abcdef12, Instance/NI: i-0a1b2c3d4e5f6g7h8
  Type: Instance Public IP, IP: 34.98.76.54, VPC: vpc-87654321, Instance/NI: i-8h7g6f5e4d3c2b1a0
```

## Best Practices

- **Run Regularly:** Schedule VPCGuardian to run at regular intervals (e.g., daily) using a cron job or a CI/CD pipeline to continuously monitor your environment.
- **Use Dry Runs:** Always perform a `--dry-run` before applying any remediation to understand the potential impact of the changes.
- **Principle of Least Privilege:** Ensure the IAM user or role running VPCGuardian has only the necessary permissions (`ec2:Describe*`, `ec2:RevokeSecurityGroupIngress`, `ec2:RevokeSecurityGroupEgress`).
- **Alerting:** Integrate the output of VPCGuardian with your alerting system (e.g., Slack, PagerDuty) to notify your team of any critical vulnerabilities.
- **Customize Rules:** While VPCGuardian checks for common misconfigurations, you may need to adjust your security policies based on your specific application requirements. Not all rules open to `0.0.0.0/0` are necessarily insecure (e.g., a public web server on port 443).

## Troubleshooting

- **`botocore.exceptions.NoCredentialsError: Unable to locate credentials`**

  This error means your AWS credentials are not configured correctly. Follow the steps in the **Installation** section to set them up.

- **`botocore.exceptions.ClientError: An error occurred (UnauthorizedOperation)`**

  The IAM user or role running the script does not have sufficient permissions. Ensure it has the required `ec2:*` permissions to describe and modify resources.

- **Remediation Fails**

  If a remediation action fails, it could be due to IAM permissions or dependencies (e.g., a security group rule that is part of a resource managed by another service). Check the error message in the logs for more details.

---

*This tool is provided as-is. Always test in a non-production environment before use.*
