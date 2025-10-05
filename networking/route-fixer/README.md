# RouteFixer: Automated Route 53 DNS Management

![Python Version](https://img.shields.io/badge/Python-3.8%2B-blue?style=for-the-badge&logo=python)
![AWS SDK](https://img.shields.io/badge/AWS%20SDK-Boto3-orange?style=for-the-badge&logo=amazon-aws)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

## Overview

**RouteFixer** is a powerful command-line interface (CLI) tool designed to streamline and automate your Amazon Route 53 DNS management tasks. It provides robust functionalities for managing DNS records, configuring health checks, and setting up failover mechanisms, all through a simple and intuitive interface. Built with `argparse` for CLI operations and `boto3` for seamless AWS integration, RouteFixer aims to simplify complex DNS configurations and bulk updates.

## Key Features

*   **DNS Record Management**: Create, update, delete, and list various DNS record types, including A, CNAME, MX, TXT, and more.
*   **Health Check Management**: Effortlessly create, delete, and list Route 53 health checks to monitor the health and performance of your resources.
*   **Failover Configuration**: Implement robust primary/secondary failover routing policies to enhance the availability and resilience of your applications.
*   **Bulk Updates**: Perform multiple record changes efficiently by importing configurations from CSV or JSON files, ideal for large-scale migrations or updates.
*   **Command-Line Interface (CLI)**: Interact with Route 53 using a user-friendly command-line interface, making automation scripts easy to write and manage.
*   **AWS Boto3 Integration**: Leverages the official AWS SDK for Python (`boto3`) for secure and reliable communication with Route 53.
*   **Error Handling and Validation**: Includes comprehensive error handling for AWS API calls and input validation to prevent common configuration mistakes.

## Installation

To get started with RouteFixer, ensure you have Python 3.8 or newer and the AWS CLI configured with appropriate credentials. If you don't have AWS CLI configured, please refer to the [official AWS CLI documentation](https://docs.aws.amazon.com/cli/latest/userguide/cli-chap-configure.html).

1.  **Clone the repository**:

    ```bash
    git clone https://github.com/your-repo/routefixer.git
    cd routefixer
    ```

2.  **Install dependencies**:

    ```bash
    pip install boto3
    ```

    *(Note: A `requirements.txt` file is not strictly necessary for just `boto3`, but for larger projects, it is recommended.)*

## Usage Examples

RouteFixer provides a straightforward CLI for managing your Route 53 resources. Below are some common usage patterns.

### 1. List All Hosted Zones

To view all hosted zones associated with your AWS account:

```bash
python routefixer.py list-zones
```

### 2. Create an A Record

Create a simple A record for `www.example.com` pointing to an IP address:

```bash
python routefixer.py records create --zone-name example.com --name www.example.com --type A --value 192.0.2.1 --ttl 300
```

### 3. Create an HTTP Health Check

Configure an HTTP health check to monitor the `/health` endpoint of `example.com`:

```bash
python routefixer.py health-checks create --type HTTP --target example.com --resource-path /health --interval 10 --threshold 2
```

### 4. Update a Record for Failover

Modify an existing A record to configure it as a primary failover record, associating it with a health check:

```bash
python routefixer.py records update --zone-name example.com --name app.example.com --type A --old-value 192.0.2.1 --new-value 192.0.2.2 --ttl 60 --set-identifier primary --health-check-id abcdefg --failover PRIMARY
```

### 5. Bulk Update Records from CSV

Perform multiple record changes by providing a CSV file. The CSV file should have columns for `action`, `name`, `type`, `value`, `ttl`, and optionally `weight`, `set_identifier`, `health_check_id`, and `failover`.

Example `records.csv`:

```csv
action,name,type,value,ttl,weight,set_identifier,health_check_id,failover
UPSERT,test.example.com,A,192.0.2.3,60,,,
CREATE,new.example.com,CNAME,target.example.com,300,,,
DELETE,old.example.com,A,192.0.2.4,60,,,
```

Execute the bulk update:

```bash
python routefixer.py records bulk-update --zone-name example.com --file records.csv
```

## Command-Line Options

RouteFixer organizes its commands into logical subcommands for `health-checks` and `records`. The following table summarizes the available commands and their arguments.

| Command | Subcommand | Description | Arguments |
|:--------|:-----------|:------------|:----------|
| `list-zones` | | List all hosted zones. | `--profile`, `--region` |
| `health-checks` | `create` | Create a new health check. | `--type`, `--target`, `--port`, `--resource-path`, `--fqdn`, `--search-string`, `--inverted`, `--threshold`, `--interval`, `--regions`, `--child-health-checks`, `--child-health-checks-threshold` |
| | `delete` | Delete a health check. | `--id` |
| | `list` | List all health checks. | |
| `records` | `list` | List all record sets for a hosted zone. | `--zone-name` or `--zone-id` |
| | `create` | Create a new record set. | `--zone-name` or `--zone-id`, `--name`, `--type`, `--value`, `--ttl`, `--weight`, `--set-identifier`, `--health-check-id`, `--failover` |
| | `update` | Update an existing record set. | `--zone-name` or `--zone-id`, `--name`, `--type`, `--old-value`, `--new-value`, `--ttl`, `--weight`, `--set-identifier`, `--health-check-id`, `--failover` |
| | `delete` | Delete an existing record set. | `--zone-name` or `--zone-id`, `--name`, `--type`, `--value`, `--ttl`, `--weight`, `--set-identifier`, `--health-check-id`, `--failover` |
| | `bulk-update` | Perform bulk updates from a CSV or JSON file. | `--zone-name` or `--zone-id`, `--file` |

## Example Output

When listing hosted zones, the output will be a JSON array of hosted zone objects:

```json
[
  {
    "Id": "/hostedzone/Z1D6K8L3P0Q9R",
    "Name": "example.com.",
    "CallerReference": "ABCDEFGH-1234-5678-90AB-CDEF01234567",
    "Config": {
      "Comment": "",
      "PrivateZone": false
    },
    "ResourceRecordSetCount": 5
  },
  {
    "Id": "/hostedzone/Z2Y5J7K2N1M8P",
    "Name": "anotherexample.org.",
    "CallerReference": "IJKLMNOP-1234-5678-90AB-CDEF01234567",
    "Config": {
      "Comment": "",
      "PrivateZone": false
    },
    "ResourceRecordSetCount": 10
  }
]
```

## Best Practices

*   **IAM Permissions**: Always adhere to the principle of least privilege. Grant only the necessary IAM permissions to the AWS credentials used by RouteFixer (e.g., `route53:ListHostedZones`, `route53:ChangeResourceRecordSets`, `route53:ListResourceRecordSets`, `route53:CreateHealthCheck`, `route53:DeleteHealthCheck`, `route53:ListHealthChecks`).
*   **Testing**: Before applying changes to production environments, thoroughly test your commands and bulk update files in a staging or development environment.
*   **Version Control**: Keep your bulk update CSV/JSON files and any automation scripts under version control (e.g., Git) to track changes and facilitate rollbacks.
*   **Monitoring**: Implement AWS CloudWatch alarms and events to monitor Route 53 changes and health check statuses, ensuring proactive awareness of your DNS infrastructure.

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Contributing

Contributions are welcome! If you have suggestions for improvements, bug fixes, or new features, please open an issue or submit a pull request. Please ensure your code adheres to the existing style and includes appropriate tests and documentation.
