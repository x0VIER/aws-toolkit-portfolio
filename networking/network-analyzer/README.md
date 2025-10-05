# NetworkAnalyzer: AWS VPC Flow Logs Analyzer

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python) ![AWS](https://img.shields.io/badge/AWS-VPC%20Flow%20Logs-orange?logo=amazon-aws) ![License](https://img.shields.io/badge/License-MIT-green)

## Overview

`NetworkAnalyzer` is a command-line tool designed to analyze AWS VPC Flow Logs, providing valuable insights into network traffic patterns, identifying top talkers, and highlighting potential security issues. It leverages the AWS Boto3 SDK to retrieve flow log data from CloudWatch Logs and processes it to generate actionable reports.

This tool is ideal for network administrators, security analysts, and developers who need to understand and monitor network activity within their AWS Virtual Private Clouds (VPCs).

## Key Features

*   **VPC Listing**: Easily list all VPCs in your AWS account.
*   **Flow Log Listing**: Discover existing VPC Flow Logs configured in your account, including their destinations.
*   **CloudWatch Logs Integration**: Seamlessly fetch flow log events directly from specified CloudWatch Log Groups.
*   **Traffic Pattern Analysis**: Identify top source-destination IP pairs by bytes and packets.
*   **Protocol Distribution**: Understand the distribution of traffic across various network protocols.
*   **Action Distribution**: Analyze the proportion of ACCEPTED vs. REJECTED traffic.
*   **Command-Line Interface**: User-friendly interface built with `argparse` for easy execution and parameter passing.
*   **Error Handling**: Robust error handling for AWS API calls and data processing.

## Installation

1.  **Prerequisites**:
    *   Python 3.8 or higher.
    *   AWS credentials configured (e.g., via `aws configure` or environment variables) with permissions to access CloudWatch Logs (`logs:FilterLogEvents`) and EC2 (`ec2:DescribeVpcs`, `ec2:DescribeFlowLogs`).

2.  **Clone the repository (or download the script)**:

    ```bash
    git clone https://github.com/your-repo/network-analyzer.git
    cd network-analyzer
    ```

3.  **Install dependencies**:

    ```bash
    pip install boto3
    ```

## Usage

### List VPCs

To list all VPCs in your AWS account:

```bash
python network_analyzer.py --list-vpcs
```

### List Flow Logs

To list all configured VPC Flow Logs:

```bash
python network_analyzer.py --list-flow-logs
```

To list flow logs for a specific VPC:

```bash
python network_analyzer.py --list-flow-logs --vpc-id vpc-0abcdef1234567890
```

### Analyze Flow Logs

To analyze flow logs from a specific CloudWatch Log Group within a given time range:

```bash
python network_analyzer.py \
  --log-group-name /aws/vpc/flow-logs/my-vpc-flow-logs \
  --start-time "2023-10-01 00:00:00" \
  --end-time "2023-10-01 23:59:59"
```

**With a filter pattern** (e.g., to only analyze rejected traffic):

```bash
python network_analyzer.py \
  --log-group-name /aws/vpc/flow-logs/my-vpc-flow-logs \
  --start-time "2023-10-01 00:00:00" \
  --end-time "2023-10-01 23:59:59" \
  --filter-pattern "[version, account_id, interface_id, srcaddr, dstaddr, srcport, dstport, protocol, packets, bytes, start, end, action=REJECT, log_status]"
```

## Command-Line Options

| Option              | Description                                                                                             | Required | Example                                |
| :------------------ | :------------------------------------------------------------------------------------------------------ | :------- | :------------------------------------- |
| `--vpc-id`          | Optional: Filter flow logs by a specific VPC ID.                                                        | No       | `vpc-0abcdef1234567890`                  |
| `--log-group-name`  | The CloudWatch Logs log group name where flow logs are stored.                                          | Yes      | `/aws/vpc/flow-logs/my-vpc-flow-logs`  |
| `--start-time`      | Start time for analysis (format: `"YYYY-MM-DD HH:MM:SS"`).                                            | Yes      | `"2023-10-01 00:00:00"`                |
| `--end-time`        | End time for analysis (format: `"YYYY-MM-DD HH:MM:SS"`).                                              | Yes      | `"2023-10-01 23:59:59"`                |
| `--filter-pattern`  | Optional: CloudWatch Logs filter pattern.                                                               | No       | `"[..., action=REJECT]"`               |
| `--list-vpcs`       | List all available VPCs and exit.                                                                       | No       |                                        |
| `--list-flow-logs`  | List existing flow logs and exit. Can be combined with `--vpc-id`.                                      | No       |                                        |

## Example Output

```
Retrieving flow log events from '/aws/vpc/flow-logs/my-vpc-flow-logs' between 2023-10-01 00:00:00 and 2023-10-01 23:59:59...
Successfully retrieved 12345 raw events. Parsing and analyzing...

--- VPC Flow Log Analysis Results ---
Total Events Processed: 12345
Total Bytes Transferred: 1,234,567,890 bytes
Total Packets Transferred: 12,345,678 packets
Unique Source IPs: 150
Unique Destination IPs: 200

Top 10 Talkers (by Bytes):
  10.0.0.1 -> 52.1.1.1: 500,000,000 bytes
  10.0.0.2 -> 52.2.2.2: 300,000,000 bytes
  ...

Top 10 Talkers (by Packets):
  10.0.0.1 -> 52.1.1.1: 5,000,000 packets
  10.0.0.3 -> 52.3.3.3: 2,000,000 packets
  ...

Protocol Distribution (by Bytes):
  TCP: 800,000,000 bytes
  UDP: 400,000,000 bytes
  ICMP: 34,567,890 bytes

Action Distribution:
  ACCEPT: 12000 events
  REJECT: 345 events

--- End of Analysis ---
```

## Best Practices

*   **Least Privilege**: Ensure your AWS credentials have only the necessary permissions (`logs:FilterLogEvents`, `ec2:DescribeVpcs`, `ec2:DescribeFlowLogs`).
*   **Time Range**: Specify a reasonable time range for analysis to avoid processing excessively large volumes of logs, which can incur higher costs and longer execution times.
*   **Filter Patterns**: Utilize CloudWatch Logs filter patterns to pre-filter events at the source, reducing the amount of data transferred and processed, especially for targeted investigations (e.g., `action=REJECT` for security).
*   **Log Group Management**: Regularly review and manage your CloudWatch Log Groups to ensure flow logs are being captured as expected and old logs are archived or deleted according to your retention policies.
*   **Cost Management**: Be mindful of CloudWatch Logs data ingestion and scanning costs when performing extensive analyses over large timeframes or log groups.

## License

This project is licensed under the MIT License - see the LICENSE file for details. (Note: A `LICENSE` file is not included in this output but is standard practice for open-source projects.)

