# ThreatHunter

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python)](https://www.python.org/)
[![AWS](https://img.shields.io/badge/AWS-CloudTrail-orange?logo=amazon-aws)](https://aws.amazon.com/cloudtrail/)
[![License](https://img.shields.io/badge/License-MIT-green)](https://opensource.org/licenses/MIT)

## Overview

ThreatHunter is a powerful AWS automation tool designed to analyze CloudTrail logs for suspicious activities and potential security breaches. It leverages machine learning (ML) powered anomaly detection to identify unusual API calls, helping security teams proactively detect and respond to threats within their AWS environment.

## Key Features

*   **CloudTrail Log Analysis**: Fetches and processes CloudTrail events from specified AWS regions and timeframes.
*   **ML-Powered Anomaly Detection**: Utilizes the Isolation Forest algorithm to identify anomalous patterns in API call behavior.
*   **Customizable Filters**: Allows filtering events by `event-name` and `user-name` for targeted analysis.
*   **Configurable Anomaly Threshold**: Users can adjust the minimum anomaly score to fine-tune sensitivity.
*   **Command-Line Interface (CLI)**: Easy-to-use CLI for quick execution and integration into automated workflows.
*   **Detailed Output**: Presents potentially anomalous events in a clear, tabular format for further investigation.



## Installation

1.  **Prerequisites**:
    *   Python 3.8 or higher
    *   `pip` (Python package installer)
    *   AWS credentials configured (e.g., via `aws configure` or environment variables) with permissions to read CloudTrail logs.

2.  **Clone the repository (or download the script)**:

    ```bash
    git clone https://github.com/your-repo/threathunter.git
    cd threathunter
    ```
    *(Note: Replace `https://github.com/your-repo/threathunter.git` with the actual repository URL if available, or instruct users to download the `threathunter.py` script directly.)*

3.  **Install dependencies**:

    ```bash
    pip install boto3 pandas scikit-learn
    ```



## Usage Examples

### Basic Anomaly Detection

To scan CloudTrail logs for the last 7 days in `us-east-1` and identify events with an anomaly score below -0.1:

```bash
python3 threathunter.py
```

### Specify Region and Lookback Days

To analyze logs from the `eu-west-1` region for the past 30 days:

```bash
python3 threathunter.py --region eu-west-1 --days-back 30
```

### Filter by Event Name

To specifically look for anomalous `ConsoleLogin` events:

```bash
python3 threathunter.py --event-name ConsoleLogin
```

### Adjust Anomaly Score Threshold

To make the detection more sensitive (e.g., flagging events with scores below -0.2):

```bash
python3 threathunter.py --min-anomaly-score -0.2
```

### Combine Filters

To find suspicious `AssumeRole` operations performed by a specific user in the last 14 days:

```bash
python3 threathunter.py --days-back 14 --event-name AssumeRole --user-name "arn:aws:iam::123456789012:user/dev-user"
```



## Command-Line Options

| Option                | Type    | Default     | Description                                                                 |
| :-------------------- | :------ | :---------- | :-------------------------------------------------------------------------- |
| `--region`            | `str`   | `us-east-1` | AWS region to analyze CloudTrail logs from.                                 |
| `--days-back`         | `int`   | `7`         | Number of days to look back for CloudTrail events.                          |
| `--event-name`        | `str`   | `None`      | Filter events by a specific event name (e.g., `ConsoleLogin`).              |
| `--user-name`         | `str`   | `None`      | Filter events by a specific user name.                                      |
| `--min-anomaly-score` | `float` | `-0.1`      | Minimum anomaly score to consider an event anomalous (lower is more anomalous). |



## Example Output

When ThreatHunter identifies potentially anomalous events, it will print a table similar to the following:

```
--- Potentially Anomalous CloudTrail Events ---
| eventTime                   | eventName         | userIdentity                                                              | sourceIPAddress   |   AnomalyScore |
|:----------------------------|:------------------|:--------------------------------------------------------------------------|:------------------|---------------:|
| 2025-10-05T10:15:00Z        | StopLogging       | {"type":"IAMUser","principalId":"AIDA...","arn":"arn:aws:iam::..."}      | 203.0.113.5       |        -0.2154 |
| 2025-10-04T23:50:12Z        | DeleteTrail       | {"type":"Root","principalId":"1234...","arn":"arn:aws:iam::..."}          | 198.51.100.12     |        -0.1887 |
| 2025-10-03T05:30:45Z        | UpdateTrail       | {"type":"AssumedRole","principalId":"AROA...","arn":"arn:aws:sts::..."} | 203.0.113.22      |        -0.1532 |

Consider investigating these events further.
```



## Best Practices

*   **Regular Monitoring**: Integrate ThreatHunter into your continuous security monitoring pipeline to regularly scan for anomalies.
*   **Refine Anomaly Threshold**: The default `min-anomaly-score` is a starting point. Adjust it based on your environment's baseline activity and acceptable false-positive rates. A lower (more negative) score indicates a higher degree of anomaly.
*   **Investigate Anomalies**: Any events flagged as anomalous should be thoroughly investigated. Look for context such as the user, IP address, time of day, and other related events.
*   **IAM Permissions**: Ensure the AWS credentials used by ThreatHunter have sufficient permissions to perform `cloudtrail:LookupEvents` and `s3:GetObject` (if you extend it to S3 log files directly) actions. Adhere to the principle of least privilege.
*   **Feature Engineering**: For more advanced anomaly detection, consider enhancing the `_process_events_for_ml` method to include more sophisticated features, such as:
    *   Frequency of events per user/IP over time.
    *   Geographical location analysis of `sourceIPAddress`.
    *   Sequence of API calls.
    *   Time-based features (e.g., hour of day, day of week).
*   **Model Retraining**: In a production environment, the ML model (Isolation Forest) should be periodically retrained with new, normal CloudTrail data to adapt to changes in your AWS environment's behavior.



## Troubleshooting

*   **`An error occurred (AccessDeniedException) when calling the LookupEvents operation`**:
    This error indicates that your AWS credentials do not have the necessary permissions to access CloudTrail logs. Ensure the IAM user or role has at least `cloudtrail:LookupEvents` permission.

*   **`No CloudTrail events found for the specified criteria`**:
    *   Verify the `--region` and `--days-back` parameters are correct.
    *   Check if CloudTrail logging is enabled in the specified region.
    *   Ensure there are actual events matching your `--event-name` or `--user-name` filters within the specified timeframe.

*   **High False Positives/Negatives**:
    *   Adjust the `--min-anomaly-score` parameter. A more negative value will reduce false positives but might increase false negatives. A less negative value will increase sensitivity.
    *   Consider refining the ML feature engineering in the `_process_events_for_ml` method to better represent normal behavior in your environment.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

