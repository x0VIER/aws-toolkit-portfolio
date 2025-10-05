# AWS VPC Visualizer

![Python](https://img.shields.io/badge/Python-3.x-blue.svg) ![AWS](https://img.shields.io/badge/AWS-boto3-orange.svg) ![License](https://img.shields.io/badge/License-MIT-green.svg)

## Overview

The AWS VPC Visualizer is a Python-based command-line tool designed to generate interactive visual maps of your Amazon Web Services (AWS) Virtual Private Cloud (VPC) architecture. It leverages the `boto3` AWS SDK to fetch details about your VPC, including subnets, route tables, Internet Gateways (IGWs), NAT Gateways, VPC peering connections, and security groups. The collected data is then used to construct an interactive HTML graph using `networkx` and `pyvis`, providing a clear and navigable representation of your VPC's topology.

This tool is invaluable for:
- **Understanding complex VPC layouts**: Quickly grasp the relationships between different VPC components.
- **Troubleshooting network issues**: Visually identify potential misconfigurations or unexpected connections.
- **Documentation**: Generate up-to-date diagrams of your AWS network infrastructure.
- **Auditing**: Review security group associations and routing paths.

## Key Features

- **Interactive Visualization**: Generates an HTML file with a dynamic, zoomable, and draggable graph of your VPC.
- **Detailed Node Information**: Hover over any component (VPC, Subnet, Gateway, etc.) to view its key attributes like ID, Name, CIDR block, and status.
- **Component Support**: Visualizes:
    - VPCs
    - Subnets
    - Internet Gateways (IGWs)
    - NAT Gateways
    - VPC Peering Connections
    - Route Tables and their associations/routes
    - Security Groups
- **AWS Boto3 Integration**: Securely connects to your AWS account using standard AWS credentials.
- **Command-Line Interface**: Easy to use with `argparse` for specifying VPC ID, region, and AWS profile.

## Installation

### Prerequisites

- **Python 3.x**: Ensure Python 3 is installed on your system.
- **AWS Credentials**: Configure your AWS credentials. The tool uses `boto3` and respects standard AWS credential chain (environment variables, shared credential file `~/.aws/credentials`, or IAM roles).

### Steps

1. **Clone the repository (or download the script)**:
   ```bash
   git clone https://github.com/your-repo/aws-vpc-visualizer.git
   cd aws-vpc-visualizer
   ```
   *(Note: Replace `https://github.com/your-repo/aws-vpc-visualizer.git` with the actual repository URL if available, or simply download `vpc_visualizer.py`)*

2. **Install dependencies**:
   ```bash
   pip install boto3 networkx pyvis
   ```

## Usage Examples

To visualize a VPC, you need its VPC ID. You can find this in the AWS Management Console or via the AWS CLI (`aws ec2 describe-vpcs`).

### Basic Usage

Visualize a VPC in your default AWS region and profile:

```bash
python vpc_visualizer.py --vpc-id vpc-0abcdef1234567890
```

This will generate an `vpc_architecture.html` file in the current directory. Open this file in your web browser to view the interactive map.

### Specifying AWS Region and Profile

If your VPC is in a specific region or you want to use a non-default AWS profile:

```bash
python vpc_visualizer.py --vpc-id vpc-0abcdef1234567890 --region us-east-1 --profile my-aws-profile
```

### Custom Output Filename

To save the visualization with a different filename:

```bash
python vpc_visualizer.py --vpc-id vpc-0abcdef1234567890 --output my_vpc_diagram.html
```

## Command-Line Options

| Option        | Description                                                              | Required | Default                 |
|---------------|--------------------------------------------------------------------------|----------|-------------------------|
| `--vpc-id`    | The ID of the VPC to visualize (e.g., `vpc-0abcdef1234567890`)          | Yes      | None                    |
| `--region`    | The AWS region (e.g., `us-east-1`).                                      | No       | Environment/Config      |
| `--profile`   | The AWS credentials profile to use.                                      | No       | `default`               |
| `--output`    | Output filename for the HTML visualization.                              | No       | `vpc_architecture.html` |

## Example Output

*(Due to the interactive nature of the output, a static image cannot fully convey the experience. Below is a conceptual representation of what the generated HTML might look like. The actual output is an interactive HTML file.)*

```
# Conceptual representation of the interactive graph
# Nodes would represent VPC, Subnets, IGWs, NATs, Peering Connections, Route Tables, Security Groups.
# Edges would represent relationships (e.g., VPC contains Subnet, Route Table associates with Subnet).
# Hovering over nodes would display detailed information.
```

![Example VPC Visualization](https://via.placeholder.com/800x400?text=Interactive+VPC+Diagram+Placeholder)

*(Note: The above image is a placeholder. The actual output is an interactive HTML file that you open in your browser.)*

## Best Practices

- **Least Privilege**: Ensure the AWS credentials used by the tool have only the necessary permissions (e.g., `ec2:DescribeVpcs`, `ec2:DescribeSubnets`, `ec2:DescribeRouteTables`, `ec2:DescribeInternetGateways`, `ec2:DescribeNatGateways`, `ec2:DescribeVpcPeeringConnections`, `ec2:DescribeSecurityGroups`).
- **Region Specificity**: Always specify the `--region` argument if you are working outside your default configured region to avoid unexpected behavior.
- **Review Output**: After generating the HTML file, open it in a modern web browser (Chrome, Firefox, Edge) for the best interactive experience.
- **Large VPCs**: For very large and complex VPCs, the visualization might take a moment to render and could be dense. Use the zoom and drag features to navigate.
- **Security Group Details**: This tool currently visualizes Security Groups at a high level (association with VPC). For detailed ingress/egress rules, you would need to inspect the AWS console or CLI.

## License

This project is licensed under the MIT License - see the LICENSE file for details. (Note: A `LICENSE` file is not included in this output, but it's good practice to add one to your project.)

