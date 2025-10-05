> # LoadBalancer Pro - Dynamic Application Load Balancer Configuration Manager

![Python](https://img.shields.io/badge/python-3.7%2B-blue.svg) ![AWS](https://img.shields.io/badge/AWS-Boto3-orange.svg) ![License](https://img.shields.io/badge/License-MIT-yellow.svg)

## Overview

**LoadBalancer Pro** is a comprehensive, production-ready command-line interface (CLI) tool designed to simplify and automate the management of AWS Application Load Balancers (ALBs). This tool provides a rich set of features for handling the entire lifecycle of ALBs, their listeners, target groups, and associated SSL/TLS certificates. By leveraging the AWS Boto3 SDK, LoadBalancer Pro offers a powerful and scriptable alternative to the AWS Management Console, enabling developers and DevOps engineers to manage complex load balancing configurations with ease and precision.

## Key Features

LoadBalancer Pro offers a wide range of functionalities to streamline your AWS load balancing workflow:

-   **Application Load Balancer (ALB) Management:** Full lifecycle support for ALBs, including creation, modification of subnets and security groups, deletion, and detailed descriptions.
-   **Listener Configuration:** Easily create, update, and delete listeners for your ALBs. Supports both HTTP and HTTPS protocols, with options for SSL policy and certificate configuration.
-   **Target Group Automation:** Automate the creation, modification of health checks, and deletion of target groups. Register and deregister targets (such as EC2 instances) on the fly.
-   **SSL/TLS Certificate Management:** Upload, list, and delete server certificates directly to AWS Identity and Access Management (IAM) for use with your HTTPS listeners.
-   **Intuitive Command-Line Interface:** A user-friendly CLI built with `argparse` provides a structured and easy-to-use command system with clear and consistent syntax.
-   **Robust Error Handling:** Comprehensive error handling for AWS API calls and input validation ensures reliable and predictable behavior.

## Installation

To get started with LoadBalancer Pro, you will need Python 3.7+ and the AWS CLI configured with your credentials. Follow these steps to install the tool:

1.  **Clone the Repository:**

    ```bash
    git clone https://github.com/your-username/loadbalancer-pro.git
    cd loadbalancer-pro
    ```

2.  **Install Dependencies:**

    The only external dependency is `boto3`. You can install it using pip:

    ```bash
    pip install boto3
    ```

3.  **Make the Script Executable:**

    ```bash
    chmod +x loadbalancer_pro.py
    ```

## Usage Examples

Here are some examples of how to use LoadBalancer Pro to perform common tasks.

### Example 1: Create an Application Load Balancer

This command creates a new internet-facing ALB with the specified subnets and security groups.

```bash
./loadbalancer_pro.py --region us-west-2 alb create \
  --name my-app-lb \
  --subnets subnet-0123456789abcdef0 subnet-fedcba9876543210f \
  --security-groups sg-0abcdef1234567890
```

### Example 2: Create an HTTPS Listener

This command creates an HTTPS listener on port 443 for an existing ALB, forwarding traffic to a target group and using an existing SSL certificate.

```bash
./loadbalancer_pro.py --region us-west-2 listener create \
  --alb-arn "arn:aws:elasticloadbalancing:us-west-2:123456789012:loadbalancer/app/my-app-lb/50dc6c495c0c9188" \
  --port 443 \
  --protocol HTTPS \
  --default-actions '[{"Type": "forward", "TargetGroupArn": "arn:aws:elasticloadbalancing:us-west-2:123456789012:targetgroup/my-targets/73e2d6bc24d8a067"}]' \
  --certificates '[{"CertificateArn": "arn:aws:iam::123456789012:server-certificate/my-ssl-cert"}]'
```

### Example 3: Create a Target Group

This command creates a new target group for routing traffic to targets on port 80 within a specified VPC.

```bash
./loadbalancer_pro.py --region us-west-2 target-group create \
  --name my-app-targets \
  --protocol HTTP \
  --port 80 \
  --vpc-id vpc-0a1b2c3d4e5f67890
```

### Example 4: Register Targets with a Target Group

This command registers two EC2 instances with a target group.

```bash
./loadbalancer_pro.py --region us-west-2 target-group register-targets \
  --target-group-arn "arn:aws:elasticloadbalancing:us-west-2:123456789012:targetgroup/my-app-targets/d61d9cb1b5f42a99" \
  --targets '[{"Id": "i-0123456789abcdef0"}, {"Id": "i-fedcba9876543210f"}]'
```

### Example 5: Upload an SSL Certificate

This command uploads a new SSL certificate and its private key to IAM.

```bash
./loadbalancer_pro.py --region us-west-2 ssl upload \
  --name my-new-ssl-cert \
  --certificate-body path/to/cert.pem \
  --private-key path/to/private-key.pem
```

### Example 6: Describe Application Load Balancers

This command retrieves details for a specific ALB by name.

```bash
./loadbalancer_pro.py --region us-west-2 alb describe --names my-app-lb
```

## Command-Line Options

The following table provides a summary of the available commands and their options.

| Command        | Action             | Argument                | Description                                         | Required |
|----------------|--------------------|-------------------------|-----------------------------------------------------|----------|
| `alb`          | `create`           | `--name`                | Name of the ALB                                     | Yes      |
|                |                    | `--subnets`             | List of subnet IDs                                  | Yes      |
|                |                    | `--security-groups`     | List of security group IDs                          | Yes      |
|                | `update`           | `--alb-arn`             | ARN of the ALB to update                            | Yes      |
|                |                    | `--subnets`             | New list of subnet IDs                              | No       |
|                |                    | `--security-groups`     | New list of security group IDs                      | No       |
|                | `delete`           | `--alb-arn`             | ARN of the ALB to delete                            | Yes      |
|                | `describe`         | `--names` / `--alb-arns`| List of ALB names or ARNs to describe               | No       |
| `listener`     | `create`           | `--alb-arn`             | ARN of the parent ALB                               | Yes      |
|                |                    | `--port`, `--protocol`  | Port and protocol for the listener                  | Yes      |
|                |                    | `--default-actions`     | JSON string of default actions                      | Yes      |
|                | `update`           | `--listener-arn`        | ARN of the listener to update                       | Yes      |
|                | `delete`           | `--listener-arn`        | ARN of the listener to delete                       | Yes      |
|                | `describe`         | `--alb-arn` / `--listener-arns` | ARN of the ALB or list of listener ARNs to describe | No       |
| `target-group` | `create`           | `--name`, `--protocol`, `--port`, `--vpc-id` | Configuration for the new target group | Yes      |
|                | `update`           | `--target-group-arn`    | ARN of the target group to update                   | Yes      |
|                | `delete`           | `--target-group-arn`    | ARN of the target group to delete                   | Yes      |
|                | `describe`         | `--names` / `--target-group-arns` | List of target group names or ARNs to describe | No       |
|                | `register-targets` | `--target-group-arn`    | ARN of the target group                             | Yes      |
|                |                    | `--targets`             | JSON string of targets to register                  | Yes      |
|                | `deregister-targets`| `--target-group-arn`    | ARN of the target group                             | Yes      |
|                |                    | `--targets`             | JSON string of targets to deregister                | Yes      |
| `ssl`          | `upload`           | `--name`                | Friendly name for the certificate                   | Yes      |
|                |                    | `--certificate-body`    | Path to the certificate file                        | Yes      |
|                |                    | `--private-key`         | Path to the private key file                        | Yes      |
|                | `list`             | `--path-prefix`         | Path prefix for filtering certificates              | No       |
|                | `delete`           | `--name`                | Name of the certificate to delete                   | Yes      |

## Example Output

Below is a sample JSON output from the `alb describe` command:

```json
[
  {
    "LoadBalancerArn": "arn:aws:elasticloadbalancing:us-west-2:123456789012:loadbalancer/app/my-app-lb/50dc6c495c0c9188",
    "DNSName": "my-app-lb-1234567890.us-west-2.elb.amazonaws.com",
    "CanonicalHostedZoneId": "Z1H1FL5HABSF5",
    "CreatedTime": "2025-10-26T10:00:00Z",
    "LoadBalancerName": "my-app-lb",
    "Scheme": "internet-facing",
    "VpcId": "vpc-0a1b2c3d4e5f67890",
    "State": {
      "Code": "active"
    },
    "Type": "application",
    "AvailabilityZones": [
      {
        "ZoneName": "us-west-2a",
        "SubnetId": "subnet-0123456789abcdef0"
      },
      {
        "ZoneName": "us-west-2b",
        "SubnetId": "subnet-fedcba9876543210f"
      }
    ],
    "SecurityGroups": [
      "sg-0abcdef1234567890"
    ],
    "IpAddressType": "ipv4"
  }
]
```

## Best Practices

-   **IAM Permissions:** Ensure that the IAM user or role executing the script has the necessary permissions for `elasticloadbalancing:*` and `iam:UploadServerCertificate`, `iam:ListServerCertificates`, `iam:DeleteServerCertificate`.
-   **JSON Input:** When providing JSON arguments like `--default-actions` or `--targets`, ensure the JSON string is well-formed and properly escaped for your shell.
-   **Idempotency:** Be mindful that `create` operations are not idempotent. Running the same `create` command twice will result in an error on the second attempt.

## License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

