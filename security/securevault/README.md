# SecureVault: AWS Secrets and Parameter Store Management

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white) ![AWS](https://img.shields.io/badge/AWS-CLI-orange?logo=amazon-aws&logoColor=white) ![License](https://img.shields.io/badge/License-MIT-green)

## Overview

**SecureVault** is a comprehensive command-line interface (CLI) tool designed to streamline the management of sensitive data within AWS Secrets Manager and AWS Systems Manager Parameter Store. It provides a unified interface for creating, retrieving, updating, deleting, and auditing secrets and parameters, with a strong focus on security best practices like encryption validation and automatic rotation.

This tool is ideal for developers, DevOps engineers, and system administrators who need to programmatically interact with AWS\'s secure credential storage services, ensuring that sensitive information is handled securely and efficiently.

## Key Features

- **Unified Interface**: Manage both AWS Secrets Manager secrets and AWS Systems Manager Parameters from a single CLI tool.
- **Secret Management**: Create, retrieve, update, and delete secrets with support for string and binary data.
- **Parameter Management**: Put, get, and delete parameters, including `String`, `StringList`, and `SecureString` types.
- **Automatic Rotation**: Configure and initiate automatic secret rotation for Secrets Manager secrets.
- **Encryption Validation**: Verify the encryption status of secrets and parameters, distinguishing between AWS-managed and customer-managed KMS keys.
- **Access Auditing**: Audit recent access events for Secrets Manager secrets using AWS CloudTrail integration.
- **Tagging Support**: Apply and manage tags for better resource organization and cost allocation.
- **Error Handling**: Robust error handling for AWS API calls and input validation.
- **Python Best Practices**: Written in Python with `boto3`, adhering to professional code structure, comprehensive docstrings, and logging.

## Installation

1.  **Prerequisites**:
    *   Python 3.8+ installed.
    *   `pip` (Python package installer).
    *   AWS CLI configured with appropriate credentials and default region. Ensure your AWS credentials have permissions for Secrets Manager, Parameter Store, and CloudTrail actions.

2.  **Clone the repository**:
    ```bash
    git clone https://github.com/your-repo/securevault.git
    cd securevault
    ```
    *(Note: Replace `https://github.com/your-repo/securevault.git` with the actual repository URL if this tool were hosted.)*

3.  **Install dependencies**:
    ```bash
    pip install boto3
    ```

4.  **Make the script executable (optional, but recommended for CLI usage)**:
    ```bash
    chmod +x securevault.py
    ```

## Usage Examples

All commands start with `python securevault.py` or `./securevault.py` (if made executable). You can specify the AWS region using `--region us-east-1` (or your desired region).

### Secrets Manager Examples

#### 1. Create a new secret

```bash
python securevault.py secret create --name my/app/db_password --string "MySuperSecretPassword123!" --description "Database password for my application" --tags Environment=Dev Project=WebApp --kms-key-id alias/aws/secretsmanager
```

#### 2. Retrieve a secret

```bash
python securevault.py secret get --id my/app/db_password
```

#### 3. Update a secret

```bash
python securevault.py secret update --id my/app/db_password --string "NewSuperSecretPassword456#"
```

#### 4. Delete a secret (with 7-day recovery window)

```bash
python securevault.py secret delete --id my/app/db_password --recovery-window 7
```

#### 5. Force delete a secret (USE WITH EXTREME CAUTION)

```bash
python securevault.py secret delete --id my/app/temp_secret --force
```

#### 6. Configure secret rotation

```bash
python securevault.py secret rotate --id my/app/db_password --lambda-arn arn:aws:lambda:us-east-1:123456789012:function:MyRotationFunction --rotation-days 30
```

#### 7. Validate secret encryption

```bash
python securevault.py secret validate-encryption --id my/app/db_password
```

#### 8. List all secrets

```bash
python securevault.py secret list
```

#### 9. Audit secret access (last 48 hours)

```bash
python securevault.py secret audit-access --id my/app/db_password --look-back-hours 48
```

### Parameter Store Examples

#### 1. Put a String parameter

```bash
python securevault.py parameter put --name /config/app/env --value "development" --description "Application environment" --tags Owner=DevOps
```

#### 2. Put a SecureString parameter with a custom KMS key

```bash
python securevault.py parameter put --name /config/app/api_key --value "apiKey123XYZ" --type SecureString --key-id alias/my-custom-kms-key --description "API Key for external service" --overwrite
```

#### 3. Get a String parameter

```bash
python securevault.py parameter get --name /config/app/env
```

#### 4. Get and decrypt a SecureString parameter

```bash
python securevault.py parameter get --name /config/app/api_key --decrypt
```

#### 5. Delete a parameter

```bash
python securevault.py parameter delete --name /config/app/env
```

#### 6. List parameters under a path recursively

```bash
python securevault.py parameter list --path /config/app --recursive
```

#### 7. Validate parameter encryption

```bash
python securevault.py parameter validate-encryption --name /config/app/api_key
```

## Command-Line Options

### Global Options

| Option    | Description                       | Type   | Default     |
| :-------- | :-------------------------------- | :----- | :---------- |
| `--region`| AWS region to operate in (e.g., `us-east-1`) | `str`  | Configured default |

### `secret` (Secrets Manager) Commands

| Action      | Option          | Description                                    | Type    | Required | Default |
| :---------- | :-------------- | :--------------------------------------------- | :------ | :------- | :------ |
| `create`    | `--name`        | Name of the secret                             | `str`   | Yes      |         |
|             | `--string`      | Secret string value                            | `str`   | No       |         |
|             | `--binary`      | Secret binary value (base64 encoded string)    | `str`   | No       |         |
|             | `--description` | Description of the secret                      | `str`   | No       |         |
|             | `--tags`        | Tags for the secret (e.g., `Key=Value`)        | `list`  | No       |         |
|             | `--kms-key-id`  | KMS Key ID or ARN for encryption               | `str`   | No       |         |
| `get`       | `--id`          | ARN or name of the secret                      | `str`   | Yes      |         |
| `update`    | `--id`          | ARN or name of the secret                      | `str`   | Yes      |         |
|             | `--string`      | New secret string value                        | `str`   | No       |         |
|             | `--binary`      | New secret binary value (base64 encoded string)| `str`   | No       |         |
|             | `--description` | New description for the secret                 | `str`   | No       |         |
|             | `--kms-key-id`  | New KMS Key ID or ARN for encryption           | `str`   | No       |         |
| `delete`    | `--id`          | ARN or name of the secret                      | `str`   | Yes      |         |
|             | `--recovery-window`| Recovery window in days (7-30)              | `int`   | No       | `30`    |
|             | `--force`       | Force delete without recovery window           | `flag`  | No       | `False` |
| `rotate`    | `--id`          | ARN or name of the secret                      | `str`   | Yes      |         |
|             | `--lambda-arn`  | ARN of the rotation Lambda function            | `str`   | Yes      |         |
|             | `--rotation-days`| Automatically rotate after specified days     | `int`   | No       |         |
| `describe`  | `--id`          | ARN or name of the secret                      | `str`   | Yes      |         |
| `validate-encryption`| `--id`   | ARN or name of the secret                      | `str`   | Yes      |         |
| `list`      | `--max-results` | Maximum number of results                      | `int`   | No       | `100`   |
|             | `--next-token`  | Token for pagination                           | `str`   | No       |         |
| `audit-access`| `--id`        | ARN or name of the secret                      | `str`   | Yes      |         |
|             | `--look-back-hours`| Hours to look back for events (max 168)     | `int`   | No       | `24`    |

### `parameter` (Parameter Store) Commands

| Action      | Option          | Description                                    | Type    | Required | Default |
| :---------- | :-------------- | :--------------------------------------------- | :------ | :------- | :------ |
| `put`       | `--name`        | Name of the parameter                          | `str`   | Yes      |         |
|             | `--value`       | Value of the parameter                         | `str`   | Yes      |         |
|             | `--type`        | Type of the parameter (`String`, `StringList`, `SecureString`) | `str`   | No       | `String`|
|             | `--description` | Description of the parameter                   | `str`   | No       |         |
|             | `--tags`        | Tags for the parameter (e.g., `Key=Value`)     | `list`  | No       |         |
|             | `--key-id`      | KMS Key ID or ARN for `SecureString` encryption| `str`   | No       |         |
|             | `--overwrite`   | Overwrite existing parameter                   | `flag`  | No       | `False` |
| `get`       | `--name`        | Name of the parameter                          | `str`   | Yes      |         |
|             | `--decrypt`     | Decrypt `SecureString` parameter               | `flag`  | No       | `False` |
| `delete`    | `--name`        | Name of the parameter                          | `str`   | Yes      |         |
| `list`      | `--path`        | Hierarchy path for parameters                  | `str`   | No       | `/`     |
|             | `--recursive`   | List parameters recursively                    | `flag`  | No       | `False` |
|             | `--max-results` | Maximum number of results                      | `int`   | No       | `50`    |
|             | `--next-token`  | Token for pagination                           | `str`   | No       |         |
| `validate-encryption`| `--name` | Name of the parameter                          | `str`   | Yes      |         |

## Example Output

```json
# Example output for creating a secret
{
  "ARN": "arn:aws:secretsmanager:us-east-1:123456789012:secret:my/app/db_password-xxxxxx",
  "Name": "my/app/db_password",
  "VersionId": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
  "ResponseMetadata": {
    "RequestId": "...",
    "HTTPStatusCode": 200,
    "HTTPHeaders": {
      "x-amzn-requestid": "...",
      "content-type": "application/x-amz-json-1.1",
      "content-length": "...",
      "date": "..."
    },
    "RetryAttempts": 0
  }
}

# Example output for getting a secret string
MySuperSecretPassword123!

# Example output for validating secret encryption
Secret encryption status: CUSTOMER_MANAGED

# Example output for getting a parameter
{
  "Name": "/config/app/env",
  "Type": "String",
  "Value": "development",
  "Version": 1,
  "LastModifiedDate": "2023-10-27T10:00:00.000Z",
  "ARN": "arn:aws:ssm:us-east-1:123456789012:parameter/config/app/env",
  "DataType": "text"
}

# Example output for validating parameter encryption
Parameter encryption status: CUSTOMER_MANAGED

# Example output for auditing secret access
[
  {
    "EventId": "...",
    "EventName": "GetSecretValue",
    "EventTime": "2023-10-27T09:30:00Z",
    "EventSource": "secretsmanager.amazonaws.com",
    "Username": "IAMUser/johndoe",
    "Resources": [
      {
        "ResourceType": "AWS::SecretsManager::Secret",
        "ResourceName": "my/app/db_password"
      }
    ],
    "CloudTrailEvent": "{...full CloudTrail event JSON...}"
  }
]
```

## Best Practices

*   **Least Privilege**: Ensure the AWS credentials used with SecureVault have only the necessary permissions for Secrets Manager, Parameter Store, and CloudTrail actions.
*   **KMS Key Management**: For `SecureString` parameters and Secrets Manager secrets, always prefer using customer-managed KMS keys (CMKs) for enhanced control and auditing over encryption.
*   **Secret Rotation**: Implement automatic secret rotation for all Secrets Manager secrets to minimize the impact of compromised credentials. Ensure your rotation Lambda function is robust and well-tested.
*   **Parameter Hierarchy**: Organize your parameters in a logical hierarchy (e.g., `/project/environment/application/setting`) for easier management and access control.
*   **Auditing**: Regularly review CloudTrail logs for access patterns to your secrets and parameters to detect any unauthorized access attempts.
*   **Version Control**: Keep your `securevault.py` script under version control to track changes and facilitate collaboration.

## Troubleshooting

*   **`ClientError` - AccessDeniedException**: This typically means your AWS credentials lack the necessary permissions. Review your IAM policies for Secrets Manager, Parameter Store, and CloudTrail. Ensure actions like `secretsmanager:GetSecretValue`, `ssm:GetParameter`, `cloudtrail:LookupEvents` are allowed.
*   **`ValueError: Cannot specify both secret_string and secret_binary`**: When creating or updating a secret, you must provide either `--string` or `--binary`, but not both.
*   **`ParameterNotFound`**: The specified parameter name does not exist in Parameter Store. Double-check the name and path.
*   **SecretNotFound**: The specified secret ID does not exist in Secrets Manager. Double-check the ID or ARN.
*   **`KMSInvalidStateException`**: Occurs if the specified KMS key is disabled or pending deletion. Verify the status of your KMS key.
*   **CloudTrail Audit Not Showing Events**: Ensure CloudTrail is enabled in your AWS account and configured to log management events. It might take a few minutes for events to appear in CloudTrail logs.
*   **Incorrect Tag Format**: Tags should be provided as `Key=Value`. For multiple tags, separate them with spaces (e.g., `--tags Key1=Value1 Key2=Value2`).

If you encounter persistent issues, enable debug logging for `boto3` to get more detailed information about the API calls and responses.
