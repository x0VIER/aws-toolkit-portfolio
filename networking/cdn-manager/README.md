# CDNManager

[![Python](https://img.shields.io/badge/Python-3.x-blue.svg)](https://www.python.org/)
[![AWS](https://img.shields.io/badge/AWS-CloudFront-orange.svg)](https://aws.amazon.com/cloudfront/)
[![License](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)

## Overview

This tool provides a command-line interface (CLI) for managing AWS CloudFront distributions. It simplifies common tasks such as listing distributions, retrieving detailed information, creating cache invalidations, and updating origin configurations.

## Key Features

- **List Distributions**: View all CloudFront distributions in your AWS account.
- **Get Distribution Info**: Retrieve detailed configuration and status for a specific distribution.
- **Cache Invalidation**: Automate the process of invalidating cached content across CloudFront edge locations.
- **Origin Configuration**: Update the domain name and path of existing origins within a distribution.
- **Enable/Disable Distribution**: Easily enable or disable CloudFront distributions.
- **AWS Profile/Region Support**: Seamless integration with AWS CLI profiles and region selection.

## Installation

1.  **Prerequisites**:
    - Python 3.x installed.
    - AWS CLI configured with appropriate credentials and permissions for CloudFront.

2.  **Clone the repository**:
    ```bash
    git clone https://github.com/your-repo/cdn-manager.git
    cd cdn-manager
    ```
    *(Note: Replace `https://github.com/your-repo/cdn-manager.git` with the actual repository URL if this tool were part of a larger project.)*

3.  **Install dependencies**:
    ```bash
    pip install boto3
    ```

## Usage Examples

### List all distributions

```bash
python cdn_manager.py list
```

### Get detailed information for a distribution

```bash
python cdn_manager.py get --id E1234567890ABCDEF
```

### Invalidate cache for specific paths

```bash
python cdn_manager.py invalidate --id E1234567890ABCDEF --paths "/index.html" "/images/*"
```

### Update an origin's domain name

```bash
python cdn_manager.py update-origin --id E1234567890ABCDEF --origin-id S3-MyBucket --new-domain my-new-bucket.s3.amazonaws.com
```

### Update an origin's domain name and path

```bash
python cdn_manager.py update-origin --id E1234567890ABCDEF --origin-id S3-MyBucket --new-domain my-new-bucket.s3.amazonaws.com --new-path /production
```

### Enable a distribution

```bash
python cdn_manager.py enable --id E1234567890ABCDEF
```

### Disable a distribution

```bash
python cdn_manager.py disable --id E1234567890ABCDEF
```

### Using a specific AWS profile and region

```bash
python cdn_manager.py --profile my-aws-profile --region us-east-1 list
```

## Command-Line Options

| Command       | Option        | Type     | Description                                                                 | Required |
|---------------|---------------|----------|-----------------------------------------------------------------------------|----------|
| `list`        |               |          | Lists all CloudFront distributions.                                         | No       |
| `get`         | `--id`        | `string` | The ID of the CloudFront distribution.                                      | Yes      |
| `invalidate`  | `--id`        | `string` | The ID of the CloudFront distribution.                                      | Yes      |
| `invalidate`  | `--paths`     | `list`   | List of paths to invalidate (e.g., `"/index.html" "/images/*"`).        | Yes      |
| `update-origin`| `--id`        | `string` | The ID of the CloudFront distribution.                                      | Yes      |
| `update-origin`| `--origin-id` | `string` | The ID of the origin to update.                                             | Yes      |
| `update-origin`| `--new-domain`| `string` | The new domain name for the origin.                                         | Yes      |
| `update-origin`| `--new-path`  | `string` | The new origin path (optional).                                             | No       |
| `enable`      | `--id`        | `string` | The ID of the CloudFront distribution.                                      | Yes      |
| `disable`     | `--id`        | `string` | The ID of the CloudFront distribution.                                      | Yes      |
| Global        | `--profile`   | `string` | The AWS profile to use (e.g., `default`, `my-profile`).                     | No       |
| Global        | `--region`    | `string` | The AWS region to use (e.g., `us-east-1`).                                  | No       |

## Example Output

### `list` command output (truncated)

```json
[
  {
    "Id": "E1234567890ABCDEF",
    "DomainName": "d111111abcdef8.cloudfront.net",
    "Status": "Deployed",
    "Enabled": true,
    "Comment": "My Web Application CDN",
    "Origins": [
      "S3-MyBucket"
    ]
  },
  {
    "Id": "E9876543210FEDCBA",
    "DomainName": "d222222ghijklm.cloudfront.net",
    "Status": "Deployed",
    "Enabled": false,
    "Comment": "Staging Environment CDN",
    "Origins": [
      "Custom-Origin-API"
    ]
  }
]
```

### `invalidate` command output (truncated)

```json
{
  "Id": "I1234567890ABCDEF",
  "Status": "InProgress",
  "CreateTime": "2025-10-05T12:00:00Z",
  "InvalidationBatch": {
    "Paths": {
      "Quantity": 2,
      "Items": [
        "/index.html",
        "/images/*"
      ]
    },
    "CallerReference": "E1234567890ABCDEF-index.html-images-*"
  }
}
```

## Best Practices

- **Least Privilege**: Ensure your AWS credentials have only the necessary permissions for CloudFront operations.
- **Testing**: Always test invalidations and configuration changes in a staging environment before applying them to production.
- **Monitoring**: Monitor CloudFront distribution metrics and invalidation status in the AWS Management Console or via AWS CloudWatch.
- **Path Specificity**: Be as specific as possible with invalidation paths to minimize the impact on cached content and reduce costs. Use `/*` sparingly.
- **Caller Reference**: The tool automatically generates a caller reference for invalidations. This helps in tracking invalidation requests.

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details. (Note: A `LICENSE` file would typically be included in a real repository.)

