
import argparse
import boto3
import json
import datetime
from botocore.exceptions import ClientError, NoCredentialsError, ParamValidationError

class IAMDoctor:
    """IAM Doctor: Comprehensive AWS IAM audit tool.

    This tool detects unused credentials, overly permissive policies, and common
    security misconfigurations within an AWS IAM environment. It also provides
    auto-fix recommendations for identified issues.
    """

    def __init__(self, session=None):
        """
        Initializes the IAMDoctor with an optional boto3 session.

        Args:
            session (boto3.Session, optional): A pre-configured boto3 session.
                                               If None, a new session is created.
        Raises:
            NoCredentialsError: If AWS credentials are not found.
            Exception: For other initialization errors.
        """
        try:
            self.session = session if session else boto3.Session()
            self.iam_client = self.session.client("iam")
            # Test credentials immediately
            self.iam_client.get_user(UserName=self.session.client("sts").get_caller_identity()["Arn"].split("/")[-1])
        except NoCredentialsError:
            print("Error: AWS credentials not found. Please configure your AWS CLI or environment variables.")
            raise
        except ClientError as e:
            if e.response["Error"]["Code"] == "AccessDenied":
                print("Error: Access Denied. Please ensure your AWS credentials have sufficient permissions for IAM actions.")
                raise
            else:
                print(f"An AWS client error occurred during initialization: {e}")
                raise
        except Exception as e:
            print(f"An unexpected error occurred during initialization: {e}")
            raise

    def _get_all_users(self):
        """
        Helper method to retrieve all IAM users in the AWS account.

        Returns:
            list: A list of dictionaries, each representing an IAM user.
        Raises:
            ClientError: If an AWS client error occurs during the API call.
        """
        users = []
        try:
            paginator = self.iam_client.get_paginator("list_users")
            for page in paginator.paginate():
                users.extend(page["Users"])
        except ClientError as e:
            print(f"Error listing IAM users: {e}")
            raise
        return users

    def _get_all_roles(self):
        """
        Helper method to retrieve all IAM roles in the AWS account.

        Returns:
            list: A list of dictionaries, each representing an IAM role.
        Raises:
            ClientError: If an AWS client error occurs during the API call.
        """
        roles = []
        try:
            paginator = self.iam_client.get_paginator("list_roles")
            for page in paginator.paginate():
                roles.extend(page["Roles"])
        except ClientError as e:
            print(f"Error listing IAM roles: {e}")
            raise
        return roles

    def _get_all_policies(self):
        """
        Helper method to retrieve all customer-managed IAM policies in the AWS account.

        Returns:
            list: A list of dictionaries, each representing an IAM policy.
        Raises:
            ClientError: If an AWS client error occurs during the API call.
        """
        policies = []
        try:
            paginator = self.iam_client.get_paginator("list_policies")
            # Scope='Local' filters for customer-managed policies only
            for page in paginator.paginate(Scope="Local"):
                policies.extend(page["Policies"])
        except ClientError as e:
            print(f"Error listing IAM policies: {e}")
            raise
        return policies

    def find_unused_credentials(self, inactivity_threshold_days=90):
        """
        Detects unused IAM user credentials (access keys, passwords).

        Args:
            inactivity_threshold_days (int): Number of days after which credentials
                                             are considered unused if not accessed.

        Returns:
            list: A list of dictionaries, each describing an unused credential finding.
        """
        print("Finding unused credentials...")
        unused_credentials = []
        users = self._get_all_users()
        now = datetime.datetime.now(datetime.timezone.utc) # Use timezone-aware datetime

        for user in users:
            user_name = user["UserName"]

            # Check for unused access keys
            try:
                access_keys = self.iam_client.list_access_keys(UserName=user_name)["AccessKeyMetadata"]
                for key in access_keys:
                    access_key_id = key["AccessKeyId"]
                    # Only check active keys
                    if key["Status"] == "Active":
                        try:
                            last_used_response = self.iam_client.get_access_key_last_used(AccessKeyId=access_key_id)["AccessKeyLastUsed"]
                            if "LastUsedDate" not in last_used_response:
                                unused_credentials.append({
                                    "type": "unused_access_key",
                                    "user": user_name,
                                    "access_key_id": access_key_id,
                                    "message": "Access key has never been used."
                                })
                            else:
                                last_used_date = last_used_response["LastUsedDate"]
                                # Ensure last_used_date is timezone-aware for comparison
                                if last_used_date.tzinfo is None: # If not timezone-aware, assume UTC
                                    last_used_date = last_used_date.replace(tzinfo=datetime.timezone.utc)

                                if (now - last_used_date).days > inactivity_threshold_days:
                                    unused_credentials.append({
                                        "type": "unused_access_key",
                                        "user": user_name,
                                        "access_key_id": access_key_id,
                                        "last_used": last_used_date.isoformat(),
                                        "message": f"Access key not used in { (now - last_used_date).days } days."
                                    })
                        except ClientError as e:
                            if e.response["Error"]["Code"] == "NoSuchEntity":
                                # This can happen if the key is deleted between list and get_access_key_last_used
                                print(f"Warning: Access key {access_key_id} for user {user_name} not found during last used check. It might have been deleted.")
                            else:
                                print(f"Error checking last used for access key {access_key_id} of user {user_name}: {e}")
            except ClientError as e:
                print(f"Error listing access keys for user {user_name}: {e}")

            # Check for unused passwords (console access)
            # Only applicable if the user has a password set
            if "PasswordLastUsed" in user:
                password_last_used_date = user["PasswordLastUsed"]
                if password_last_used_date.tzinfo is None: # If not timezone-aware, assume UTC
                    password_last_used_date = password_last_used_date.replace(tzinfo=datetime.timezone.utc)

                if (now - password_last_used_date).days > inactivity_threshold_days:
                    unused_credentials.append({
                        "type": "unused_password",
                        "user": user_name,
                        "last_used": password_last_used_date.isoformat(),
                        "message": f"Password not used for console login in { (now - password_last_used_date).days } days."
                    })
            elif "CreateDate" in user and "PasswordLastUsed" not in user:
                 # User has a password but it has never been used
                unused_credentials.append({
                    "type": "unused_password",
                    "user": user_name,
                    "message": "Password has never been used for console login."
                })
        return unused_credentials

    def find_overly_permissive_policies(self):
        """
        Detects overly permissive IAM policies that grant excessive permissions.

        Returns:
            list: A list of dictionaries, each describing an overly permissive policy finding.
        """
        print("Finding overly permissive policies...")
        overly_permissive_policies = []
        policies = self._get_all_policies()

        for policy in policies:
            policy_name = policy["PolicyName"]
            policy_arn = policy["Arn"]
            try:
                # Get the default version of the policy document
                policy_version = self.iam_client.get_policy_version(
                    PolicyArn=policy_arn,
                    VersionId=policy["DefaultVersionId"]
                )
                policy_document = policy_version["PolicyVersion"]["Document"]

                # Iterate through each statement in the policy document
                for statement in policy_document.get("Statement", []):
                    if statement.get("Effect") == "Allow":
                        actions = statement.get("Action", [])
                        resources = statement.get("Resource", [])

                        # Normalize actions and resources to lists for consistent checking
                        if isinstance(actions, str): actions = [actions]
                        if isinstance(resources, str): resources = [resources]

                        # Check for policies that allow all actions on all resources (e.g., "Action": "*", "Resource": "*")
                        if ("*" in actions or "iam:*" in actions) and ("*" in resources):
                            overly_permissive_policies.append({
                                "type": "overly_permissive_policy",
                                "policy_name": policy_name,
                                "policy_arn": policy_arn,
                                "statement": statement,
                                "message": "Policy allows all actions on all resources (wildcard access)."
                            })
                        # More specific checks for broad administrative actions combined with wildcard resources
                        elif any(action.endswith(":*") or action == "*" for action in actions) and ("*" in resources):
                             overly_permissive_policies.append({
                                "type": "overly_permissive_policy",
                                "policy_name": policy_name,
                                "policy_arn": policy_arn,
                                "statement": statement,
                                "message": "Policy allows broad administrative actions (e.g., service:*) on all resources."
                            })

            except ClientError as e:
                print(f"Error processing policy {policy_name} ({policy_arn}): {e}")
                continue
            except ParamValidationError as e:
                print(f"Validation error for policy {policy_name} ({policy_arn}): {e}. Policy document might be malformed.")
                continue
            except Exception as e:
                print(f"An unexpected error occurred while processing policy {policy_name} ({policy_arn}): {e}")
                continue
        return overly_permissive_policies

    def find_security_misconfigurations(self):
        """
        Detects common IAM security misconfigurations, such as users without MFA.

        Returns:
            list: A list of dictionaries, each describing a security misconfiguration finding.
        """
        print("Finding security misconfigurations...")
        misconfigurations = []
        users = self._get_all_users()

        # Check for users without MFA enabled
        for user in users:
            user_name = user["UserName"]
            try:
                mfa_devices = self.iam_client.list_mfa_devices(UserName=user_name)["MFADevices"]
                if not mfa_devices:
                    misconfigurations.append({
                        "type": "mfa_not_enabled",
                        "user": user_name,
                        "message": "IAM user does not have MFA enabled."
                    })
            except ClientError as e:
                print(f"Error checking MFA for user {user_name}: {e}")
                continue
            except Exception as e:
                print(f"An unexpected error occurred while checking MFA for user {user_name}: {e}")
                continue

        # Note: Checking for root account access keys programmatically is complex and often discouraged.
        # AWS recommends using AWS Config rules or manual checks for this. We'll omit direct programmatic check here.
        # misconfigurations.append({
        #     "type": "root_access_key_present",
        #     "message": "Root account access keys should not be used. Verify manually or via AWS Config."
        # })

        # Further misconfigurations could include: 
        # - Users with inline policies (prefer managed policies)
        # - Roles without external ID where appropriate
        # - Policies allowing 'iam:PassRole' without resource constraints

        return misconfigurations

    def generate_fix_recommendations(self, findings):
        """
        Generates auto-fix recommendations based on the audit findings.

        Args:
            findings (list): A list of dictionaries, each representing an audit finding.

        Returns:
            list: A list of dictionaries, each containing a fix recommendation.
        """
        print("Generating fix recommendations...")
        recommendations = []
        for finding in findings:
            if finding["type"] == "unused_access_key":
                recommendations.append({
                    "finding_type": finding["type"],
                    "user": finding["user"],
                    "access_key_id": finding["access_key_id"],
                    "recommendation": f"Consider deactivating or deleting access key {finding["access_key_id"]} for user {finding["user"]}."
                })
            elif finding["type"] == "unused_password":
                recommendations.append({
                    "finding_type": finding["type"],
                    "user": finding["user"],
                    "recommendation": f"Consider removing console password for user {finding["user"]} if console access is not required, or enforce password rotation."
                })
            elif finding["type"] == "overly_permissive_policy":
                recommendations.append({
                    "finding_type": finding["type"],
                    "policy_name": finding["policy_name"],
                    "policy_arn": finding["policy_arn"],
                    "recommendation": f"Revise policy {finding["policy_name"]} to follow the principle of least privilege. Avoid wildcard actions and resources."
                })
            elif finding["type"] == "mfa_not_enabled":
                recommendations.append({
                    "finding_type": finding["type"],
                    "user": finding["user"],
                    "recommendation": f"Enforce MFA for user {finding["user"]} to enhance security. Use `aws iam enable-mfa-device`."
                })
        return recommendations

