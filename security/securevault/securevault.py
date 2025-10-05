import boto3
from botocore.exceptions import ClientError
import json
import logging
from datetime import datetime, timedelta

# Configure logging
logging.basicConfig(level=logging.INFO, format=\'%(asctime)s - %(levelname)s - %(message)s\')

class SecureVault:
    """
    A class to manage AWS Secrets Manager and Parameter Store operations.
    """
    def __init__(self, region_name=None):
        """
        Initializes the SecureVault client.

        Args:
            region_name (str, optional): The AWS region to use. If None, uses the default configured region.
        """
        self.secretsmanager_client = boto3.client(\'secretsmanager\', region_name=region_name)
        self.ssm_client = boto3.client(\'ssm\', region_name=region_name)
        logging.info(f"SecureVault initialized for region: {self.secretsmanager_client.meta.region_name}")

    # --- Secrets Manager Operations ---

    def create_secret(self, name, secret_string=None, secret_binary=None, description=None, tags=None, kms_key_id=None):
        """
        Creates a new secret in AWS Secrets Manager.

        Args:
            name (str): The name of the secret.
            secret_string (str, optional): The text data of the secret. Cannot be used with secret_binary.
            secret_binary (bytes, optional): The binary data of the secret. Cannot be used with secret_string.
            description (str, optional): A description of the secret.
            tags (list, optional): A list of tags to attach to the secret. Each tag is a dict with \'Key\' and \'Value\'.
            kms_key_id (str, optional): The ARN or alias of the KMS key to encrypt the secret.

        Returns:
            dict: The response from the create_secret API call.

        Raises:
            ClientError: If an AWS API error occurs.
            ValueError: If both secret_string and secret_binary are provided.
        """
        if secret_string and secret_binary:
            raise ValueError("Cannot specify both secret_string and secret_binary.")
        if not secret_string and not secret_binary:
            raise ValueError("Must specify either secret_string or secret_binary.")

        try:
            kwargs = {
                \'Name\': name,
                \'Description\': description or f\'Secret for {name}\,',
            }
            if secret_string:
                kwargs[\'SecretString\'] = secret_string
            if secret_binary:
                kwargs[\'SecretBinary\'] = secret_binary
            if tags:
                kwargs[\'Tags\'] = tags
            if kms_key_id:
                kwargs[\'KmsKeyId\'] = kms_key_id

            response = self.secretsmanager_client.create_secret(**kwargs)
            logging.info(f"Secret \'{name}\' created successfully.")
            return response
        except ClientError as e:
            logging.error(f"Error creating secret \'{name}\'": {e}")
            raise

    def get_secret(self, secret_id):
        """
        Retrieves the value of a secret from AWS Secrets Manager.

        Args:
            secret_id (str): The ARN or name of the secret.

        Returns:
            dict: The retrieved secret, including SecretString or SecretBinary.

        Raises:
            ClientError: If an AWS API error occurs.
        """
        try:
            response = self.secretsmanager_client.get_secret_value(SecretId=secret_id)
            logging.info(f"Secret \'{secret_id}\' retrieved successfully.")
            return response
        except ClientError as e:
            logging.error(f"Error retrieving secret \'{secret_id}\'": {e}")
            raise

    def update_secret(self, secret_id, secret_string=None, secret_binary=None, description=None, kms_key_id=None):
        """
        Updates the value or description of an existing secret in AWS Secrets Manager.

        Args:
            secret_id (str): The ARN or name of the secret.
            secret_string (str, optional): The new text data of the secret. Cannot be used with secret_binary.
            secret_binary (bytes, optional): The new binary data of the secret. Cannot be used with secret_string.
            description (str, optional): A new description for the secret.
            kms_key_id (str, optional): The ARN or alias of the KMS key to encrypt the secret.

        Returns:
            dict: The response from the update_secret API call.

        Raises:
            ClientError: If an AWS API error occurs.
            ValueError: If both secret_string and secret_binary are provided.
        """
        if secret_string and secret_binary:
            raise ValueError("Cannot specify both secret_string and secret_binary.")

        try:
            kwargs = {
                \'SecretId\': secret_id,
            }
            if secret_string:
                kwargs[\'SecretString\'] = secret_string
            if secret_binary:
                kwargs[\'SecretBinary\'] = secret_binary
            if description:
                kwargs[\'Description\'] = description
            if kms_key_id:
                kwargs[\'KmsKeyId\'] = kms_key_id

            response = self.secretsmanager_client.update_secret(**kwargs)
            logging.info(f"Secret \'{secret_id}\' updated successfully.")
            return response
        except ClientError as e:
            logging.error(f"Error updating secret \'{secret_id}\'": {e}")
            raise

    def delete_secret(self, secret_id, recovery_window_in_days=30, force_delete_without_recovery=False):
        """
        Deletes a secret from AWS Secrets Manager.

        Args:
            secret_id (str): The ARN or name of the secret.
            recovery_window_in_days (int, optional): The number of days to wait before permanently deleting the secret.
                                                    Defaults to 30 days. Minimum 7 days, maximum 30 days.
            force_delete_without_recovery (bool, optional): If True, immediately deletes the secret without a recovery window.
                                                            Use with extreme caution. Defaults to False.

        Returns:
            dict: The response from the delete_secret API call.

        Raises:
            ClientError: If an AWS API error occurs.
        """
        try:
            kwargs = {
                \'SecretId\': secret_id,
            }
            if force_delete_without_recovery:
                kwargs[\'ForceDeleteWithoutRecovery\'] = True
            else:
                kwargs[\'RecoveryWindowInDays\'] = recovery_window_in_days

            response = self.secretsmanager_client.delete_secret(**kwargs)
            logging.info(f"Secret \'{secret_id}\' scheduled for deletion.")
            return response
        except ClientError as e:
            logging.error(f"Error deleting secret \'{secret_id}\'": {e}")
            raise

    def rotate_secret(self, secret_id, rotation_lambda_arn, rotation_rules=None):
        """
        Configures or starts secret rotation for a secret.

        Args:
            secret_id (str): The ARN or name of the secret.
            rotation_lambda_arn (str): The ARN of the Lambda function that performs the rotation.
            rotation_rules (dict, optional): A dictionary containing rotation rules, e.g., {\'AutomaticallyRotateAfterDays\': 30}.

        Returns:
            dict: The response from the rotate_secret API call.

        Raises:
            ClientError: If an AWS API error occurs.
        """
        try:
            kwargs = {
                \'SecretId\': secret_id,
                \'RotationLambdaARN\': rotation_lambda_arn,
                \'RotationEnabled\': True,
            }
            if rotation_rules:
                kwargs[\'RotationRules\'] = rotation_rules

            response = self.secretsmanager_client.rotate_secret(**kwargs)
            logging.info(f"Secret \'{secret_id}\' rotation configured/started.")
            return response
        except ClientError as e:
            logging.error(f"Error configuring/starting rotation for secret \'{secret_id}\'": {e}")
            raise

    def describe_secret(self, secret_id):
        """
        Retrieves the details of a secret from AWS Secrets Manager.

        Args:
            secret_id (str): The ARN or name of the secret.

        Returns:
            dict: The secret\'s metadata.

        Raises:
            ClientError: If an AWS API error occurs.
        """
        try:
            response = self.secretsmanager_client.describe_secret(SecretId=secret_id)
            logging.info(f"Described secret \'{secret_id}\'")
            return response
        except ClientError as e:
            logging.error(f"Error describing secret \'{secret_id}\'": {e}")
            raise

    def validate_secret_encryption(self, secret_id):
        """
        Validates if a secret is encrypted with a customer-managed KMS key (CMK) or AWS-managed key.

        Args:
            secret_id (str): The ARN or name of the secret.

        Returns:
            str: A string indicating the encryption status (e.g., \'AWS_MANAGED\', \'CUSTOMER_MANAGED\', \'UNKNOWN\').

        Raises:
            ClientError: If an AWS API error occurs.
        """
        try:
            secret_details = self.describe_secret(secret_id)
            kms_key_id = secret_details.get(\'KmsKeyId\')

            if kms_key_id:
                # Check if it\'s an AWS-managed key (e.g., \'aws/secretsmanager\')
                if kms_key_id.startswith(\'arn:aws:kms:\') and \':alias/aws/\' in kms_key_id:
                    return \'AWS_MANAGED\'
                elif kms_key_id.startswith(\'arn:aws:kms:\') or \'alias/\' in kms_key_id:
                    return \'CUSTOMER_MANAGED\'
                else:
                    return \'UNKNOWN\' # Should not happen if KmsKeyId is present
            else:
                # If KmsKeyId is not present, it uses the default AWS-managed key
                return \'AWS_MANAGED\'
        except ClientError as e:
            logging.error(f"Error validating encryption for secret \'{secret_id}\'": {e}")
            raise

    def list_secrets(self, max_results=100, next_token=None):
        """
        Lists all secrets in the AWS account.

        Args:
            max_results (int, optional): The maximum number of results to return in one response. Defaults to 100.
            next_token (str, optional): A token to specify where to start paginating. Used for subsequent calls.

        Returns:
            dict: A dictionary containing \'SecretList\' and \'NextToken\' if more results are available.

        Raises:
            ClientError: If an AWS API error occurs.
        """
        try:
            kwargs = {\'MaxResults\': max_results}
            if next_token:
                kwargs[\'NextToken\'] = next_token

            response = self.secretsmanager_client.list_secrets(**kwargs)
            logging.info("Listed secrets successfully.")
            return response
        except ClientError as e:
            logging.error(f"Error listing secrets: {e}")
            raise

    def audit_secret_access(self, secret_id, look_back_hours=24):
        """
        Audits recent access events for a specific secret using AWS CloudTrail.
        Note: This requires CloudTrail to be configured and logging API calls.

        Args:
            secret_id (str): The ARN or name of the secret.
            look_back_hours (int): Number of hours to look back for events. Max 7 days (168 hours).

        Returns:
            list: A list of CloudTrail events related to the secret.

        Raises:
            ClientError: If an AWS API error occurs.
        """
        cloudtrail_client = boto3.client(\'cloudtrail\', region_name=self.secretsmanager_client.meta.region_name)
        events = []
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=look_back_hours)

        try:
            paginator = cloudtrail_client.get_paginator(\'lookup_events\')
            response_iterator = paginator.paginate(
                LookupAttributes=[
                    {
                        \'AttributeKey\': \'ResourceName\',
                        \'AttributeValue\': secret_id.split(\'secret:\')[-1].split(\'/\')[0] # Extract secret name from ARN
                    },
                    {
                        \'AttributeKey\': \'ResourceType\',
                        \'AttributeValue\': \'AWS::SecretsManager::Secret\'
                    }
                ],
                StartTime=start_time,
                EndTime=end_time
            )

            for page in response_iterator:
                events.extend(page[\'Events\'])

            logging.info(f"Audited {len(events)} access events for secret \'{secret_id}\' in the last {look_back_hours} hours.")
            return events
        except ClientError as e:
            logging.error(f"Error auditing secret access for \'{secret_id}\'": {e}")
            raise




    # --- Parameter Store Operations ---

    def put_parameter(self, name, value, type=\'String\', description=None, tags=None, key_id=None, overwrite=False):
        """
        Creates or updates a parameter in AWS Systems Manager Parameter Store.

        Args:
            name (str): The fully qualified name of the parameter.
            value (str): The parameter value.
            type (str, optional): The type of parameter. Can be \'String\', \'StringList\', or \'SecureString\'. Defaults to \'String\'.
            description (str, optional): A description of the parameter.
            tags (list, optional): A list of tags to attach to the parameter. Each tag is a dict with \'Key\' and \'Value\'.
            key_id (str, optional): The KMS key ID or ARN to use for encrypting a \'SecureString\' parameter.
            overwrite (bool, optional): If True, the parameter will be updated if it already exists. Defaults to False.

        Returns:
            dict: The response from the put_parameter API call.

        Raises:
            ClientError: If an AWS API error occurs.
        """
        try:
            kwargs = {
                \"Name\": name,
                \"Value\": value,
                \"Type\": type,
                \"Overwrite\": overwrite,
            }
            if description:
                kwargs[\"Description\"] = description
            if tags:
                kwargs[\"Tags\"] = tags
            if type == \"SecureString\" and key_id:
                kwargs[\"KeyId\"] = key_id

            response = self.ssm_client.put_parameter(**kwargs)
            logging.info(f"Parameter \'{name}\' created/updated successfully.")
            return response
        except ClientError as e:
            logging.error(f"Error creating/updating parameter \'{name}\'": {e}")
            raise

    def get_parameter(self, name, with_decryption=False):
        """
        Retrieves a parameter from AWS Systems Manager Parameter Store.

        Args:
            name (str): The fully qualified name of the parameter.
            with_decryption (bool, optional): If True, decrypts \'SecureString\' parameters. Defaults to False.

        Returns:
            dict: The retrieved parameter.

        Raises:
            ClientError: If an AWS API error occurs.
        """
        try:
            response = self.ssm_client.get_parameter(Name=name, WithDecryption=with_decryption)
            logging.info(f"Parameter \'{name}\' retrieved successfully.")
            return response[\"Parameter\"]
        except ClientError as e:
            logging.error(f"Error retrieving parameter \'{name}\'": {e}")
            raise

    def delete_parameter(self, name):
        """
        Deletes a parameter from AWS Systems Manager Parameter Store.

        Args:
            name (str): The fully qualified name of the parameter.

        Returns:
            dict: The response from the delete_parameter API call.

        Raises:
            ClientError: If an AWS API error occurs.
        """
        try:
            response = self.ssm_client.delete_parameter(Name=name)
            logging.info(f"Parameter \'{name}\' deleted successfully.")
            return response
        except ClientError as e:
            logging.error(f"Error deleting parameter \'{name}\'": {e}")
            raise

    def list_parameters(self, path=\'/\', recursive=False, max_results=50, next_token=None):
        """
        Lists parameters in AWS Systems Manager Parameter Store.

        Args:
            path (str, optional): The hierarchy for the parameter. Defaults to \'/' (root).
            recursive (bool, optional): If True, retrieves all parameters within a hierarchy. Defaults to False.
            max_results (int, optional): The maximum number of items to return for this call. Defaults to 50.
            next_token (str, optional): A token to start the list from.

        Returns:
            dict: A dictionary containing \'Parameters\' and \'NextToken\' if more results are available.

        Raises:
            ClientError: If an AWS API error occurs.
        """
        try:
            kwargs = {
                \"ParameterFilters\": [
                    {
                        \"Key\": \"Path\",
                        \"Option\": \"Recursive\" if recursive else \"Equals\",
                        \"Values\": [path]
                    },
                ],
                \"MaxResults\": max_results
            }
            if next_token:
                kwargs[\"NextToken\"] = next_token

            response = self.ssm_client.describe_parameters(**kwargs)
            logging.info(f"Listed parameters under path \'{path}\' successfully.")
            return response
        except ClientError as e:
            logging.error(f"Error listing parameters under path \'{path}\'": {e}")
            raise

    def validate_parameter_encryption(self, name):
        """
        Validates if a SecureString parameter is encrypted with a customer-managed KMS key (CMK) or AWS-managed key.

        Args:
            name (str): The fully qualified name of the parameter.

        Returns:
            str: A string indicating the encryption status (e.g., \'AWS_MANAGED\', \'CUSTOMER_MANAGED\', \'NOT_SECURE_STRING\', \'UNKNOWN\').

        Raises:
            ClientError: If an AWS API error occurs.
        """
        try:
            parameter_details = self.ssm_client.describe_parameters(ParameterFilters=[
                {
                    \"Key\": \"Name\",
                    \"Option\": \"Equals\",
                    \"Values\": [name]
                }
            ])[\"Parameters\"][0]

            if parameter_details[\"Type\"] != \"SecureString\":
                return \"NOT_SECURE_STRING\"

            key_id = parameter_details.get(\'KeyId\')

            if key_id:
                # Check if it\"s an AWS-managed key (e.g., \"alias/aws/ssm\")
                if key_id.startswith(\'alias/aws/\') or (key_id.startswith(\'arn:aws:kms:\') and \':alias/aws/\') in key_id:
                    return \'AWS_MANAGED\'
                elif key_id.startswith(\'arn:aws:kms:\') or key_id.startswith(\'alias/\'):
                    return \'CUSTOMER_MANAGED\'
                else:
                    return \'UNKNOWN\'
            else:
                # If KeyId is not present for SecureString, it uses the default AWS-managed key
                return \'AWS_MANAGED\'
        except ClientError as e:
            logging.error(f"Error validating encryption for parameter \'{name}\'": {e}")
            raise




import argparse

def main():
    """
    Main function to parse command-line arguments and execute SecureVault operations.
    """
    parser = argparse.ArgumentParser(description="SecureVault: AWS Secrets Manager and Parameter Store management tool.")
    parser.add_argument("--region", type=str, help="AWS region to operate in (e.g., us-east-1).")

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # --- Secrets Manager Subcommands ---
    sm_parser = subparsers.add_parser("secret", help="AWS Secrets Manager operations")
    sm_subparsers = sm_parser.add_subparsers(dest="action", help="Secrets Manager actions")

    # Create Secret
    create_secret_parser = sm_subparsers.add_parser("create", help="Create a new secret")
    create_secret_parser.add_argument("--name", required=True, help="Name of the secret")
    create_secret_parser.add_argument("--string", help="Secret string value")
    create_secret_parser.add_argument("--binary", help="Secret binary value (base64 encoded string)")
    create_secret_parser.add_argument("--description", help="Description of the secret")
    create_secret_parser.add_argument("--tags", nargs="*", help="Tags for the secret (e.g., Key=Value Key2=Value2)")
    create_secret_parser.add_argument("--kms-key-id", help="KMS Key ID or ARN for encryption")

    # Get Secret
    get_secret_parser = sm_subparsers.add_parser("get", help="Retrieve a secret")
    get_secret_parser.add_argument("--id", required=True, help="ARN or name of the secret")

    # Update Secret
    update_secret_parser = sm_subparsers.add_parser("update", help="Update an existing secret")
    update_secret_parser.add_argument("--id", required=True, help="ARN or name of the secret")
    update_secret_parser.add_argument("--string", help="New secret string value")
    update_secret_parser.add_argument("--binary", help="New secret binary value (base64 encoded string)")
    update_secret_parser.add_argument("--description", help="New description for the secret")
    update_secret_parser.add_argument("--kms-key-id", help="New KMS Key ID or ARN for encryption")

    # Delete Secret
    delete_secret_parser = sm_subparsers.add_parser("delete", help="Delete a secret")
    delete_secret_parser.add_argument("--id", required=True, help="ARN or name of the secret")
    delete_secret_parser.add_argument("--recovery-window", type=int, default=30, help="Recovery window in days (7-30)")
    delete_secret_parser.add_argument("--force", action="store_true", help="Force delete without recovery window")

    # Rotate Secret
    rotate_secret_parser = sm_subparsers.add_parser("rotate", help="Configure/start secret rotation")
    rotate_secret_parser.add_argument("--id", required=True, help="ARN or name of the secret")
    rotate_secret_parser.add_argument("--lambda-arn", required=True, help="ARN of the rotation Lambda function")
    rotate_secret_parser.add_argument("--rotation-days", type=int, help="Automatically rotate after specified days")

    # Describe Secret
    describe_secret_parser = sm_subparsers.add_parser("describe", help="Describe a secret")
    describe_secret_parser.add_argument("--id", required=True, help="ARN or name of the secret")

    # Validate Secret Encryption
    validate_secret_encryption_parser = sm_subparsers.add_parser("validate-encryption", help="Validate secret encryption")
    validate_secret_encryption_parser.add_argument("--id", required=True, help="ARN or name of the secret")

    # List Secrets
    list_secrets_parser = sm_subparsers.add_parser("list", help="List all secrets")
    list_secrets_parser.add_argument("--max-results", type=int, default=100, help="Maximum number of results")
    list_secrets_parser.add_argument("--next-token", help="Token for pagination")

    # Audit Secret Access
    audit_secret_access_parser = sm_subparsers.add_parser("audit-access", help="Audit secret access via CloudTrail")
    audit_secret_access_parser.add_argument("--id", required=True, help="ARN or name of the secret")
    audit_secret_access_parser.add_argument("--look-back-hours", type=int, default=24, help="Hours to look back for events (max 168)")

    # --- Parameter Store Subcommands ---
    ssm_parser = subparsers.add_parser("parameter", help="AWS Systems Manager Parameter Store operations")
    ssm_subparsers = ssm_parser.add_subparsers(dest="action", help="Parameter Store actions")

    # Put Parameter
    put_parameter_parser = ssm_subparsers.add_parser("put", help="Create or update a parameter")
    put_parameter_parser.add_argument("--name", required=True, help="Name of the parameter")
    put_parameter_parser.add_argument("--value", required=True, help="Value of the parameter")
    put_parameter_parser.add_argument("--type", default="String", choices=["String", "StringList", "SecureString"], help="Type of the parameter")
    put_parameter_parser.add_argument("--description", help="Description of the parameter")
    put_parameter_parser.add_argument("--tags", nargs="*", help="Tags for the parameter (e.g., Key=Value Key2=Value2)")
    put_parameter_parser.add_argument("--key-id", help="KMS Key ID or ARN for SecureString encryption")
    put_parameter_parser.add_argument("--overwrite", action="store_true", help="Overwrite existing parameter")

    # Get Parameter
    get_parameter_parser = ssm_subparsers.add_parser("get", help="Retrieve a parameter")
    get_parameter_parser.add_argument("--name", required=True, help="Name of the parameter")
    get_parameter_parser.add_argument("--decrypt", action="store_true", help="Decrypt SecureString parameter")

    # Delete Parameter
    delete_parameter_parser = ssm_subparsers.add_parser("delete", help="Delete a parameter")
    delete_parameter_parser.add_argument("--name", required=True, help="Name of the parameter")

    # List Parameters
    list_parameters_parser = ssm_subparsers.add_parser("list", help="List parameters")
    list_parameters_parser.add_argument("--path", default="/", help="Hierarchy path for parameters")
    list_parameters_parser.add_argument("--recursive", action="store_true", help="List parameters recursively")
    list_parameters_parser.add_argument("--max-results", type=int, default=50, help="Maximum number of results")
    list_parameters_parser.add_argument("--next-token", help="Token for pagination")

    # Validate Parameter Encryption
    validate_parameter_encryption_parser = ssm_subparsers.add_parser("validate-encryption", help="Validate parameter encryption")
    validate_parameter_encryption_parser.add_argument("--name", required=True, help="Name of the parameter")

    args = parser.parse_args()

    vault = SecureVault(region_name=args.region)

    try:
        if args.command == "secret":
            if args.action == "create":
                tags = []
                if args.tags:
                    for t in args.tags:
                        key, value = t.split("=", 1)
                        tags.append({"Key": key, "Value": value})
                result = vault.create_secret(name=args.name, secret_string=args.string, secret_binary=args.binary, description=args.description, tags=tags, kms_key_id=args.kms_key_id)
                print(json.dumps(result, indent=2))
            elif args.action == "get":
                result = vault.get_secret(secret_id=args.id)
                # Only print SecretString/SecretBinary if it exists, otherwise print metadata
                if "SecretString" in result:
                    print(result["SecretString"])
                elif "SecretBinary" in result:
                    print(result["SecretBinary"])
                else:
                    print(json.dumps(result, indent=2))
            elif args.action == "update":
                result = vault.update_secret(secret_id=args.id, secret_string=args.string, secret_binary=args.binary, description=args.description, kms_key_id=args.kms_key_id)
                print(json.dumps(result, indent=2))
            elif args.action == "delete":
                result = vault.delete_secret(secret_id=args.id, recovery_window_in_days=args.recovery_window, force_delete_without_recovery=args.force)
                print(json.dumps(result, indent=2))
            elif args.action == "rotate":
                rotation_rules = None
                if args.rotation_days:
                    rotation_rules = {"AutomaticallyRotateAfterDays": args.rotation_days}
                result = vault.rotate_secret(secret_id=args.id, rotation_lambda_arn=args.lambda_arn, rotation_rules=rotation_rules)
                print(json.dumps(result, indent=2))
            elif args.action == "describe":
                result = vault.describe_secret(secret_id=args.id)
                print(json.dumps(result, indent=2))
            elif args.action == "validate-encryption":
                result = vault.validate_secret_encryption(secret_id=args.id)
                print(f"Secret encryption status: {result}")
            elif args.action == "list":
                result = vault.list_secrets(max_results=args.max_results, next_token=args.next_token)
                print(json.dumps(result, indent=2))
            elif args.action == "audit-access":
                result = vault.audit_secret_access(secret_id=args.id, look_back_hours=args.look_back_hours)
                print(json.dumps(result, indent=2))

        elif args.command == "parameter":
            if args.action == "put":
                tags = []
                if args.tags:
                    for t in args.tags:
                        key, value = t.split("=", 1)
                        tags.append({"Key": key, "Value": value})
                result = vault.put_parameter(name=args.name, value=args.value, type=args.type, description=args.description, tags=tags, key_id=args.key_id, overwrite=args.overwrite)
                print(json.dumps(result, indent=2))
            elif args.action == "get":
                result = vault.get_parameter(name=args.name, with_decryption=args.decrypt)
                print(json.dumps(result, indent=2))
            elif args.action == "delete":
                result = vault.delete_parameter(name=args.name)
                print(json.dumps(result, indent=2))
            elif args.action == "list":
                result = vault.list_parameters(path=args.path, recursive=args.recursive, max_results=args.max_results, next_token=args.next_token)
                print(json.dumps(result, indent=2))
            elif args.action == "validate-encryption":
                result = vault.validate_parameter_encryption(name=args.name)
                print(f"Parameter encryption status: {result}")

    except ClientError as e:
        logging.error(f"AWS Client Error: {e}")
        print(f"Error: {e}")
    except ValueError as e:
        logging.error(f"Input Error: {e}")
        print(f"Error: {e}")
    except Exception as e:
        logging.error(f"An unexpected error occurred: {e}")
        print(f"Error: {e}")

if __name__ == "__main__":
    main()

