
# AWS CI/CD Wizard

[![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python)](https://www.python.org/)
[![AWS](https://img.shields.io/badge/AWS-CDK-orange?logo=amazon-aws)](https://aws.amazon.com/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

## Overview

The AWS CI/CD Wizard is a command-line interface (CLI) tool designed to streamline the creation and management of Continuous Integration/Continuous Deployment (CI/CD) pipelines on AWS. It leverages AWS CodePipeline and CodeBuild to automate the build, test, and deployment processes for various application types. This tool simplifies the setup of robust CI/CD workflows, allowing developers to focus on writing code rather than configuring infrastructure.

## Key Features

*   **Automated CodePipeline Setup:** Quickly provision AWS CodePipeline with source, build, and deployment stages.
*   **CodeBuild Integration:** Configures AWS CodeBuild projects for compiling code, running tests, and packaging artifacts.
*   **Flexible Deployment Options:** Supports deployment to Amazon S3 for static websites, Amazon ECS for containerized applications, and AWS Elastic Beanstalk for web applications.
*   **IAM Role Management:** Automatically creates and configures necessary IAM roles with appropriate permissions for CodePipeline and CodeBuild.
*   **S3 Artifact Management:** Sets up an S3 bucket for storing pipeline artifacts.
*   **GitHub Integration:** Seamlessly connects with GitHub repositories as a source provider, utilizing AWS Secrets Manager for secure token storage.
*   **Resource Cleanup:** Provides a command to delete the entire CI/CD pipeline and its associated resources, including CodeBuild projects, IAM roles, and S3 artifact buckets.

## Installation

1.  **Prerequisites:**
    *   Python 3.8 or higher.
    *   AWS CLI configured with appropriate credentials and default region.
    *   `boto3` library: `pip install boto3`

2.  **Clone the repository:**
    ```bash
    git clone https://github.com/your-org/aws-cicd-wizard.git # Replace with actual repo URL
    cd aws-cicd-wizard
    ```

3.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
    *(Note: A `requirements.txt` file should contain `boto3`)*

## Usage Examples

### 1. Create a CI/CD Pipeline for a Static Website (S3 Deployment)

This example creates a pipeline that pulls code from GitHub, builds it using CodeBuild (e.g., a React app), and deploys the build artifacts to an S3 bucket.

```bash
python aws_cicd_wizard.py create-pipeline \
  --name my-static-website-pipeline \
  --repo-owner your-github-username \
  --repo-name my-static-website \
  --branch main \
  --github-token-secret-arn arn:aws:secretsmanager:us-east-1:123456789012:secret:github-token-xxxxxx \
  --buildspec-path buildspec.yml \
  --deploy-type S3 \
  --deploy-target my-static-website-bucket
```

*   **`buildspec.yml` example for a React app:**
    ```yaml
    version: 0.2
    phases:
      install:
        runtime-versions:
          nodejs: 18
        commands:
          - npm install
      build:
        commands:
          - npm run build
      post_build:
        commands:
          - echo Build completed on `date`
    artifacts:
      files:
        - '**/*'
      base-directory: build # Or dist, depending on your build output
    ```

### 2. Create a CI/CD Pipeline for a Containerized Application (ECS Deployment)

This example sets up a pipeline for an application deployed to Amazon ECS. The CodeBuild project would typically build a Docker image, push it to ECR, and generate an `imagedefinitions.json` file for ECS deployment.

```bash
python aws_cicd_wizard.py create-pipeline \
  --name my-ecs-app-pipeline \
  --repo-owner your-github-username \
  --repo-name my-ecs-app \
  --branch main \
  --github-token-secret-arn arn:aws:secretsmanager:us-east-1:123456789012:secret:github-token-xxxxxx \
  --buildspec-path buildspec.yml \
  --deploy-type ECS \
  --deploy-target my-ecs-cluster/my-ecs-service
```

### 3. List All Existing CI/CD Pipelines

```bash
python aws_cicd_wizard.py list-pipelines
```

### 4. Delete a CI/CD Pipeline and Associated Resources

This command will delete the specified CodePipeline, its CodeBuild project, associated IAM roles, and the S3 artifact bucket.

```bash
python aws_cicd_wizard.py delete-pipeline \
  --name my-static-website-pipeline
```

## Command-line Options

| Command           | Option                    | Description                                                                                             | Required | Default        |
| :---------------- | :------------------------ | :------------------------------------------------------------------------------------------------------ | :------- | :------------- |
| `create-pipeline` | `--name`                  | Name of the CodePipeline.                                                                               | Yes      | -              |
|                   | `--repo-owner`            | GitHub repository owner.                                                                                | Yes      | -              |
|                   | `--repo-name`             | GitHub repository name.                                                                                 | Yes      | -              |
|                   | `--branch`                | Repository branch to monitor for changes.                                                               | No       | `main`         |
|                   | `--github-token-secret-arn` | ARN of AWS Secrets Manager secret containing GitHub OAuth token.                                        | Yes      | -              |
|                   | `--buildspec-path`        | Path to the `buildspec.yml` file in the repository.                                                     | No       | `buildspec.yml`|
|                   | `--deploy-type`           | Deployment type: `S3`, `ECS`, `ElasticBeanstalk`, or `None` for build-only.                             | No       | `None`         |
|                   | `--deploy-target`         | Deployment target (e.g., S3 bucket name, ECS cluster/service, EB app/env). Required for deploy types other than `None`. | No       | -              |
| `list-pipelines`  | -                         | Lists all existing CI/CD pipelines in the configured region.                                            | No       | -              |
| `delete-pipeline` | `--name`                  | Name of the CodePipeline to delete.                                                                     | Yes      | -              |
| Common            | `--region`                | AWS region to operate in.                                                                               | No       | `us-east-1`    |

## Example Output

### `create-pipeline`

```
Attempting to create S3 bucket: my-static-website-pipeline-artifacts-us-east-1
S3 bucket 'my-static-website-pipeline-artifacts-us-east-1' created successfully.
Attempting to create IAM role: my-static-website-pipeline-CodePipelineRole
IAM role 'my-static-website-pipeline-CodePipelineRole' created successfully with ARN: arn:aws:iam::123456789012:role/my-static-website-pipeline-CodePipelineRole
Attaching policy 'arn:aws:iam::aws:policy/AWSCodePipelineFullAccess' to role 'my-static-website-pipeline-CodePipelineRole'
Policy 'arn:aws:iam::aws:policy/AWSCodePipelineFullAccess' attached to role 'my-static-website-pipeline-CodePipelineRole'.
Inline S3 policy 'my-static-website-pipeline-CodePipelineS3Policy' attached to CodePipeline role.
Attempting to create IAM role: my-static-website-pipeline-CodeBuildRole
IAM role 'my-static-website-pipeline-CodeBuildRole' created successfully with ARN: arn:aws:iam::123456789012:role/my-static-website-pipeline-CodeBuildRole
Attaching policy 'arn:aws:iam::aws:policy/AWSCodeBuildDeveloperAccess' to role 'my-static-website-pipeline-CodeBuildRole'
Policy 'arn:aws:iam::aws:policy/AWSCodeBuildDeveloperAccess' attached to role 'my-static-website-pipeline-CodeBuildRole'.
Attempting to create CodeBuild project: my-static-website-pipeline-BuildProject
CodeBuild project 'my-static-website-pipeline-BuildProject' created successfully.
Inline S3 deploy policy 'my-static-website-pipeline-CodePipelineS3DeployPolicy' attached to CodePipeline role.
Attempting to create CodePipeline: my-static-website-pipeline
CodePipeline 'my-static-website-pipeline' created successfully.
```

### `list-pipelines`

```
Listing CodePipelines...
  - my-static-website-pipeline
  - another-project-pipeline
```

### `delete-pipeline`

```
Deleting CI/CD pipeline 'my-static-website-pipeline' and associated resources...
Deleting CodePipeline 'my-static-website-pipeline'...
CodePipeline 'my-static-website-pipeline' deleted.
Deleting CodeBuild project 'my-static-website-pipeline-BuildProject'...
CodeBuild project 'my-static-website-pipeline-BuildProject' deleted.
Attempting to delete IAM role 'my-static-website-pipeline-CodePipelineRole'...
Detaching policy 'arn:aws:iam::aws:policy/AWSCodePipelineFullAccess' from role 'my-static-website-pipeline-CodePipelineRole'
Deleting inline policy 'my-static-website-pipeline-CodePipelineS3Policy' from role 'my-static-website-pipeline-CodePipelineRole'
Deleting inline policy 'my-static-website-pipeline-CodePipelineS3DeployPolicy' from role 'my-static-website-pipeline-CodePipelineRole'
IAM role 'my-static-website-pipeline-CodePipelineRole' deleted.
Attempting to delete IAM role 'my-static-website-pipeline-CodeBuildRole'...
Detaching policy 'arn:aws:iam::aws:policy/AWSCodeBuildDeveloperAccess' from role 'my-static-website-pipeline-CodeBuildRole'
IAM role 'my-static-website-pipeline-CodeBuildRole' deleted.
Attempting to delete S3 bucket 'my-static-website-pipeline-artifacts-us-east-1'...
Emptied S3 bucket 'my-static-website-pipeline-artifacts-us-east-1'.
S3 bucket 'my-static-website-pipeline-artifacts-us-east-1' deleted.
Deletion process for 'my-static-website-pipeline' completed. Please verify resources in AWS console.
```

## Best Practices

*   **Secure GitHub Token:** Always store your GitHub Personal Access Token (PAT) in AWS Secrets Manager and reference its ARN in the `--github-token-secret-arn` argument. Avoid hardcoding tokens or storing them in plain text.
*   **Least Privilege IAM:** While the tool creates roles with `FullAccess` or `DeveloperAccess` policies for simplicity, in a production environment, it is highly recommended to refine these policies to grant only the minimum necessary permissions (least privilege).
*   **Buildspec.yml Management:** Keep your `buildspec.yml` file in your repository's root directory. Ensure it correctly defines the build, test, and artifact packaging steps for your application.
*   **Webhooks for Source Changes:** For GitHub source, CodePipeline automatically sets up webhooks for changes. Ensure your GitHub repository allows webhooks from AWS CodePipeline for immediate pipeline starts upon code pushes.
*   **Regular Cleanup:** Use the `delete-pipeline` command to remove pipelines and associated resources when they are no longer needed to avoid unnecessary AWS costs.
*   **Testing Integration:** Integrate unit, integration, and end-to-end tests within your `buildspec.yml` to ensure code quality and functionality before deployment. CodeBuild can generate test reports that are visible in the AWS console.


