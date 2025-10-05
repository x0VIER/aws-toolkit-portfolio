# PipelineOptimizer

![Python](https://img.shields.io/badge/python-3.8%2B-blue)
![AWS](https://img.shields.io/badge/AWS-CodePipeline-orange)
![License](https://img.shields.io/badge/License-MIT-green)

## Overview

`PipelineOptimizer` is a powerful command-line interface (CLI) tool designed to help developers and DevOps engineers analyze their AWS CodePipeline CI/CD pipelines. It identifies performance bottlenecks, suggests opportunities for parallelization, and provides actionable recommendations to reduce build and deployment times.

## Key Features

*   **Pipeline Discovery**: Automatically lists all AWS CodePipelines in a specified region.
*   **Bottleneck Identification**: Analyzes recent pipeline executions to pinpoint slow stages and actions.
*   **Parallelization Suggestions**: Identifies stages with multiple sequential actions that could potentially be run in parallel.
*   **Build Time Reduction Recommendations**: Provides general and specific advice to optimize pipeline performance.
*   **Boto3 Integration**: Leverages the AWS SDK for Python (Boto3) for seamless interaction with AWS services.
*   **Command-Line Interface**: Easy-to-use CLI built with `argparse` for flexible execution.

## Installation

1.  **Prerequisites**:
    *   Python 3.8 or higher
    *   AWS Account with appropriate permissions to access CodePipeline (e.g., `codepipeline:ListPipelines`, `codepipeline:GetPipeline`, `codepipeline:GetPipelineState`, `codepipeline:ListPipelineExecutions`).
    *   AWS CLI configured with credentials.

2.  **Clone the repository**:

    ```bash
    git clone https://github.com/your-repo/pipeline-optimizer.git
    cd pipeline-optimizer
    ```

3.  **Install dependencies**:

    ```bash
    pip install boto3
    ```

## Usage Examples

### List all pipelines

To get a list of all AWS CodePipelines in your default configured region:

```bash
python pipeline_optimizer.py
```

Or, specify a region:

```bash
python pipeline_optimizer.py --region us-west-2
```

### Analyze a specific pipeline

To analyze a pipeline named `MyWebAppPipeline` in `us-east-1`:

```bash
python pipeline_optimizer.py --pipeline-name MyWebAppPipeline --region us-east-1
```

### Analyze with more historical executions

By default, the tool analyzes the last 5 executions. To analyze the last 10 executions:

```bash
python pipeline_optimizer.py --pipeline-name MyWebAppPipeline --num-executions 10
```

## Command-Line Options

| Option              | Type | Default   | Description                                                               |
| :------------------ | :--- | :-------- | :------------------------------------------------------------------------ |
| `--region`          | str  | `us-east-1` | AWS region to operate in (e.g., `us-east-1`, `us-west-2`).                |
| `--pipeline-name`   | str  | None      | Name of the specific pipeline to analyze. If omitted, lists all pipelines. |
| `--num-executions`  | int  | `5`       | Number of recent pipeline executions to analyze for bottlenecks.          |

## Example Output

```json
--- Analyzing Pipeline: MyWebAppPipeline ---

[1] Bottleneck Analysis:
{
  "averageStageDurations": {
    "Source": 15.50,
    "Build": 120.75,
    "Test": 90.20,
    "Deploy": 45.10
  },
  "averageActionDurations": {
    "SourceAction": 15.50,
    "BuildProject": 120.75,
    "UnitTest": 30.10,
    "IntegrationTest": 60.10,
    "DeployToStaging": 45.10
  },
  "topBottlenecks": [
    ["BuildProject", 120.75],
    ["IntegrationTest", 60.10],
    ["DeployToStaging", 45.10]
  ]
}

[2] Parallelization Opportunities:
[
  {
    "stage": "Test",
    "potentialParallelActions": [
      "UnitTest",
      "IntegrationTest"
    ]
  }
]

[3] Build Time Reduction Suggestions:
- Focus on optimizing the following actions, as they are identified as top bottlenecks:
- Action 'BuildProject' with average duration of 120.75 seconds.
- Action 'IntegrationTest' with average duration of 60.10 seconds.
- Action 'DeployToStaging' with average duration of 45.10 seconds.
  Consider optimizing the underlying build/test scripts, using more powerful build environments (e.g., larger CodeBuild instances), or splitting large tasks.
General recommendations:
- Ensure CodeBuild projects use appropriate compute types (e.g., `BUILD_GENERAL1_LARGE` for demanding tasks).
- Utilize caching in CodeBuild to speed up dependencies installation.
- Break down monolithic build/test steps into smaller, independent actions.
- Review artifact sizes and consider optimizing them.
- Implement parallel execution for independent tasks within a stage where possible.
```

## Best Practices

*   **Least Privilege**: Ensure the IAM role used by `PipelineOptimizer` has only the necessary permissions to read CodePipeline data.
*   **Regular Analysis**: Integrate `PipelineOptimizer` into your routine to continuously monitor and optimize pipeline performance.
*   **Iterative Improvement**: Apply suggestions incrementally and measure their impact on build times.
*   **Combine with CloudWatch**: Use AWS CloudWatch metrics and logs in conjunction with this tool for deeper insights into action failures and durations.
*   **Infrastructure as Code (IaC)**: Define your pipelines using IaC tools like AWS CloudFormation or Terraform to ensure consistency and easier management.

## License

This project is licensed under the MIT License - see the `LICENSE` file for details. (Note: A `LICENSE` file is not included in this output, but should be created in a real project.)

