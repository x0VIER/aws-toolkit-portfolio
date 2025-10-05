# TransitLink: Multi-VPC & Multi-Account Network Interconnect Manager

[![Python](https://img.shields.io/badge/Python-3.x-blue.svg)](https://www.python.org/)
[![AWS](https://img.shields.io/badge/AWS-CLI-orange.svg)](https://aws.amazon.com/cli/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)

## Overview

TransitLink is a powerful command-line interface (CLI) tool designed to streamline and automate the management of AWS Transit Gateways (TGWs). It simplifies the complex process of establishing multi-VPC and multi-account network interconnectivity, enabling efficient and scalable network architectures within AWS. By abstracting away much of the underlying AWS API complexity, TransitLink empowers users to quickly provision, configure, and manage TGWs and their associated routing, ensuring seamless communication across diverse cloud environments.

## Key Features

TransitLink provides a comprehensive set of functionalities to manage your AWS Transit Gateway deployments:

*   **Transit Gateway Management**: Easily create, delete, and retrieve details of AWS Transit Gateways.
*   **VPC Attachment**: Attach and detach Virtual Private Clouds (VPCs) to your Transit Gateways, with built-in support for cross-account VPC attachments.
*   **TGW Route Table Configuration**: Create, associate, and propagate routes within Transit Gateway Route Tables to control traffic flow.
*   **Static Route Definition**: Define static routes within TGW Route Tables, directing traffic to specific attachments.
*   **Automated VPC Route Table Updates**: Automatically update the route tables within connected VPCs to ensure traffic is correctly routed through the Transit Gateway.
*   **AWS Profile and Region Support**: Seamlessly operate across different AWS regions and utilize configured AWS CLI profiles for credential management.
*   **Robust Error Handling**: Includes comprehensive error handling and input validation to provide informative feedback and prevent common configuration mistakes.

## Installation

To use TransitLink, ensure you have the necessary prerequisites and follow the installation steps below.

### Prerequisites

*   **Python 3.x**: TransitLink is developed and tested with Python 3.x.
*   **pip**: The Python package installer, typically included with Python.
*   **AWS CLI**: Configured with appropriate credentials and a default region. Ensure your AWS credentials have the necessary permissions (see [AWS Permissions](#aws-permissions)).

### Steps

1.  **Save the script**: Download or copy the `transitlink.py` script to your local machine.

2.  **Install `boto3`**: Install the AWS SDK for Python, `boto3`, using pip:

    ```bash
    pip install boto3
    ```

## AWS Permissions

For TransitLink to function correctly, the AWS IAM user or role executing the script must have the following permissions. It is recommended to apply the principle of least privilege.

| Service | Action                                  | Description                                            |
| :------ | :-------------------------------------- | :----------------------------------------------------- |
| `ec2`   | `CreateTransitGateway`                  | Allows creation of a new Transit Gateway.              |
| `ec2`   | `DeleteTransitGateway`                  | Allows deletion of an existing Transit Gateway.        |
| `ec2`   | `DescribeTransitGateways`               | Allows viewing details of Transit Gateways.            |
| `ec2`   | `CreateTransitGatewayVpcAttachment`     | Allows attaching a VPC to a Transit Gateway.           |
| `ec2`   | `DeleteTransitGatewayVpcAttachment`     | Allows detaching a VPC from a Transit Gateway.         |
| `ec2`   | `DescribeTransitGatewayAttachments`     | Allows viewing details of TGW attachments.             |
| `ec2`   | `CreateTransitGatewayRouteTable`        | Allows creation of a new TGW Route Table.              |
| `ec2`   | `AssociateTransitGatewayRouteTable`     | Allows associating an attachment with a TGW Route Table. |
| `ec2`   | `EnableTransitGatewayRouteTablePropagation` | Allows enabling route propagation to a TGW Route Table. |
| `ec2`   | `CreateTransitGatewayRoute`             | Allows creating static routes in a TGW Route Table.    |
| `ec2`   | `ReplaceRoute`                          | Allows replacing existing routes in VPC Route Tables.  |
| `ec2`   | `CreateRoute`                           | Allows creating new routes in VPC Route Tables.        |
| `ec2`   | `DescribeRouteTables`                   | Allows viewing details of VPC Route Tables.            |
| `ec2`   | `CreateTags`                            | Allows applying tags to AWS resources.                 |

## Usage Examples

### Basic Usage

To see the available commands and options, run:

```bash
python transitlink.py --help
```

### Create a Transit Gateway

This command creates a new Transit Gateway with specified name, description, and tags.

```bash
python transitlink.py tgw create \
    --name MyTransitGateway \
    --description "Main TGW for corporate network" \
    --tags Project=TransitLink Environment=Dev
```

### Attach a VPC to a Transit Gateway

Attach a VPC to an existing Transit Gateway. Provide the TGW ID, VPC ID, and a list of subnet IDs within the VPC for the attachment.

```bash
python transitlink.py vpc attach \
    --tgw-id tgw-0123456789abcdef0 \
    --vpc-id vpc-0abcdef1234567890 \
    --subnet-ids subnet-0123456789abcdef0 subnet-0fedcba9876543210
```

For cross-account VPC attachment, specify the `--account-id` of the VPC owner. Ensure your credentials have permissions to assume a role in the target account or that the target account has shared the VPC with your account.

```bash
python transitlink.py vpc attach \
    --tgw-id tgw-0123456789abcdef0 \
    --vpc-id vpc-0abcdef1234567890 \
    --subnet-ids subnet-0123456789abcdef0 \
    --account-id 123456789012
```

### Create and Associate a TGW Route Table

First, create a new TGW Route Table, then associate a TGW attachment with it.

```bash
# Create a TGW Route Table
python transitlink.py route-table create \
    --tgw-id tgw-0123456789abcdef0 \
    --name SharedServicesRT

# Associate a TGW attachment with the newly created route table
python transitlink.py route-table associate \
    --attachment-id tgw-attach-0abcdef1234567890 \
    --tgw-route-table-id tgw-rtb-0123456789abcdef0
```

### Propagate Routes to a TGW Route Table

Enable route propagation from a TGW attachment to a TGW Route Table.

```bash
python transitlink.py route-table propagate \
    --attachment-id tgw-attach-0abcdef1234567890 \
    --tgw-route-table-id tgw-rtb-0123456789abcdef0
```

### Create a Static Route in a TGW Route Table

Add a static route to a TGW Route Table, directing traffic for a specific CIDR block to a TGW attachment.

```bash
python transitlink.py route-table static \
    --tgw-route-table-id tgw-rtb-0123456789abcdef0 \
    --destination-cidr 10.0.0.0/16 \
    --attachment-id tgw-attach-0abcdef1234567890
```

### Update VPC Route Tables

Automatically update all route tables within a specified VPC to direct traffic for a given destination CIDR block through the Transit Gateway.

```bash
python transitlink.py vpc-route-update \
    --vpc-id vpc-0abcdef1234567890 \
    --destination-cidr 0.0.0.0/0 \
    --tgw-id tgw-0123456789abcdef0
```

## Command-Line Options

| Command/Subcommand | Option             | Description                                                               | Required | Type      |
| :----------------- | :----------------- | :------------------------------------------------------------------------ | :------- | :-------- |
| `transitlink.py`   | `--region`         | AWS region (default: `us-east-1`)                                         | No       | `string`  |
|                    | `--profile`        | AWS CLI profile to use                                                    | No       | `string`  |
| `tgw create`       | `--name`           | Name tag for the Transit Gateway                                          | Yes      | `string`  |
|                    | `--description`    | Description for the Transit Gateway                                       | Yes      | `string`  |
|                    | `--tags`           | Tags in `Key=Value` format (e.g., `Project=TransitLink`)                  | No       | `list`    |
| `tgw delete`       | `--id`             | ID of the Transit Gateway to delete                                       | Yes      | `string`  |
| `tgw get`          | `--name`           | Name tag of the Transit Gateway                                           | No       | `string`  |
|                    | `--id`             | ID of the Transit Gateway                                                 | No       | `string`  |
| `vpc attach`       | `--tgw-id`         | ID of the Transit Gateway                                                 | Yes      | `string`  |
|                    | `--vpc-id`         | ID of the VPC to attach                                                   | Yes      | `string`  |
|                    | `--subnet-ids`     | List of subnet IDs for the attachment                                     | Yes      | `list`    |
|                    | `--account-id`     | AWS account ID of the VPC if cross-account                                | No       | `string`  |
| `vpc detach`       | `--attachment-id`  | ID of the TGW VPC attachment to detach                                    | Yes      | `string`  |
| `route-table create` | `--tgw-id`         | ID of the Transit Gateway                                                 | Yes      | `string`  |
|                    | `--name`           | Name tag for the TGW Route Table                                          | Yes      | `string`  |
|                    | `--tags`           | Tags in `Key=Value` format                                                | No       | `list`    |
| `route-table associate` | `--attachment-id`  | ID of the TGW attachment                                                  | Yes      | `string`  |
|                    | `--tgw-route-table-id` | ID of the TGW Route Table                                                 | Yes      | `string`  |
| `route-table propagate` | `--attachment-id`  | ID of the TGW attachment                                                  | Yes      | `string`  |
|                    | `--tgw-route-table-id` | ID of the TGW Route Table                                                 | Yes      | `string`  |
| `route-table static` | `--tgw-route-table-id` | ID of the TGW Route Table                                                 | Yes      | `string`  |
|                    | `--destination-cidr` | Destination CIDR block (e.g., `10.0.0.0/16`)                              | Yes      | `string`  |
|                    | `--attachment-id`  | ID of the TGW attachment (next hop)                                       | Yes      | `string`  |
| `vpc-route-update` | `--vpc-id`         | ID of the VPC                                                             | Yes      | `string`  |
|                    | `--destination-cidr` | Destination CIDR block (e.g., `0.0.0.0/0` for default route)              | Yes      | `string`  |
|                    | `--tgw-id`         | ID of the Transit Gateway (next hop for VPC route table)                  | Yes      | `string`  |
|                    | `--account-id`     | AWS account ID of the VPC if cross-account                                | No       | `string`  |
| `list attachments` | `--tgw-id`         | ID of the Transit Gateway                                                 | Yes      | `string`  |
| `list route-tables` | `--tgw-id`         | ID of the Transit Gateway                                                 | Yes      | `string`  |

## Example Output

### Creating a Transit Gateway

```
Attempting to create Transit Gateway 'MyTransitGateway'...
Transit Gateway 'MyTransitGateway' (tgw-0123456789abcdef0) created successfully.
```

### Attaching a VPC

```
Attempting to attach VPC 'vpc-0abcdef1234567890' to TGW 'tgw-0123456789abcdef0'...
VPC 'vpc-0abcdef1234567890' attachment (tgw-attach-0abcdef1234567890) initiated successfully.
```

### Updating VPC Route Tables

```
Searching for route tables in VPC 'vpc-0abcdef1234567890' to update...
Updating route table 'rtb-0123456789abcdef0'...
Route to '0.0.0.0/0' via TGW 'tgw-0123456789abcdef0' added/updated in 'rtb-0123456789abcdef0'.
Updating route table 'rtb-0fedcba9876543210'...
Route to '0.0.0.0/0' already exists in 'rtb-0fedcba9876543210'. Attempting to replace...
Route to '0.0.0.0/0' replaced in 'rtb-0fedcba9876543210'.
```

## Best Practices

*   **Least Privilege IAM**: Always configure IAM roles and users with the minimum necessary permissions required to execute TransitLink operations. Refer to the [AWS Permissions](#aws-permissions) section for a detailed list.
*   **Consistent Tagging**: Implement a consistent tagging strategy for all your AWS Transit Gateway resources. This aids in cost allocation, resource organization, and automation.
*   **Cross-Account Management**: For complex multi-account environments, consider integrating with AWS Organizations and leveraging AWS IAM roles for cross-account access to simplify credential management and enhance security.
*   **Monitoring and Logging**: Enable and monitor Transit Gateway logs and metrics through AWS CloudWatch to gain insights into network performance and troubleshoot connectivity issues.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Contributing

Contributions are welcome! If you have suggestions for improvements or new features, please feel free to open an issue or submit a pull request.
