# TaskOrchestrator

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?style=for-the-badge&logo=python)
![AWS](https://img.shields.io/badge/AWS-Step%20Functions-orange?style=for-the-badge&logo=amazon-aws)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

## Overview

**TaskOrchestrator** is a powerful command-line interface (CLI) tool designed to simplify the management and execution of multi-step workflows on AWS. Leveraging AWS Step Functions, TaskOrchestrator enables developers and operations teams to define, deploy, and monitor complex automated processes with ease. It abstracts away the complexities of direct AWS API interactions, providing a user-friendly interface for orchestrating tasks, managing dependencies, and handling retries and notifications within your AWS environment.

## Key Features

*   **Workflow Definition**: Easily define complex multi-step workflows using the Amazon States Language (ASL) JSON format, which is natively supported by AWS Step Functions.
*   **State Machine Management**: Create, update, and delete AWS Step Functions State Machines directly from your terminal.
*   **Execution Control**: Start new workflow executions with custom input data and monitor their status.
*   **Visibility**: List existing State Machines and their past executions, with optional filtering by status.
*   **Error Handling & Retries**: Benefit from the robust error handling and retry mechanisms built into AWS Step Functions, ensuring resilient workflows.
*   **Notification Support**: Integrate with AWS SNS or other notification services within your Step Functions definitions to get alerts on workflow status changes.
*   **Boto3 Integration**: Built on the official AWS SDK for Python (Boto3) for reliable and secure interaction with AWS services.
*   **Command-Line Interface**: A well-structured `argparse`-based CLI for intuitive operation.

## Installation

### Prerequisites

*   Python 3.8 or higher
*   AWS Account with appropriate IAM permissions to manage Step Functions.
*   AWS CLI configured with credentials. TaskOrchestrator uses the same credentials as Boto3, which typically relies on the AWS CLI configuration (`~/.aws/credentials` and `~/.aws/config`).

### Steps

1.  **Clone the repository** (or download `task_orchestrator.py`):

    ```bash
    git clone https://github.com/your-repo/task-orchestrator.git
    cd task-orchestrator
    ```

2.  **Install dependencies**:

    ```bash
    pip install boto3
    ```

3.  **Make the script executable** (optional, but recommended for easier usage):

    ```bash
    chmod +x task_orchestrator.py
    ```

## Usage Examples

TaskOrchestrator operates via subcommands. Here are some common use cases.

### 1. Create or Update a Workflow (State Machine)

First, you need an AWS Step Functions ASL definition file (e.g., `my_workflow_definition.json`) and an IAM Role ARN that your State Machine will use.

**`my_workflow_definition.json` example:**

```json
{
  "Comment": "A simple Hello World workflow",
  "StartAt": "HelloWorld",
  "States": {
    "HelloWorld": {
      "Type": "Task",
      "Resource": "arn:aws:lambda:REGION:ACCOUNT_ID:function:MyLambdaFunction",
      "End": true
    }
  }
}
```

**Command to create/update:**

```bash
python3 task_orchestrator.py create-workflow \
  --name MySimpleWorkflow \
  --definition-file my_workflow_definition.json \
  --role-arn arn:aws:iam::ACCOUNT_ID:role/StepFunctionsExecutionRole \
  --region us-east-1
```

If `MySimpleWorkflow` already exists, this command will update its definition and role.

### 2. Start a Workflow Execution

```bash
python3 task_orchestrator.py start-workflow \
  --name MySimpleWorkflow \
  --input-data '{"message": "Hello from TaskOrchestrator!"}' \
  --execution-name MyFirstExecution \
  --region us-east-1
```

### 3. Get Workflow Execution Status

Replace `YOUR_EXECUTION_ARN` with the ARN returned from the `start-workflow` command.

```bash
python3 task_orchestrator.py get-execution-status \
  --arn YOUR_EXECUTION_ARN \
  --region us-east-1
```

### 4. List All Workflows (State Machines)

```bash
python3 task_orchestrator.py list-workflows \
  --region us-east-1
```

### 5. List Executions for a Specific Workflow

```bash
python3 task_orchestrator.py list-executions \
  --name MySimpleWorkflow \
  --status SUCCEEDED \
  --region us-east-1
```

### 6. Delete a Workflow (State Machine)

**Use with caution! This action is irreversible.**

```bash
python3 task_orchestrator.py delete-workflow \
  --name MySimpleWorkflow \
  --region us-east-1
```

## Command-Line Options

| Command              | Option            | Description                                                                    | Required | Example                                                                  |
| :------------------- | :---------------- | :----------------------------------------------------------------------------- | :------- | :----------------------------------------------------------------------- |
| `create-workflow`    | `--name`          | Name of the state machine to create.                                           | Yes      | `--name MyNewWorkflow`                                                   |
|                      | `--definition-file` | Path to the ASL JSON definition file.                                          | Yes      | `--definition-file workflow.json`                                        |
|                      | `--role-arn`      | IAM Role ARN for the state machine.                                            | Yes      | `--role-arn arn:aws:iam::...`                                            |
| `update-workflow`    | `--name`          | Name of the state machine to update.                                           | Yes      | `--name MyExistingWorkflow`                                              |
|                      | `--definition-file` | Path to the updated ASL JSON definition file.                                  | Yes      | `--definition-file updated_workflow.json`                                |
|                      | `--role-arn`      | Updated IAM Role ARN for the state machine.                                    | Yes      | `--role-arn arn:aws:iam::...`                                            |
| `delete-workflow`    | `--name`          | Name of the state machine to delete.                                           | Yes      | `--name OldWorkflow`                                                     |
| `start-workflow`     | `--name`          | Name of the state machine to execute.                                          | Yes      | `--name MyWorkflow`                                                      |
|                      | `--input-data`    | JSON input data for the execution.                                             | No       | `--input-data '{"id": "123"}'`                                        |
|                      | `--execution-name`| Unique name for the execution.                                                 | No       | `--execution-name Run-2023-10-27`                                        |
| `get-execution-status` | `--arn`           | ARN of the workflow execution.                                                 | Yes      | `--arn arn:aws:states:us-east-1:123456789012:execution:MyWorkflow:Run-1` |
| `list-workflows`     | (None)            | Lists all state machines.                                                      | No       |                                                                          |
| `list-executions`    | `--name`          | Name of the state machine.                                                     | Yes      | `--name MyWorkflow`                                                      |
|                      | `--status`        | Filter by execution status (e.g., `RUNNING`, `SUCCEEDED`, `FAILED`).           | No       | `--status FAILED`                                                        |
| Global               | `--region`        | AWS region to operate in. Defaults to `us-east-1`.                             | No       | `--region eu-west-1`                                                     |

## Example Output

### Creating a workflow:

```
2023-10-27 10:30:00,123 - INFO - TaskOrchestrator initialized for region: us-east-1
2023-10-27 10:30:00,456 - INFO - Successfully loaded workflow definition from my_workflow_definition.json
2023-10-27 10:30:01,789 - INFO - State Machine 'MySimpleWorkflow' created successfully. ARN: arn:aws:states:us-east-1:123456789012:stateMachine:MySimpleWorkflow
```

### Starting an execution:

```
2023-10-27 10:35:00,123 - INFO - TaskOrchestrator initialized for region: us-east-1
2023-10-27 10:35:00,500 - INFO - Workflow execution 'MyFirstExecution' started for State Machine 'MySimpleWorkflow' (ARN: arn:aws:states:us-east-1:123456789012:execution:MySimpleWorkflow:MyFirstExecution).
```

### Getting execution status:

```json
{
  "executionArn": "arn:aws:states:us-east-1:123456789012:execution:MySimpleWorkflow:MyFirstExecution",
  "stateMachineArn": "arn:aws:states:us-east-1:123456789012:stateMachine:MySimpleWorkflow",
  "name": "MyFirstExecution",
  "status": "SUCCEEDED",
  "startDate": "2023-10-27 10:35:00.000000+00:00",
  "stopDate": "2023-10-27 10:35:05.000000+00:00",
  "input": "{\"message\": \"Hello from TaskOrchestrator!\"}",
  "output": "{\"statusCode\": 200, \"body\": \"Hello from Lambda!\"}"
}
```

## Best Practices

*   **IAM Roles**: Always use the principle of least privilege when creating IAM roles for your Step Functions. Grant only the necessary permissions to interact with other AWS services.
*   **Workflow Definition Versioning**: While TaskOrchestrator updates the State Machine definition, consider implementing a versioning strategy for your ASL definition files in source control to track changes effectively.
*   **Input Validation**: Ensure that the input data provided to your workflows is properly validated, either within your Step Functions definition or in the Lambda functions/services it invokes.
*   **Logging and Monitoring**: Utilize AWS CloudWatch for detailed logging and monitoring of your Step Functions executions. TaskOrchestrator provides basic logging, but CloudWatch offers deeper insights.
*   **Error Handling in Workflows**: Design your Step Functions with robust `Catch` and `Retry` blocks to gracefully handle failures and transient errors within your workflow steps.
*   **Asynchronous Operations**: For long-running tasks, consider using patterns like the [Callback Pattern](https://docs.aws.amazon.com/step-functions/latest/dg/callback-patterns.html) in Step Functions to avoid timeouts and manage external interactions.

## Troubleshooting

*   **`ClientError` - Access Denied**: Ensure the AWS credentials configured for Boto3 (via AWS CLI or environment variables) have sufficient permissions to perform the requested Step Functions actions. Check your IAM policies.
*   **`StateMachineAlreadyExists` on `create-workflow`**: This is handled gracefully by TaskOrchestrator, which will attempt to update the existing State Machine. If you intended to create a new one, choose a unique name.
*   **`FileNotFoundError` for definition file**: Double-check the path to your workflow definition JSON file. Ensure it's correct and the file is readable.
*   **`json.JSONDecodeError`**: Verify that your workflow definition JSON file is syntactically correct. Use a JSON linter or validator.
*   **Workflow execution stuck or failing**: Check the AWS Step Functions console for the specific execution ARN. The console provides detailed execution history, including input, output, and error messages for each step, which is invaluable for debugging.
*   **`State Machine not found`**: Ensure the State Machine name provided in the command matches an existing State Machine in the specified AWS region. Use `list-workflows` to verify.

## License

This project is licensed under the MIT License - see the LICENSE file for details. (Note: A `LICENSE` file is not provided here, but should be created in a real project.)

