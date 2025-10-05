
# DeployBot

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python)](https://www.python.org/)
[![AWS](https://img.shields.io/badge/AWS-Automation-orange?logo=amazon-aws)](https://aws.amazon.com/)
[![License](https://img.shields.io/badge/License-MIT-green)](https://opensource.org/licenses/MIT)

## Overview

DeployBot is a powerful command-line interface (CLI) tool designed for **one-click deployment automation** and **rollback capabilities** of full-stack applications across various AWS services. It streamlines the continuous deployment process by allowing developers to define their application's infrastructure and deployment steps in a simple YAML configuration file. With DeployBot, you can effortlessly deploy static websites to S3, manage AWS Lambda functions, and orchestrate complex infrastructure using CloudFormation stacks.

## Key Features

*   **Unified Deployment:** Deploy multiple application components (S3 websites, Lambda functions, CloudFormation stacks) with a single command.
*   **Configuration-driven:** Define your entire deployment strategy using a human-readable YAML configuration file.
*   **Rollback Capabilities:** Easily revert to previous stable application states, minimizing downtime and mitigating deployment risks.
*   **AWS Boto3 Integration:** Leverages the official AWS SDK for Python (Boto3) for reliable and secure interaction with AWS services.
*   **Comprehensive Logging:** Provides detailed logs for every deployment and rollback operation, aiding in monitoring and troubleshooting.
*   **Extensible Architecture:** Designed to be easily extended to support additional AWS services and deployment strategies.

## Installation

To use DeployBot, ensure you have Python 3.8+ and `pip` installed. You will also need to configure your AWS credentials.

1.  **Clone the repository (or download the script):**

    ```bash
    git clone https://github.com/your-repo/deploybot.git
    cd deploybot
    ```

2.  **Install dependencies:**

    ```bash
    pip install boto3 pyyaml
    ```

3.  **Configure AWS Credentials:**

    Ensure your AWS credentials are configured. You can do this via environment variables, the AWS credentials file (`~/.aws/credentials`), or an IAM role attached to your EC2 instance or Lambda function. For more details, refer to the [Boto3 documentation on credentials](https://boto3.amazonaws.com/v1/documentation/api/latest/guide/credentials.html).

## Usage Examples

DeployBot uses a single entry point `deploybot.py` with subcommands for different operations.

### 1. Deploying an Application

To deploy an application defined in your `config.yaml`:

```bash
python deploybot.py deploy my-webapp
```

This command will read the `my-webapp` configuration from `config.yaml` and deploy all specified components (e.g., S3 website, Lambda function, CloudFormation stack).

### 2. Rolling Back an Application

To initiate a rollback for a previously deployed application:

```bash
python deploybot.py rollback my-webapp
```

This will attempt to revert the CloudFormation stack to its previous state. Rollback for S3 and Lambda would typically involve re-deploying a previous version or leveraging versioning features manually or through extended configuration.

### 3. Checking Deployment Status

To get the current deployment status of an application's components:

```bash
python deploybot.py status my-webapp
```

This command will output the status of configured S3 buckets, Lambda functions, and CloudFormation stacks.

### 4. Using a Custom Configuration File

If your configuration file is named differently or located elsewhere:

```bash
python deploybot.py --config /path/to/my_custom_config.yaml deploy my-webapp
```

## Command-Line Options

| Option        | Shorthand | Type   | Default       | Description                                    |
| :------------ | :-------- | :----- | :------------ | :--------------------------------------------- |
| `--config`    | `-c`      | `str`  | `config.yaml` | Path to the deployment configuration YAML file. |
| `deploy`      |           |        |               | Subcommand to deploy an application.           |
| `rollback`    |           |        |               | Subcommand to rollback an application.         |
| `status`      |           |        |               | Subcommand to get deployment status.           |
| `app_name`    |           | `str`  |               | Name of the application to operate on.         |

## Example Output

**Successful Deployment:**

```
2023-10-27 10:30:01,123 - INFO - DeployBot initialized for AWS region: us-east-1
2023-10-27 10:30:01,124 - INFO - Configuration loaded from config.yaml
2023-10-27 10:30:01,125 - INFO - Initiating deployment for application: my-webapp
2023-10-27 10:30:01,126 - INFO - Deploying S3 website for my-webapp...
2023-10-27 10:30:02,500 - INFO - Creating S3 bucket 'my-webapp-bucket' if it does not exist.
2023-10-27 10:30:03,100 - INFO - Bucket 'my-webapp-bucket' configured for static website hosting.
2023-10-27 10:30:03,101 - INFO - Uploading files from 'frontend/dist' to S3 bucket 'my-webapp-bucket'.
2023-10-27 10:30:03,500 - INFO - Uploaded index.html
2023-10-27 10:30:03,800 - INFO - Uploaded app.js
2023-10-27 10:30:04,200 - INFO - S3 website deployment for 'my-webapp' successful.
2023-10-27 10:30:04,201 - INFO - Deploying Lambda function for my-webapp...
2023-10-27 10:30:05,000 - INFO - Lambda function 'my-webapp-api' code updated.
2023-10-27 10:30:05,500 - INFO - Lambda function 'my-webapp-api' configuration updated.
2023-10-27 10:30:05,501 - INFO - Lambda function deployment for 'my-webapp' successful.
2023-10-27 10:30:05,502 - INFO - Deploying CloudFormation stack for my-webapp...
2023-10-27 10:30:06,000 - INFO - Updating CloudFormation stack 'my-webapp-stack'.
2023-10-27 10:30:06,100 - INFO - Waiting for stack 'my-webapp-stack' to update...
2023-10-27 10:30:15,000 - INFO - CloudFormation stack 'my-webapp-stack' updated successfully.
2023-10-27 10:30:15,001 - INFO - CloudFormation stack deployment for 'my-webapp' successful.
2023-10-27 10:30:15,002 - INFO - Deployment for application 'my-webapp' completed successfully.
```

**Deployment Status:**

```json
{
  "application": "my-webapp",
  "components": {
    "s3_website": "Deployed",
    "lambda_function": "Active",
    "cloudformation_stack": "UPDATE_COMPLETE"
  }
}
```

## Best Practices

*   **IAM Permissions:** Grant DeployBot (or the IAM role/user executing it) only the minimum necessary permissions to perform its tasks. Follow the principle of least privilege.
*   **Version Control:** Keep your `config.yaml` and application source code under version control (e.g., Git) to track changes and facilitate rollbacks.
*   **Environment-Specific Configurations:** Use separate configuration files or sections within `config.yaml` for different environments (development, staging, production) to prevent accidental deployments.
*   **Testing:** Thoroughly test your deployment configurations in a non-production environment before deploying to production.
*   **Secrets Management:** Avoid hardcoding sensitive information (like API keys or database credentials) in your `config.yaml`. Use AWS Secrets Manager or AWS Systems Manager Parameter Store for secure storage and retrieval.
*   **CloudFormation Templates:** Design your CloudFormation templates to be modular and reusable. Use parameters for dynamic values.

## Troubleshooting

*   **`FileNotFoundError: Configuration file not found`**: Ensure the `config.yaml` file exists in the current directory or specify its path using the `--config` option.
*   **`boto3.exceptions.ClientError`**: This usually indicates an issue with AWS permissions or incorrect resource names. Check your IAM policies and ensure the AWS resources (e.g., S3 bucket names, Lambda function names, CloudFormation stack names) are correct and exist in the specified region.
*   **`yaml.YAMLError`**: Your `config.yaml` file has a syntax error. Use a YAML linter to validate its structure.
*   **Deployment hangs or times out**: For CloudFormation deployments, check the AWS CloudFormation console for detailed event logs to identify the exact resource causing the issue. For Lambda, check CloudWatch logs.
*   **Rollback issues**: Not all services have automatic rollback to a previous state. For S3, consider enabling versioning on your bucket. For Lambda, manage versions and aliases to easily switch between deployments.

If you encounter persistent issues, enable debug logging in your environment (e.g., `export BOTO_LOG_LEVEL=DEBUG`) or review the detailed logs provided by DeployBot for more insights.

