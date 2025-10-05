
import argparse
import boto3
import json
import sys

class InfraValidator:
    """
    InfraValidator: A pre-deployment validation tool for AWS infrastructure code.

    This tool checks for common security issues, cost implications, and compliance violations
    across various AWS services.
    """

    def __init__(self, region, profile=None):
        """
        Initializes the InfraValidator with AWS region and optional profile.

        Args:
            region (str): The AWS region to perform checks in.
            profile (str, optional): The AWS CLI profile to use. Defaults to None.
        """
        self.region = region
        self.session = self._get_aws_session(profile)
        self.findings = []

    def _get_aws_session(self, profile):
        """
        Establishes an AWS session using the specified profile or default credentials.

        Args:
            profile (str): The AWS CLI profile name.

        Returns:
            boto3.Session: An initialized boto3 session.

        Raises:
            Exception: If AWS session cannot be established.
        """
        try:
            if profile:
                return boto3.Session(profile_name=profile, region_name=self.region)
            else:
                return boto3.Session(region_name=self.region)
        except Exception as e:
            self._add_finding(
                "ERROR",
                "AWS Session",
                f"Failed to establish AWS session: {e}. Ensure credentials are configured."
            )
            sys.exit(1)

    def _add_finding(self, severity, check_name, message, resource_id="N/A", resource_type="N/A"):
        """
        Adds a finding to the list of detected issues.

        Args:
            severity (str): The severity of the finding (e.g., "HIGH", "MEDIUM", "LOW", "INFO", "ERROR").
            check_name (str): The name of the check that generated the finding.
            message (str): A detailed description of the finding.
            resource_id (str, optional): The ID of the affected AWS resource. Defaults to "N/A".
            resource_type (str, optional): The type of the affected AWS resource. Defaults to "N/A".
        """
        self.findings.append({
            "severity": severity,
            "check_name": check_name,
            "message": message,
            "resource_id": resource_id,
            "resource_type": resource_type,
            "region": self.region
        })

    def _get_s3_client(self):
        """
        Returns an S3 client.
        """
        return self.session.client('s3')

    def _get_iam_client(self):
        """
        Returns an IAM client.
        """
        return self.session.client('iam')

    def _get_ec2_client(self):
        """
        Returns an EC2 client.
        """
        return self.session.client('ec2')

    def _get_cloudtrail_client(self):
        """
        Returns a CloudTrail client.
        """
        return self.session.client('cloudtrail')

    def check_s3_public_access(self):
        """
        Checks S3 buckets for public access configurations.
        """
        check_name = "S3_PUBLIC_ACCESS"
        print(f"Running {check_name} check...")
        try:
            s3 = self._get_s3_client()
            response = s3.list_buckets()
            for bucket in response['Buckets']:
                bucket_name = bucket['Name']
                try:
                    # Check Block Public Access settings
                    bpa_config = s3.get_public_access_block(Bucket=bucket_name)
                    bpa_enabled = bpa_config['PublicAccessBlockConfiguration']['BlockPublicAcls'] and \
                                  bpa_config['PublicAccessBlockConfiguration']['IgnorePublicAcls'] and \
                                  bpa_config['PublicAccessBlockConfiguration']['BlockPublicPolicy'] and \
                                  bpa_config['PublicAccessBlockConfiguration']['RestrictPublicBuckets']
                    if not bpa_enabled:
                        self._add_finding(
                            "HIGH", check_name, "S3 bucket does not have all Block Public Access settings enabled.",
                            bucket_name, "AWS::S3::Bucket"
                        )

                    # Check bucket policy for public access
                    try:
                        policy = s3.get_bucket_policy(Bucket=bucket_name)
                        policy_doc = json.loads(policy['Policy'])
                        for statement in policy_doc.get('Statement', []):
                            if statement.get('Effect') == 'Allow' and 'Principal' in statement and \
                                ('*' in statement['Principal'] or (isinstance(statement['Principal'], dict) and 'AWS' in statement['Principal'] and '*' in statement['Principal']['AWS'])):
                                self._add_finding(
                                    "HIGH", check_name, "S3 bucket policy allows public access.",
                                    bucket_name, "AWS::S3::Bucket"
                                )
                                break
                    except s3.exceptions.ClientError as e:
                        if e.response['Error']['Code'] != 'NoSuchBucketPolicy':
                            self._add_finding(
                                "ERROR", check_name, f"Could not retrieve bucket policy for {bucket_name}: {e}",
                                bucket_name, "AWS::S3::Bucket"
                            )

                except s3.exceptions.ClientError as e:
                    if e.response['Error']['Code'] == 'NoSuchPublicAccessBlockConfiguration':
                        self._add_finding(
                            "HIGH", check_name, "S3 bucket does not have Block Public Access configured.",
                            bucket_name, "AWS::S3::Bucket"
                        )
                    else:
                        self._add_finding(
                            "ERROR", check_name, f"Could not check public access for {bucket_name}: {e}",
                            bucket_name, "AWS::S3::Bucket"
                        )
        except Exception as e:
            self._add_finding("ERROR", check_name, f"Failed to list S3 buckets: {e}")

    def check_s3_encryption(self):
        """
        Checks S3 buckets for default encryption configuration.
        """
        check_name = "S3_ENCRYPTION"
        print(f"Running {check_name} check...")
        try:
            s3 = self._get_s3_client()
            response = s3.list_buckets()
            for bucket in response['Buckets']:
                bucket_name = bucket['Name']
                try:
                    s3.get_bucket_encryption(Bucket=bucket_name)
                except s3.exceptions.ClientError as e:
                    if e.response['Error']['Code'] == 'ServerSideEncryptionConfigurationNotFoundError':
                        self._add_finding(
                            "MEDIUM", check_name, "S3 bucket does not have default encryption enabled.",
                            bucket_name, "AWS::S3::Bucket"
                        )
                    else:
                        self._add_finding(
                            "ERROR", check_name, f"Could not check encryption for {bucket_name}: {e}",
                            bucket_name, "AWS::S3::Bucket"
                        )
        except Exception as e:
            self._add_finding("ERROR", check_name, f"Failed to list S3 buckets: {e}")

    def check_iam_policy_wildcards(self):
        """
        Checks IAM policies for actions or resources defined with '*'.
        """
        check_name = "IAM_WILDCARDS"
        print(f"Running {check_name} check...")
        try:
            iam = self._get_iam_client()
            policies = []

            # Managed policies
            for policy_type in ['AWS', 'CustomerManaged']:
                paginator = iam.get_paginator('list_policies')
                for response in paginator.paginate(Scope=policy_type):
                    policies.extend(response['Policies'])

            # Inline policies (users, groups, roles)
            for user in iam.list_users()['Users']:
                for policy in iam.list_user_policies(UserName=user['UserName'])['PolicyNames']:
                    policy_doc = iam.get_user_policy(UserName=user['UserName'], PolicyName=policy)['PolicyDocument']
                    self._evaluate_iam_policy(policy_doc, check_name, f"User: {user['UserName']} (Inline)")

            for group in iam.list_groups()['Groups']:
                for policy in iam.list_group_policies(GroupName=group['GroupName'])['PolicyNames']:
                    policy_doc = iam.get_group_policy(GroupName=group['GroupName'], PolicyName=policy)['PolicyDocument']
                    self._evaluate_iam_policy(policy_doc, check_name, f"Group: {group['GroupName']} (Inline)")

            for role in iam.list_roles()['Roles']:
                for policy in iam.list_role_policies(RoleName=role['RoleName'])['PolicyNames']:
                    policy_doc = iam.get_role_policy(RoleName=role['RoleName'], PolicyName=policy)['PolicyDocument']
                    self._evaluate_iam_policy(policy_doc, check_name, f"Role: {role['RoleName']} (Inline)")

            for policy_summary in policies:
                try:
                    version_response = iam.get_policy_version(
                        PolicyArn=policy_summary['Arn'],
                        VersionId=policy_summary['DefaultVersionId']
                    )
                    policy_doc = version_response['PolicyVersion']['Document']
                    self._evaluate_iam_policy(policy_doc, check_name, f"Managed Policy: {policy_summary['PolicyName']}")
                except Exception as e:
                    self._add_finding(
                        "ERROR", check_name, f"Could not retrieve policy version for {policy_summary['PolicyName']}: {e}",
                        policy_summary['Arn'], "AWS::IAM::Policy"
                    )

        except Exception as e:
            self._add_finding("ERROR", check_name, f"Failed to list IAM policies: {e}")

    def _evaluate_iam_policy(self, policy_doc, check_name, resource_identifier):
        """
        Helper to evaluate an IAM policy document for wildcard actions or resources.
        """
        for statement in policy_doc.get('Statement', []):
            if statement.get('Effect') == 'Allow':
                actions = statement.get('Action', [])
                resources = statement.get('Resource', [])

                if isinstance(actions, str): # Handle single action string
                    actions = [actions]
                if isinstance(resources, str): # Handle single resource string
                    resources = [resources]

                if '*' in actions:
                    self._add_finding(
                        "HIGH", check_name, f"IAM policy allows all actions ('*') on {resource_identifier}.",
                        resource_identifier, "AWS::IAM::Policy"
                    )
                if '*' in resources:
                    self._add_finding(
                        "HIGH", check_name, f"IAM policy allows all resources ('*') on {resource_identifier}.",
                        resource_identifier, "AWS::IAM::Policy"
                    )

    def check_security_group_ingress(self):
        """
        Checks EC2 Security Groups for overly permissive ingress rules (0.0.0.0/0).
        """
        check_name = "SECURITY_GROUP_INGRESS"
        print(f"Running {check_name} check...")
        try:
            ec2 = self._get_ec2_client()
            response = ec2.describe_security_groups()
            for sg in response['SecurityGroups']:
                sg_id = sg['GroupId']
                sg_name = sg['GroupName']
                for ip_permission in sg.get('IpPermissions', []):
                    for ip_range in ip_permission.get('IpRanges', []):
                        if ip_range.get('CidrIp') == '0.0.0.0/0':
                            port_info = "All Ports" if 'FromPort' not in ip_permission else \
                                        f"Port {ip_permission['FromPort']}" if ip_permission['FromPort'] == ip_permission.get('ToPort') else \
                                        f"Ports {ip_permission['FromPort']}-{ip_permission.get('ToPort')}"
                            self._add_finding(
                                "HIGH", check_name,
                                f"Security Group '{sg_name}' ({sg_id}) allows inbound access from 0.0.0.0/0 on {port_info}.",
                                sg_id, "AWS::EC2::SecurityGroup"
                            )
        except Exception as e:
            self._add_finding("ERROR", check_name, f"Failed to describe Security Groups: {e}")

    def check_unattached_ebs_volumes(self):
        """
        Checks for unattached EBS volumes to identify potential cost savings.
        """
        check_name = "UNATTACHED_EBS_VOLUMES"
        print(f"Running {check_name} check...")
        try:
            ec2 = self._get_ec2_client()
            response = ec2.describe_volumes(Filters=[{'Name': 'status', 'Values': ['available']}]
            )
            for volume in response['Volumes']:
                self._add_finding(
                    "LOW", check_name, "Unattached EBS volume found.",
                    volume['VolumeId'], "AWS::EC2::Volume"
                )
        except Exception as e:
            self._add_finding("ERROR", check_name, f"Failed to describe EBS volumes: {e}")

    def check_unassociated_elastic_ips(self):
        """
        Checks for unassociated Elastic IPs to identify potential cost savings.
        """
        check_name = "UNASSOCIATED_ELASTIC_IPS"
        print(f"Running {check_name} check...")
        try:
            ec2 = self._get_ec2_client()
            response = ec2.describe_addresses()
            for eip in response['Addresses']:
                if 'InstanceId' not in eip:
                    self._add_finding(
                        "LOW", check_name, "Unassociated Elastic IP address found.",
                        eip['AllocationId'], "AWS::EC2::EIP"
                    )
        except Exception as e:
            self._add_finding("ERROR", check_name, f"Failed to describe Elastic IPs: {e}")

    def check_cloudtrail_all_regions(self):
        """
        Checks if CloudTrail is enabled and logging to all regions.
        """
        check_name = "CLOUDTRAIL_ALL_REGIONS"
        print(f"Running {check_name} check...")
        try:
            cloudtrail = self._get_cloudtrail_client()
            response = cloudtrail.describe_trails()
            is_multi_region_trail_found = False
            for trail in response['trailList']:
                if trail.get('IsMultiRegionTrail'):
                    is_multi_region_trail_found = True
                    break
            if not is_multi_region_trail_found:
                self._add_finding(
                    "HIGH", check_name, "No multi-region CloudTrail trail found.",
                    "N/A", "AWS::CloudTrail::Trail"
                )
        except Exception as e:
            self._add_finding("ERROR", check_name, f"Failed to describe CloudTrail trails: {e}")

    def check_root_account_mfa(self):
        """
        Checks if the root account has MFA enabled.
        Note: This check requires specific IAM permissions (iam:GetAccountSummary).
        """
        check_name = "ROOT_ACCOUNT_MFA"
        print(f"Running {check_name} check...")
        try:
            iam = self._get_iam_client()
            account_summary = iam.get_account_summary()
            if account_summary['SummaryMap'].get('AccountMFAEnabled') == 0:
                self._add_finding(
                    "CRITICAL", check_name, "Root account does not have MFA enabled.",
                    "N/A", "AWS::IAM::Account"
                )
        except iam.exceptions.ClientError as e:
            if e.response['Error']['Code'] == 'AccessDenied':
                self._add_finding(
                    "INFO", check_name, "Insufficient permissions to check root account MFA. Requires iam:GetAccountSummary."
                )
            else:
                self._add_finding("ERROR", check_name, f"Failed to get account summary: {e}")
        except Exception as e:
            self._add_finding("ERROR", check_name, f"Failed to check root account MFA: {e}")

    def run_checks(self, checks_to_run=None):
        """
        Runs specified checks or all available checks.

        Args:
            checks_to_run (list, optional): A list of check names to execute. If None, all checks are run.
        """
        available_checks = {
            "S3_PUBLIC_ACCESS": self.check_s3_public_access,
            "S3_ENCRYPTION": self.check_s3_encryption,
            "IAM_WILDCARDS": self.check_iam_policy_wildcards,
            "SECURITY_GROUP_INGRESS": self.check_security_group_ingress,
            "UNATTACHED_EBS_VOLUMES": self.check_unattached_ebs_volumes,
            "UNASSOCIATED_ELASTIC_IPS": self.check_unassociated_elastic_ips,
            "CLOUDTRAIL_ALL_REGIONS": self.check_cloudtrail_all_regions,
            "ROOT_ACCOUNT_MFA": self.check_root_account_mfa,
        }

        if checks_to_run:
            for check_name in checks_to_run:
                if check_name in available_checks:
                    available_checks[check_name]()
                else:
                    self._add_finding("WARNING", "Invalid Check", f"Unknown check specified: {check_name}")
        else:
            for check_func in available_checks.values():
                check_func()

    def print_findings(self, output_format="text"):
        """
        Prints the collected findings in the specified format.

        Args:
            output_format (str): The desired output format ("text" or "json").
        """
        if output_format == "json":
            print(json.dumps(self.findings, indent=2))
        else:
            if not self.findings:
                print("No issues found. Your infrastructure looks good!")
                return

            print("\n--- InfraValidator Findings ---")
            for finding in self.findings:
                print(f"Severity: {finding['severity']}")
                print(f"Check: {finding['check_name']}")
                print(f"Message: {finding['message']}")
                print(f"Resource ID: {finding['resource_id']}")
                print(f"Resource Type: {finding['resource_type']}")
                print(f"Region: {finding['region']}")
                print("-------------------------------")

def main():
    parser = argparse.ArgumentParser(
        description="InfraValidator: Pre-deployment validation tool for AWS infrastructure."
    )
    parser.add_argument(
        "--region",
        required=True,
        help="The AWS region to perform checks in (e.g., us-east-1)"
    )
    parser.add_argument(
        "--profile",
        help="The AWS CLI profile to use (e.g., dev-account)"
    )
    parser.add_argument(
        "--checks",
        help="Comma-separated list of specific checks to run (e.g., S3_PUBLIC_ACCESS,IAM_WILDCARDS)"
    )
    parser.add_argument(
        "--output-format",
        default="text",
        choices=["text", "json"],
        help="Output format for findings (text or json). Default is text."
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Enable verbose output (currently not implemented for detailed logging, but can be extended)"
    )

    args = parser.parse_args()

    checks_to_run = args.checks.split(',') if args.checks else None

    validator = InfraValidator(args.region, args.profile)
    validator.run_checks(checks_to_run)
    validator.print_findings(args.output_format)

if __name__ == "__main__":
    main()

