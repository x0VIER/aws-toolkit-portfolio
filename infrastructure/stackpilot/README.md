# StackPilot

![Python](https://img.shields.io/badge/Python-3.8%2B-blue?logo=python&logoColor=white) ![AWS](https://img.shields.io/badge/AWS-CloudFormation-orange?logo=amazon-aws&logoColor=white) ![License](https://img.shields.io/badge/License-MIT-green)

## Overview

StackPilot is a powerful command-line interface (CLI) tool designed to streamline the deployment and management of multi-tier AWS infrastructure using CloudFormation. It allows developers and DevOps engineers to define their entire AWS environment in simple, human-readable YAML configuration files, abstracting away the complexities of direct CloudFormation console or API interactions.

With StackPilot, you can easily deploy, update, and delete complex AWS architectures, ensuring consistency and repeatability across different environments (development, staging, production). It intelligently handles stack dependencies, parameter resolution, and provides real-time status updates, making infrastructure-as-code more accessible and efficient.

## Key Features

*   **Simplified Configuration:** Define your AWS infrastructure using intuitive YAML configuration files.
*   **Multi-Stack Deployment:** Orchestrate the deployment of multiple interdependent CloudFormation stacks.
*   **Dependency Resolution:** Automatically determines the correct deployment and deletion order based on defined stack dependencies.
*   **Cross-Stack Referencing:** Seamlessly pass outputs from one stack as inputs (parameters) to another using `!GetAtt` syntax.
*   **Idempotent Operations:** Supports both initial deployment and updates to existing stacks without manual intervention.
*   **Real-time Status:** Monitors CloudFormation events and provides clear feedback on stack creation, update, and deletion progress.
*   **Comprehensive CLI:** Easy-to-use command-line interface for all operations.
*   **Error Handling:** Robust error handling for AWS API calls and CloudFormation events.
*   **Tagging Support:** Automatically applies project-level and stack-specific tags for better resource organization and cost allocation.

## Installation

### Prerequisites

*   Python 3.8 or higher
*   AWS CLI configured with appropriate credentials and default region. Ensure your AWS credentials have permissions to create, update, and delete CloudFormation stacks and associated resources.

### Steps

1.  **Clone the repository (or download `stackpilot.py`):**

    ```bash
    git clone https://github.com/your-repo/stackpilot.git
    cd stackpilot
    ```

2.  **Install dependencies:**

    ```bash
    pip install boto3 PyYAML
    ```

3.  **Make the script executable (optional, but recommended for easier use):**

    ```bash
    chmod +x stackpilot.py
    ```

    You can then run it using `./stackpilot.py` or add it to your PATH.

## Usage Examples

### 1. Basic Configuration (`stackpilot_config.yaml`)

Create a YAML file defining your stacks. Here's an example for a simple multi-tier application:

```yaml
# stackpilot_config.yaml
project_name: MyWebApp
aws_region: us-east-1

stacks:
  - name: mywebapp-network
    template_path: cloudformation/network.yaml
    parameters:
      VpcCidr: 10.0.0.0/16
      PublicSubnetCidr: 10.0.1.0/24
      PrivateSubnetCidr: 10.0.2.0/24
    tags:
      Environment: Dev

  - name: mywebapp-database
    template_path: cloudformation/database.yaml
    parameters:
      VpcId: !GetAtt mywebapp-network.Outputs.VpcId
      PrivateSubnetId: !GetAtt mywebapp-network.Outputs.PrivateSubnetId
      DbInstanceType: db.t3.micro
    dependencies:
      - mywebapp-network
    tags:
      Environment: Dev

  - name: mywebapp-application
    template_path: cloudformation/application.yaml
    parameters:
      VpcId: !GetAtt mywebapp-network.Outputs.VpcId
      PublicSubnetId: !GetAtt mywebapp-network.Outputs.PublicSubnetId
      DbEndpoint: !GetAtt mywebapp-database.Outputs.DbEndpointAddress
      InstanceType: t3.micro
    dependencies:
      - mywebapp-network
      - mywebapp-database
    tags:
      Environment: Dev
```

**Note:** You will need to create the corresponding CloudFormation template files (e.g., `cloudformation/network.yaml`, `cloudformation/database.yaml`, `cloudformation/application.yaml`) in your project directory.

### 2. Deploying Stacks

To deploy all stacks defined in your configuration file:

```bash
python stackpilot.py deploy -c stackpilot_config.yaml
```

StackPilot will resolve dependencies and deploy stacks in the correct order.

### 3. Updating Stacks

If you modify your CloudFormation templates or the `stackpilot_config.yaml`, simply run the `deploy` command again to apply updates:

```bash
python stackpilot.py deploy -c stackpilot_config.yaml
```

StackPilot will detect changes and perform an `UPDATE_STACK` operation.

### 4. Deleting Stacks

To tear down all stacks defined in your configuration file:

```bash
python stackpilot.py delete -c stackpilot_config.yaml
```

StackPilot will delete stacks in reverse dependency order.

### 5. Getting Stack Status

To check the detailed status of a specific stack:

```bash
python stackpilot.py status -c stackpilot_config.yaml -s mywebapp-network
```

### 6. Listing Managed Stacks

To list all CloudFormation stacks managed by StackPilot under the specified `project_name`:

```bash
python stackpilot.py list -c stackpilot_config.yaml
```

## Command-Line Options

| Option        | Short | Type   | Required | Description                                    |
| :------------ | :---- | :----- | :------- | :--------------------------------------------- |
| `--config`    | `-c`  | string | Yes      | Path to the YAML configuration file.           |
| `--stack-name`| `-s`  | string | No       | Name of the CloudFormation stack (for `status` command). |

### Commands

| Command | Description                                                              |
| :------ | :----------------------------------------------------------------------- |
| `deploy`| Deploys or updates all CloudFormation stacks defined in the config file. |
| `delete`| Deletes all CloudFormation stacks defined in the config file.            |
| `status`| Gets the detailed status of a specific CloudFormation stack.             |
| `list`  | Lists all CloudFormation stacks managed by StackPilot.                   |

## Example Output

```
buntu@sandbox:~ $ python stackpilot.py deploy -c stackpilot_config.yaml

--- Deploying project 'MyWebApp' in region 'us-east-1' ---

Processing stack: mywebapp-network
Creating stack 'mywebapp-network'...
Waiting for stack 'mywebapp-network' to reach CREATE_COMPLETE...
Stack 'mywebapp-network' CREATE_COMPLETE successfully.

Processing stack: mywebapp-database
Creating stack 'mywebapp-database'...
Waiting for stack 'mywebapp-database' to reach CREATE_COMPLETE...
Stack 'mywebapp-database' CREATE_COMPLETE successfully.

Processing stack: mywebapp-application
Creating stack 'mywebapp-application'...
Waiting for stack 'mywebapp-application' to reach CREATE_COMPLETE...
Stack 'mywebapp-application' CREATE_COMPLETE successfully.

--- Project 'MyWebApp' deployment complete ---
```

## Best Practices

*   **Version Control:** Always keep your `stackpilot_config.yaml` and CloudFormation templates under version control (e.g., Git).
*   **Modular Templates:** Break down your infrastructure into smaller, reusable CloudFormation templates (e.g., network, database, application layers).
*   **Parameterize Everything:** Use CloudFormation parameters for values that change between environments or deployments.
*   **Tagging Strategy:** Implement a consistent tagging strategy for all your AWS resources to aid in cost allocation, resource management, and automation.
*   **IAM Permissions:** Grant StackPilot (or the AWS credentials it uses) only the minimum necessary IAM permissions to perform its operations.
*   **Testing:** Test your CloudFormation templates and StackPilot configurations in isolated development environments before deploying to production.
*   **Review Changes:** Before running `deploy` on existing infrastructure, review the potential changes CloudFormation will make (though StackPilot doesn't currently show a change set, this is a general CloudFormation best practice).

## License

This project is licensed under the MIT License - see the LICENSE file for details. (Note: A `LICENSE` file is not included in this response, but should be created for a production-ready tool.)

