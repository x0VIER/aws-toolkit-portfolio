# AWS Blueprint Library

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?style=for-the-badge&logo=python)
![AWS](https://img.shields.io/badge/AWS-Cloud-orange?style=for-the-badge&logo=amazon-aws)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

## Overview

The **AWS Blueprint Library** is a command-line interface (CLI) tool designed to streamline the management and deployment of AWS CloudFormation and Terraform blueprints. It provides a unified interface to list available infrastructure blueprints, deploy them to your AWS accounts, and manage their lifecycle, promoting infrastructure-as-code (IaC) best practices.

This tool aims to simplify the process of provisioning common AWS patterns, enabling developers and operations teams to quickly and consistently deploy pre-defined infrastructure components.

## Key Features

- **Unified Blueprint Management**: Easily list and organize both CloudFormation and Terraform blueprints from a central directory.
- **CloudFormation Deployment**: Deploy CloudFormation templates with support for parameters, capabilities, and S3 template uploads for larger templates.
- **Terraform Deployment**: Apply Terraform configurations, including support for variable files and auto-approval.
- **Lifecycle Management**: Destroy deployed CloudFormation stacks and Terraform-managed resources directly from the CLI.
- **Error Handling**: Robust error handling for AWS API calls and Terraform/CloudFormation operations.
- **Extensible**: Designed to be easily extended with new blueprint types or deployment strategies.



## Installation

1.  **Prerequisites**:
    *   Python 3.8 or higher.
    *   `pip` (Python package installer).
    *   AWS CLI configured with appropriate credentials and permissions.
    *   Terraform (if you plan to deploy Terraform blueprints) installed and available in your PATH.

2.  **Clone the Repository**:

    ```bash
    git clone https://github.com/your-repo/aws-blueprint-library.git
    cd aws-blueprint-library
    ```

3.  **Install Python Dependencies**:

    ```bash
    pip install boto3
    ```

4.  **Prepare Blueprints Directory**:

    Create a `blueprints` directory in the root of the project. This directory will house your CloudFormation (`.yaml`, `.json`) and Terraform (`.tf`) blueprint definitions.

    ```bash
    mkdir blueprints
    # Example: Add a CloudFormation template for an S3 bucket
    # blueprints/s3-bucket/template.yaml
    # Example: Add a Terraform configuration for a VPC
    # blueprints/vpc/main.tf
    ```

    **Example CloudFormation Blueprint (`blueprints/s3-bucket/template.yaml`):**

    ```yaml
    AWSTemplateFormatVersion: '2010-09-09'
    Description: A simple S3 bucket
    Resources:
      MyS3Bucket:
        Type: AWS::S3::Bucket
        Properties:
          BucketName: !Sub "my-unique-bucket-${AWS::AccountId}-${AWS::Region}"
    Outputs:
      BucketName: 
        Description: Name of the S3 bucket
        Value: !Ref MyS3Bucket
    ```

    **Example Terraform Blueprint (`blueprints/vpc/main.tf`):**

    ```terraform
    resource "aws_vpc" "main" {
      cidr_block = "10.0.0.0/16"
      enable_dns_hostnames = true
      tags = {
        Name = "${var.project_name}-vpc"
      }
    }

    variable "project_name" {
      description = "Name of the project"
      type        = string
      default     = "blueprint-example"
    }

    output "vpc_id" {
      value = aws_vpc.main.id
    }
    ```



## Usage

### List Blueprints

To see all available blueprints in your configured `blueprints` directory:

```bash
python3 blueprint_library.py list
```

Example Output:
```
Searching for blueprints in: /home/ubuntu/blueprints

Available Blueprints:
  - s3-bucket
  - vpc
```

### Deploy CloudFormation Blueprint

To deploy a CloudFormation blueprint, specify the blueprint name and a desired stack name. You can also pass parameters and capabilities.

```bash
python3 blueprint_library.py deploy-cf s3-bucket my-s3-stack --parameters BucketName=my-unique-app-bucket --capabilities CAPABILITY_IAM
```

### Destroy CloudFormation Stack

To destroy an existing CloudFormation stack:

```bash
python3 blueprint_library.py destroy-cf my-s3-stack
```

### Deploy Terraform Blueprint

To deploy a Terraform blueprint, specify the blueprint name. You can optionally provide a `.tfvars` file and use `--auto-approve`.

```bash
python3 blueprint_library.py deploy-tf vpc --var-file blueprints/vpc/dev.tfvars --auto-approve
```

Example `dev.tfvars`:
```
project_name = "dev-project"
```

### Destroy Terraform Blueprint

To destroy resources managed by a Terraform blueprint:

```bash
python3 blueprint_library.py destroy-tf vpc --var-file blueprints/vpc/dev.tfvars --auto-approve
```



## Command-Line Options

| Command           | Subcommand       | Arguments                               | Description                                                                 |
|-------------------|------------------|-----------------------------------------|-----------------------------------------------------------------------------|
| `list`            | -                | -                                       | Lists all available blueprints in the `blueprints` directory.               |
| `deploy-cf`       | -                | `blueprint_name`, `stack_name`          | Deploys a CloudFormation blueprint.                                         |
|                   | `--parameters`   | `KEY=VALUE` (multiple)                  | Specifies parameters for the CloudFormation stack.                          |
|                   | `--capabilities` | `CAPABILITY` (multiple)                 | Sets capabilities for the CloudFormation stack (e.g., `CAPABILITY_IAM`).    |
|                   | `--s3-bucket`    | `bucket-name`                           | Uploads the template to S3 before deployment (for large templates).         |
| `deploy-tf`       | -                | `blueprint_name`                        | Deploys a Terraform blueprint.                                              |
|                   | `--var-file`     | `path/to/file.tfvars`                   | Specifies a Terraform variable definition file.                             |
|                   | `--auto-approve` | -                                       | Automatically approves Terraform changes.                                   |
| `destroy-cf`      | -                | `stack_name`                            | Destroys a CloudFormation stack.                                            |
| `destroy-tf`      | -                | `blueprint_name`                        | Destroys resources managed by a Terraform blueprint.                        |
|                   | `--var-file`     | `path/to/file.tfvars`                   | Specifies a Terraform variable definition file for the destroy operation.   |
|                   | `--auto-approve` | -                                       | Automatically approves Terraform destroy operations.                        |

## Best Practices

*   **Organize Blueprints**: Keep your blueprints in a well-structured directory. Each blueprint should have its own subdirectory within the `blueprints` directory.
*   **Parameterize Templates**: Use parameters in your CloudFormation templates and variables in your Terraform configurations to make your blueprints reusable across different environments.
*   **Use a Backend for Terraform**: For production use, configure a remote backend for Terraform to securely store state files.
*   **IAM Permissions**: Ensure the AWS credentials used by the tool have the necessary IAM permissions to create, update, and delete the resources defined in your blueprints.
*   **Review Changes**: Before applying changes, especially in production, review the execution plan generated by CloudFormation (change sets) or Terraform (`terraform plan`).

## Contributing

Contributions are welcome! Please feel free to submit a pull request with any improvements or new features.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

