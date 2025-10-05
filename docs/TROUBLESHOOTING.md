# Troubleshooting Guide

This guide provides solutions to common issues you may encounter with the AWS & IT Automation Toolkit.

## Common Issues

- **`UnauthorizedOperation` error:** This typically means the IAM user or role does not have the required permissions. Check the `Required AWS Permissions` section in the tool's README.

- **`InvalidAMIID.NotFound` error:** The specified AMI ID does not exist in the selected AWS region. Verify the AMI ID and region.

- **Script fails with no error message:** Check the CloudWatch logs for the corresponding service (e.g., Lambda, EC2) for more detailed error information.

