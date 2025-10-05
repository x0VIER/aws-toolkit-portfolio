# Best Practices

This document outlines best practices for using and extending the AWS & IT Automation Toolkit.

## General

- **Test in Non-Production:** Always test scripts in a non-production environment before running them in production.
- **Use IAM Roles:** Prefer IAM roles for EC2 instances and Lambda functions over storing long-lived credentials.
- **Least Privilege:** Grant only the permissions necessary for a tool to function.

## Python

- **Virtual Environments:** Use Python virtual environments to manage dependencies for each tool.
- **Error Handling:** Implement robust error handling in all scripts.

## Terraform

- **State Management:** Use a remote backend for Terraform state files, such as an S3 bucket.
- **Modular Design:** Break down complex infrastructure into reusable modules.