def main():
    """
    Main function to parse arguments and run the IAM Doctor audit.
    """
    parser = argparse.ArgumentParser(description="IAM Doctor: Comprehensive AWS IAM audit tool.")
    parser.add_argument("--profile", type=str, help="Use a specific AWS profile from your credentials file.")
    parser.add_argument("--region", type=str, help="Specify the AWS region.")
    parser.add_argument("--audit-unused-credentials", action="store_true", help="Audit for unused IAM credentials.")
    parser.add_argument("--audit-overly-permissive-policies", action="store_true", help="Audit for overly permissive IAM policies.")
    parser.add_argument("--audit-security-misconfigurations", action="store_true", help="Audit for common IAM security misconfigurations.")
    parser.add_argument("--inactivity-threshold", type=int, default=90, help="Number of days after which credentials are considered unused (default: 90).")

    args = parser.parse_args()

    session_args = {}
    if args.profile: 
        session_args["profile_name"] = args.profile
    if args.region: 
        session_args["region_name"] = args.region

    try:
        session = boto3.Session(**session_args) if session_args else None
        doctor = IAMDoctor(session=session)
    except (NoCredentialsError, ClientError, Exception) as e:
        print(f"Initialization failed: {e}")
        return # Exit if initialization fails

    all_findings = []
    audit_performed = False

    if args.audit_unused_credentials:
        audit_performed = True
        all_findings.extend(doctor.find_unused_credentials(inactivity_threshold_days=args.inactivity_threshold))
    if args.audit_overly_permissive_policies:
        audit_performed = True
        all_findings.extend(doctor.find_overly_permissive_policies())
    if args.audit_security_misconfigurations:
        audit_performed = True
        all_findings.extend(doctor.find_security_misconfigurations())

    if not audit_performed:
        print("No audit options specified. Please use at least one of --audit-unused-credentials, --audit-overly-permissive-policies, or --audit-security-misconfigurations.")
        parser.print_help()
        return

    if all_findings:
        print("\n--- Audit Findings ---")
        for finding in all_findings:
            print(json.dumps(finding, indent=2))
        
        recommendations = doctor.generate_fix_recommendations(all_findings)
        if recommendations:
            print("\n--- Fix Recommendations ---")
            for rec in recommendations:
                print(json.dumps(rec, indent=2))
    else:
        print("No issues found based on the selected audit criteria.")

if __name__ == "__main__":
    main()

