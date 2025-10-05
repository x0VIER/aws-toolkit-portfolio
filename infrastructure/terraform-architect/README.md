
# Terraform Architect

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python)](https://www.python.org/)
[![AWS](https://img.shields.io/badge/AWS-CDK-orange?logo=amazon-aws)](https://aws.amazon.com/)
[![License](https://img.shields.io/badge/License-MIT-green)](https://opensource.org/licenses/MIT)

## Overview

`Terraform Architect` is a powerful command-line interface (CLI) tool designed to streamline the generation of production-ready Terraform templates for common AWS architectures. It integrates best practices, modular design, and robust error handling to help developers and DevOps engineers quickly provision AWS infrastructure as code. This tool aims to reduce boilerplate code and enforce consistency across projects, enabling faster and more reliable deployments.

## Key Features

*   **Architecture Selection:** Choose from predefined common AWS architectures, such as a 2-tier web application or a basic VPC setup.
*   **Parameterization:** Customize generated resources through intuitive command-line arguments, allowing for flexible configurations (e.g., instance types, database names, CIDR blocks).
*   **Modular Output:** Generates Terraform code organized into reusable modules (e.g., VPC, EC2 Auto Scaling Group, RDS), promoting maintainability and scalability.
*   **Best Practices Integration:** Automatically incorporates AWS and Terraform best practices, including resource tagging, consistent naming conventions, and basic security configurations.
*   **Boto3 AWS SDK Integration:** Utilizes the Boto3 SDK for potential AWS API interactions, ensuring compatibility and leveraging AWS service capabilities.
*   **Error Handling and Validation:** Implements comprehensive input validation and error handling to provide a smooth and reliable user experience.
*   **Comprehensive Documentation:** Produces well-commented Terraform code and a detailed `README.md` for each generated project, facilitating understanding and future modifications.

## Installation

To use `Terraform Architect`, ensure you have Python 3.8+ and `pip` installed. You will also need to configure your AWS credentials, as `boto3` relies on them for verification.

1.  **Clone the repository:**

    ```bash
    git clone https://github.com/your-repo/terraform-architect.git
    cd terraform-architect
    ```

2.  **Install dependencies:**

    ```bash
    pip install boto3
    ```

3.  **Configure AWS Credentials:**

    Ensure your AWS credentials are set up. You can do this via environment variables, `~/.aws/credentials` file, or an IAM role if running on an EC2 instance. For more details, refer to the [Boto3 documentation](https://boto3.amazonaws.com/v1/documentation/api/latest/guide/credentials.html).

## Usage Examples

### 1. Generate a 2-Tier Web Application Architecture

This command creates a project named `my-web-app` with a VPC, public and private subnets, an EC2 Auto Scaling Group for web servers, and an RDS database.

```bash
python3 terraform_architect.py \
  --project-name my-web-app \
  --region us-east-1 \
  2-tier-web-app \
  --vpc-cidr 10.0.0.0/16 \
  --public-subnet-cidrs 10.0.1.0/24 10.0.2.0/24 \
  --private-subnet-cidrs 10.0.101.0/24 10.0.102.0/24 \
  --instance-type t3.medium \
  --ami-id ami-0abcdef1234567890 \
  --db-instance-type db.t3.small \
  --db-name webappdb \
  --db-username admin \
  --db-password YourSecurePassword123
```

**Note:** Replace `ami-0abcdef1234567890` with a valid AMI ID for your chosen region and `YourSecurePassword123` with a strong password.

After generation, navigate into the `my-web-app` directory and initialize Terraform:

```bash
cd my-web-app
terraform init
terraform plan
terraform apply
```

### 2. Generate a Basic VPC with Public and Private Subnets

This command creates a project named `my-basic-vpc` with a VPC, internet gateway, NAT gateways, and associated route tables.

```bash
python3 terraform_architect.py \
  --project-name my-basic-vpc \
  --region us-west-2 \
  basic-vpc \
  --vpc-cidr 172.16.0.0/16 \
  --public-subnet-cidrs 172.16.1.0/24 172.16.2.0/24 \
  --private-subnet-cidrs 172.16.101.0/24 172.16.102.0/24
```

After generation, navigate into the `my-basic-vpc` directory and initialize Terraform:

```bash
cd my-basic-vpc
terraform init
terraform plan
terraform apply
```

## Command-Line Options

The `terraform_architect.py` script uses `argparse` to handle command-line arguments. Below is a table detailing the available options.

| Argument                 | Description                                                                 | Type          | Default Value           | Required | Architecture(s) |
| :----------------------- | :-------------------------------------------------------------------------- | :------------ | :---------------------- | :------- | :-------------- |
| `--project-name`         | Name of the Terraform project (e.g., `my-web-app`)                          | `string`      | `None`                  | Yes      | All             |
| `--region`               | AWS region to deploy resources (e.g., `us-east-1`)                          | `string`      | `us-east-1`             | No       | All             |
| `2-tier-web-app`         | Subcommand to generate a 2-tier web application architecture                | `subcommand`  | `N/A`                   | No       | 2-tier-web-app  |
| `--vpc-cidr`             | CIDR block for the VPC                                                      | `string`      | `10.0.0.0/16`           | No       | 2-tier-web-app, Basic VPC |
| `--public-subnet-cidrs`  | Space-separated list of CIDR blocks for public subnets                      | `list(string)`| `['10.0.1.0/24', '10.0.2.0/24']` | No       | 2-tier-web-app, Basic VPC |
| `--private-subnet-cidrs` | Space-separated list of CIDR blocks for private subnets                     | `list(string)`| `['10.0.101.0/24', '10.0.102.0/24']` | No       | 2-tier-web-app, Basic VPC |
| `--instance-type`        | EC2 instance type for web servers (e.g., `t3.medium`)                       | `string`      | `t2.micro`              | No       | 2-tier-web-app  |
| `--ami-id`               | AMI ID for the EC2 instances                                                | `string`      | `None`                  | Yes      | 2-tier-web-app  |
| `--db-instance-type`     | RDS instance type (e.g., `db.t3.small`)                                     | `string`      | `db.t3.micro`           | No       | 2-tier-web-app  |
| `--db-name`              | Name of the database                                                        | `string`      | `mydb`                  | No       | 2-tier-web-app  |
| `--db-username`          | Username for the database                                                   | `string`      | `admin`                 | No       | 2-tier-web-app  |
| `--db-password`          | Password for the database                                                   | `string`      | `None`                  | Yes      | 2-tier-web-app  |
| `basic-vpc`              | Subcommand to generate a basic VPC architecture                             | `subcommand`  | `N/A`                   | No       | Basic VPC       |

## Example Output

When you run the `terraform_architect.py` script, it will create a new directory with the specified project name. Inside, you will find the main Terraform configuration files and a `modules` directory containing modularized Terraform code.

```
my-web-app/
├── main.tf
├── variables.tf
├── outputs.tf
└── modules/
    ├── vpc/
    │   ├── main.tf
    │   └── variables.tf
    ├── ec2_asg/
    │   ├── main.tf
    │   └── variables.tf
    └── rds/
        ├── main.tf
        └── variables.tf
```

**`my-web-app/main.tf` (snippet):**

```terraform
terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = "us-east-1"
}

module "vpc" {
  source = "./modules/vpc"

  project_name         = var.project_name
  vpc_cidr_block       = var.vpc_cidr_block
  public_subnet_cidrs  = var.public_subnet_cidrs
  private_subnet_cidrs = var.private_subnet_cidrs
}

# ... (other resources and modules)
```

## Best Practices

`Terraform Architect` is built with the following best practices in mind:

*   **Modularity:** Infrastructure components are broken down into reusable Terraform modules, promoting a DRY (Don't Repeat Yourself) principle and simplifying management of complex environments.
*   **Variable-Driven Configuration:** Extensive use of Terraform variables allows for easy customization and parameterization of your infrastructure, making templates flexible and adaptable.
*   **Clear Outputs:** Modules and the root configuration define clear outputs, making it easy to retrieve important resource attributes for cross-module referencing or external use.
*   **Resource Tagging:** All generated AWS resources include sensible default tags (e.g., `Name`, `Environment`, `Project`) to improve resource organization, cost allocation, and operational visibility.
*   **Security Group Best Practices:** Security groups are configured with least-privilege access where possible, ensuring that only necessary traffic is allowed.
*   **Idempotency:** The generated Terraform code is inherently idempotent, meaning applying the configuration multiple times will result in the same infrastructure state without unintended side effects.
*   **Version Control Friendly:** The generated project structure is designed to be easily managed with Git, facilitating collaboration and change tracking.

## License

This project is licensed under the MIT License - see the [LICENSE](https://opensource.org/licenses/MIT) file for details.

