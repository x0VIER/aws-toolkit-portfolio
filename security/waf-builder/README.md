# WAFBuilder: Automated AWS WAF Deployment and Configuration

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white) ![AWS](https://img.shields.io/badge/AWS-WAFv2-orange?logo=amazon-aws&logoColor=white) ![License](https://img.shields.io/badge/License-MIT-green)

## Overview

WAFBuilder is a command-line interface (CLI) tool designed to streamline the deployment and management of AWS WAF (Web Application Firewall) Web ACLs. It provides a robust and automated way to configure WAF rules, offering protection against common web exploits and vulnerabilities, including those outlined in the OWASP Top 10. With WAFBuilder, security teams and developers can easily define, deploy, update, and delete WAF configurations, ensuring consistent application security across their AWS environments.

## Key Features

*   **Automated Deployment:** Quickly deploy new AWS WAF Web ACLs with predefined rule sets.
*   **Configuration Management:** Update existing Web ACLs with new rules or modify current configurations.
*   **Rule Set Flexibility:** Define custom rules using AWS WAFv2 syntax, supporting managed rule groups, IP sets, and custom rules.
*   **OWASP Top 10 Protection:** Facilitates the implementation of rules to mitigate risks identified in the OWASP Top 10.
*   **CLI-driven:** Easy integration into CI/CD pipelines and automation workflows.
*   **Error Handling:** Robust error handling and validation for reliable operations.
*   **Tagging Support:** Apply AWS resource tags to Web ACLs for better organization and cost allocation.

## Installation

### Prerequisites

*   **Python 3.8+**: Ensure Python is installed on your system.
*   **AWS CLI Configured**: WAFBuilder uses your AWS CLI configuration for credentials and region. Make sure you have `aws configure` set up or appropriate environment variables (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_DEFAULT_REGION`) defined.

### Steps

1.  **Clone the repository:**

    ```bash
    git clone https://github.com/your-repo/wafbuilder.git
    cd wafbuilder
    ```

2.  **Install dependencies:**

    ```bash
    pip install boto3
    ```

## Usage Examples

WAFBuilder supports `deploy`, `update`, `delete`, and `list` commands. All commands require `--region` and optionally `--profile` and `--scope`.

### 1. Deploy a New Web ACL

To deploy a new Web ACL named `MyWebAppACL` with a default action of `BLOCK` and rules defined in `rules.json`:

```bash
python wafbuilder.py deploy \
  --region us-east-1 \
  --name MyWebAppACL \
  --description "WAF for My Web Application" \
  --default-action BLOCK \
  --rules-file examples/rules.json \
  --tags '[{"Key": "Project", "Value": "WebApp"}, {"Key": "Environment", "Value": "Production"}]'
```

### 2. Update an Existing Web ACL

To update `MyWebAppACL` with a new description and updated rules from `updated_rules.json`:

```bash
python wafbuilder.py update \
  --region us-east-1 \
  --name MyWebAppACL \
  --description "Updated WAF for My Web Application with new rules" \
  --default-action BLOCK \
  --rules-file examples/updated_rules.json
```

### 3. Delete a Web ACL

To delete the `MyWebAppACL`:

```bash
python wafbuilder.py delete \
  --region us-east-1 \
  --name MyWebAppACL
```

### 4. List Web ACLs

To list all Web ACLs in `us-east-1`:

```bash
python wafbuilder.py list \
  --region us-east-1
```

To list CloudFront-scoped Web ACLs:

```bash
python wafbuilder.py list \
  --region us-east-1 \
  --scope CLOUDFRONT
```

## Command-Line Options

| Option            | Description                                                                 | Required | Default      | Commands Affected |
| :---------------- | :-------------------------------------------------------------------------- | :------- | :----------- | :---------------- |
| `--region`        | AWS region (e.g., `us-east-1`).                                             | Yes      | None         | All               |
| `--profile`       | AWS CLI profile to use.                                                     | No       | Default AWS  | All               |
| `--scope`         | Scope of the Web ACL (`CLOUDFRONT` or `REGIONAL`).                          | No       | `REGIONAL`   | All               |
| `--name`          | Name of the Web ACL.                                                        | Yes      | None         | `deploy`, `update`, `delete` |
| `--description`   | Description for the Web ACL.                                                | Yes      | None         | `deploy`, `update` |
| `--default-action`| Default action for the Web ACL (`ALLOW` or `BLOCK`).                        | Yes      | None         | `deploy`, `update` |
| `--rules-file`    | Path to a JSON file containing WAF rules definitions.                       | Yes      | None         | `deploy`, `update` |
| `--tags`          | JSON string or path to a JSON file for resource tags.                       | No       | None         | `deploy`, `update` |
| `--limit`         | Maximum number of Web ACLs to return (for `list` command).                  | No       | `100`        | `list`            |

## Example Output

### Successful Deployment

```
INFO: Successfully deployed Web ACL 'MyWebAppACL'. ARN: arn:aws:wafv2:us-east-1:123456789012:regional/webacl/MyWebAppACL/a1b2c3d4-e5f6-7890-1234-567890abcdef
```

### Listing Web ACLs

```
INFO: Listing Web ACLs with scope 'REGIONAL'...
INFO:   Name: MyWebAppACL, ARN: arn:aws:wafv2:us-east-1:123456789012:regional/webacl/MyWebAppACL/a1b2c3d4-e5f6-7890-1234-567890abcdef
INFO:   Name: AnotherWAF, ARN: arn:aws:wafv2:us-east-1:123456789012:regional/webacl/AnotherWAF/f0e9d8c7-b6a5-4321-fedc-ba9876543210
```

### Error Example

```
ERROR: WAFBuilder Error: Web ACL 'MyWebAppACL' already exists. Use 'update' command instead.
```

## Best Practices

*   **Version Control:** Always keep your `rules.json` and `tags.json` files under version control.
*   **Least Privilege:** Ensure the AWS credentials used by WAFBuilder have only the necessary permissions to manage WAF resources.
*   **Testing:** Test your WAF rule changes in a non-production environment before deploying to production.
*   **Monitoring:** Enable CloudWatch metrics and logging for your Web ACLs to monitor their effectiveness and identify potential issues.
*   **Managed Rule Groups:** Leverage AWS Managed Rule Groups for common threats (e.g., AWSManagedRulesCommonRuleSet, AWSManagedRulesSQLiRuleSet) to reduce management overhead.

## Troubleshooting

*   **`WAFBuilderError: Web ACL '...' already exists.`**: If you encounter this error during `deploy`, it means a Web ACL with the specified name already exists. Use the `update` command to modify it, or choose a different name.
*   **`WAFBuilderError: Web ACL '...' not found.`**: If you encounter this error during `update` or `delete`, ensure the Web ACL name and scope are correct.
*   **`AWS Client Error: An error occurred (WAFNonexistentItemException) when calling the GetWebACL operation: AWS WAF does not have a Web ACL with the ID ...`**: This typically means the Web ACL was deleted or the ID is incorrect. Verify the Web ACL's existence and name.
*   **`Error decoding JSON from ...`**: Ensure your `rules.json` or `tags.json` files are valid JSON format.
*   **Permissions Issues**: If you receive `AccessDeniedException` or similar errors, check your IAM policies to ensure the user/role has permissions for `wafv2:CreateWebACL`, `wafv2:UpdateWebACL`, `wafv2:DeleteWebACL`, `wafv2:ListWebACLs`, `wafv2:GetWebACL`, etc.

## License

This project is licensed under the MIT License - see the `LICENSE` file for details. (Note: A `LICENSE` file is not provided in this example, but should be included in a real project.)

