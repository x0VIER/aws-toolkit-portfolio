# HealthRadar

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white) ![AWS](https://img.shields.io/badge/AWS-Health-orange?logo=amazon-aws&logoColor=white) ![License](https://img.shields.io/badge/License-MIT-green)

## Overview

HealthRadar is a powerful AWS automation tool designed to provide real-time visibility into the health status of your AWS services and resources. It leverages the AWS Health API to collect event data and generates an interactive HTML dashboard, allowing for quick identification of issues and drill-down capabilities into affected entities.

## Key Features

*   **Real-time Health Monitoring**: Gathers the latest health events directly from the AWS Health API.
*   **Interactive HTML Dashboard**: Visualizes health events in an easy-to-understand, filterable web interface.
*   **Drill-down Capabilities**: Provides detailed information for each event, including affected resources.
*   **Customizable Filters**: Filter events by service, region, event type category, and time range.
*   **Command-Line Interface (CLI)**: Easy to use via `argparse` for flexible execution.
*   **Boto3 Integration**: Seamlessly integrates with the AWS SDK for Python.
*   **Error Handling**: Robust error handling for API calls and subscription requirements.

## Installation

1.  **Prerequisites**:
    *   Python 3.8+
    *   AWS Account with a Business, Enterprise On-Ramp, or Enterprise Support plan (required for AWS Health API access).
    *   AWS CLI configured with appropriate credentials and permissions to access AWS Health.

2.  **Clone the repository**:
    ```bash
    git clone https://github.com/your-repo/health-radar.git
    cd health-radar
    ```
    *(Note: Replace `https://github.com/your-repo/health-radar.git` with the actual repository URL if available.)*

3.  **Install dependencies**:
    ```bash
    pip install boto3 Jinja2
    ```

## Usage

To generate the AWS Health dashboard, run the `health_radar.py` script:

```bash
python health_radar.py --region us-east-1 --time-ago 7 --output my_health_dashboard.html
```

This command will fetch health events from `us-east-1` for the last 7 days and save the interactive dashboard to `my_health_dashboard.html`.

Open the generated `my_health_dashboard.html` file in your web browser to view the dashboard.

### Examples

*   **Generate dashboard for all services in `us-west-2` for the last 30 days**:
    ```bash
    python health_radar.py --region us-west-2 --time-ago 30 --output us_west_2_health.html
    ```

*   **Filter by specific services (e.g., EC2 and RDS) and event categories (e.g., issue and scheduledChange)**:
    ```bash
    python health_radar.py --region us-east-1 --services EC2 RDS --event-categories issue scheduledChange --output filtered_health.html
    ```

*   **Generate dashboard with default settings (us-east-1, last 30 days)**:
    ```bash
    python health_radar.py
    ```

## Command-Line Options

| Option             | Type    | Default      | Description                                                               |
| :----------------- | :------ | :----------- | :------------------------------------------------------------------------ |
| `--region`         | `str`   | `us-east-1`  | AWS region for Health API.                                                |
| `--event-categories` | `list`  | None         | Filter by event type categories (e.g., `issue`, `scheduledChange`).       |
| `--services`       | `list`  | None         | Filter by AWS services (e.g., `EC2`, `RDS`).                              |
| `--time-ago`       | `int`   | `30`         | Number of days ago to look for events.                                    |
| `--output`         | `str`   | `health_dashboard.html` | Output HTML dashboard filename.                                           |

## Example Output

After running the script, an HTML file (e.g., `health_dashboard.html`) will be generated. Opening this file in a web browser will display an interactive dashboard similar to the following:

*(An example screenshot or description of the dashboard would go here. Since I cannot generate images, a textual description will suffice.)*

The dashboard will list AWS Health events, categorized by service and region, with options to filter them. Each event card will show:

*   Service, Region, Event Type Category, and Event Type Code
*   Status (Open, Closed, Upcoming)
*   Event ARN
*   Start Time, End Time, Last Updated Time
*   A brief description
*   A list of affected entities (if available)

## Best Practices

*   **Permissions**: Ensure your AWS credentials have the necessary permissions to call the AWS Health API (`health:DescribeEvents`, `health:DescribeEventDetails`, `health:DescribeAffectedEntities`).
*   **Support Plan**: Remember that access to the AWS Health API requires a Business, Enterprise On-Ramp, or Enterprise Support plan.
*   **Region Selection**: While AWS Health events are global, specifying a region for the API call is still required. The tool will filter events by the specified region if provided.
*   **Regular Monitoring**: Schedule this tool to run periodically (e.g., via cron job or AWS Lambda) to keep your dashboard updated with the latest health information.

## License

This project is licensed under the MIT License - see the LICENSE file for details. (A `LICENSE` file is not included in this response, but would typically be present in a full project.)

