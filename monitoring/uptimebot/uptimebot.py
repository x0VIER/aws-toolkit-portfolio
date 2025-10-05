#!/usr/bin/env python3

import argparse
import json
import os
import time
import zipfile
from io import BytesIO

import boto3

# --- Configuration Constants ---
LAMBDA_FUNCTION_NAME = "UptimeBotMonitor"
LAMBDA_HANDLER = "lambda_function.lambda_handler"
LAMBDA_RUNTIME = "python3.9"
LAMBDA_TIMEOUT = 300  # 5 minutes
LAMBDA_MEMORY = 128  # MB
IAM_ROLE_NAME = "UptimeBotLambdaRole"
SNS_TOPIC_NAME = "UptimeBotAlerts"
CLOUDWATCH_RULE_NAME = "UptimeBotScheduler"
CLOUDWATCH_RULE_DESCRIPTION = "Triggers UptimeBot Lambda function periodically"
CLOUDWATCH_SCHEDULE_EXPRESSION = "rate(5 minutes)"  # Every 5 minutes
DYNAMODB_TABLE_NAME = "UptimeBotMonitors"

# --- Boto3 Clients ---
lambda_client = boto3.client("lambda")
iam_client = boto3.client("iam")
sns_client = boto3.client("sns")
events_client = boto3.client("events")
dynamodb_client = boto3.client("dynamodb")


def create_iam_role_and_policy():
    """
    Creates an IAM role for the Lambda function with necessary permissions.
    """
    print(f"Creating IAM role: {IAM_ROLE_NAME}...")
    try:
        assume_role_policy_document = json.dumps({
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {"Service": "lambda.amazonaws.com"},
                    "Action": "sts:AssumeRole",
                }
            ],
        })
        role = iam_client.create_role(
            RoleName=IAM_ROLE_NAME,
            AssumeRolePolicyDocument=assume_role_policy_document,
            Description="IAM role for UptimeBot Lambda function",
        )
        role_arn = role["Role"]["Arn"]
        print(f"IAM role {IAM_ROLE_NAME} created with ARN: {role_arn}")

        # Attach policies
        iam_client.attach_role_policy(
            RoleName=IAM_ROLE_NAME,
            PolicyArn="arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole",
        )
        print("Attached AWSLambdaBasicExecutionRole policy.")

        # Policy for SNS publish, DynamoDB access
        custom_policy_document = json.dumps({
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Action": [
                        "sns:Publish",
                        "dynamodb:GetItem",
                        "dynamodb:PutItem",
                        "dynamodb:UpdateItem",
                        "dynamodb:Scan",
                    ],
                    "Resource": [
                        f"arn:aws:sns:*:{boto3.client('sts').get_caller_identity()['Account']}:{SNS_TOPIC_NAME}",
                        f"arn:aws:dynamodb:*:{boto3.client('sts').get_caller_identity()['Account']}:table/{DYNAMODB_TABLE_NAME}",
                    ],
                }
            ],
        })
        iam_client.put_role_policy(
            RoleName=IAM_ROLE_NAME,
            PolicyName="UptimeBotCustomPolicy",
            PolicyDocument=custom_policy_document,
        )
        print("Attached UptimeBotCustomPolicy for SNS and DynamoDB.")

        # Wait for role to propagate
        time.sleep(10)  # AWS recommends waiting for IAM roles to propagate
        return role_arn
    except iam_client.exceptions.EntityAlreadyExistsException:
        print(f"IAM role {IAM_ROLE_NAME} already exists. Retrieving ARN...")
        role = iam_client.get_role(RoleName=IAM_ROLE_NAME)
        return role["Role"]["Arn"]
    except Exception as e:
        print(f"Error creating/getting IAM role: {e}")
        raise


def create_sns_topic():
    """
    Creates an SNS topic for sending alerts.
    """
    print(f"Creating SNS topic: {SNS_TOPIC_NAME}...")
    try:
        topic = sns_client.create_topic(Name=SNS_TOPIC_NAME)
        topic_arn = topic["TopicArn"]
        print(f"SNS topic {SNS_TOPIC_NAME} created with ARN: {topic_arn}")
        return topic_arn
    except sns_client.exceptions.TopicLimitExceededException:
        print(f"SNS topic {SNS_TOPIC_NAME} already exists. Retrieving ARN...")
        topics = sns_client.list_topics()
        for topic in topics["Topics"]:
            if SNS_TOPIC_NAME in topic["TopicArn"]:
                return topic["TopicArn"]
        raise Exception(f"SNS topic {SNS_TOPIC_NAME} not found despite limit exceeded.")
    except Exception as e:
        print(f"Error creating/getting SNS topic: {e}")
        raise


def create_dynamodb_table():
    """
    Creates a DynamoDB table to store monitoring configurations.
    """
    print(f"Creating DynamoDB table: {DYNAMODB_TABLE_NAME}...")
    try:
        table = dynamodb_client.create_table(
            TableName=DYNAMODB_TABLE_NAME,
            KeySchema=[
                {"AttributeName": "id", "KeyType": "HASH"}  # Partition key
            ],
            AttributeDefinitions=[
                {"AttributeName": "id", "AttributeType": "S"}
            ],
            BillingMode="PAY_PER_REQUEST",  # On-demand capacity
        )
        print(f"DynamoDB table {DYNAMODB_TABLE_NAME} created.")
        # Wait until the table exists
        waiter = dynamodb_client.get_waiter("table_exists")
        waiter.wait(TableName=DYNAMODB_TABLE_NAME)
        print(f"DynamoDB table {DYNAMODB_TABLE_NAME} is active.")
        return table["TableDescription"]["TableArn"]
    except dynamodb_client.exceptions.ResourceInUseException:
        print(f"DynamoDB table {DYNAMODB_TABLE_NAME} already exists.")
        table = dynamodb_client.describe_table(TableName=DYNAMODB_TABLE_NAME)
        return table["Table"]["TableArn"]
    except Exception as e:
        print(f"Error creating/getting DynamoDB table: {e}")
        raise


def create_lambda_package():
    """
    Creates a zip file containing the lambda_function.py for deployment.
    """
    print("Creating Lambda deployment package...")
    try:
        with open("lambda_function.py", "rb") as f:
            lambda_code = f.read()
    except FileNotFoundError:
        print("Error: lambda_function.py not found. Make sure it is in the same directory.")
        raise

    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, False) as zipf:
        zipf.writestr("lambda_function.py", lambda_code)
    zip_buffer.seek(0)
    print("Lambda deployment package created successfully.")
    return zip_buffer.read()


def deploy_lambda_function(role_arn, sns_topic_arn, dynamodb_table_name):
    """
    Deploys the Lambda function or updates it if it already exists.
    """
    print(f"Deploying Lambda function: {LAMBDA_FUNCTION_NAME}...")
    zip_file_content = create_lambda_package()

    environment_variables = {
        "DYNAMODB_TABLE_NAME": dynamodb_table_name,
        "DEFAULT_SNS_TOPIC_ARN": sns_topic_arn,
    }

    try:
        response = lambda_client.create_function(
            FunctionName=LAMBDA_FUNCTION_NAME,
            Runtime=LAMBDA_RUNTIME,
            Role=role_arn,
            Handler=LAMBDA_HANDLER,
            Code={"ZipFile": zip_file_content},
            Timeout=LAMBDA_TIMEOUT,
            MemorySize=LAMBDA_MEMORY,
            Environment={"Variables": environment_variables},
            Publish=True,
        )
        print(f"Lambda function {LAMBDA_FUNCTION_NAME} deployed.")
        return response["FunctionArn"]
    except lambda_client.exceptions.ResourceConflictException:
        print(f"Lambda function {LAMBDA_FUNCTION_NAME} already exists. Updating code...")
        response = lambda_client.update_function_code(
            FunctionName=LAMBDA_FUNCTION_NAME,
            ZipFile=zip_file_content,
            Publish=True,
        )
        lambda_client.update_function_configuration(
            FunctionName=LAMBDA_FUNCTION_NAME,
            Role=role_arn,
            Handler=LAMBDA_HANDLER,
            Runtime=LAMBDA_RUNTIME,
            Timeout=LAMBDA_TIMEOUT,
            MemorySize=LAMBDA_MEMORY,
            Environment={"Variables": environment_variables},
        )
        print(f"Lambda function {LAMBDA_FUNCTION_NAME} updated.")
        return response["FunctionArn"]
    except Exception as e:
        print(f"Error deploying/updating Lambda function: {e}")
        raise


def create_cloudwatch_event_rule(lambda_function_arn):
    """
    Creates a CloudWatch Event Rule to trigger the Lambda function periodically.
    """
    print(f"Creating CloudWatch Event Rule: {CLOUDWATCH_RULE_NAME}...")
    try:
        rule = events_client.put_rule(
            Name=CLOUDWATCH_RULE_NAME,
            ScheduleExpression=CLOUDWATCH_SCHEDULE_EXPRESSION,
            State="ENABLED",
            Description=CLOUDWATCH_RULE_DESCRIPTION,
        )
        print(f"CloudWatch Event Rule {CLOUDWATCH_RULE_NAME} created/updated.")

        # Add permission to Lambda function to be invoked by CloudWatch Events
        try:
            lambda_client.add_permission(
                FunctionName=LAMBDA_FUNCTION_NAME,
                StatementId=f"{LAMBDA_FUNCTION_NAME}-InvokePermission",
                Action="lambda:InvokeFunction",
                Principal="events.amazonaws.com",
                SourceArn=rule["RuleArn"],
            )
            print("Lambda invocation permission added.")
        except lambda_client.exceptions.ResourceConflictException:
            print("Lambda invocation permission already exists.")

        # Add target to the rule
        events_client.put_targets(
            Rule=CLOUDWATCH_RULE_NAME,
            Targets=[
                {
                    "Id": LAMBDA_FUNCTION_NAME,
                    "Arn": lambda_function_arn,
                }
            ],
        )
        print(f"Target added to CloudWatch Event Rule {CLOUDWATCH_RULE_NAME}.")
        return rule["RuleArn"]
    except Exception as e:
        print(f"Error creating/updating CloudWatch Event Rule: {e}")
        raise


def deploy_uptime_bot():
    """
    Deploys all necessary AWS resources for UptimeBot.
    """
    print("\n--- Deploying UptimeBot --- ")
    try:
        role_arn = create_iam_role_and_policy()
        sns_topic_arn = create_sns_topic()
        dynamodb_table_arn = create_dynamodb_table()
        lambda_function_arn = deploy_lambda_function(role_arn, sns_topic_arn, DYNAMODB_TABLE_NAME)
        create_cloudwatch_event_rule(lambda_function_arn)
        print("\nUptimeBot deployment complete!")
        print(f"Lambda Function ARN: {lambda_function_arn}")
        print(f"SNS Topic ARN: {sns_topic_arn}")
        print(f"DynamoDB Table ARN: {dynamodb_table_arn}")
        print(f"CloudWatch Rule Name: {CLOUDWATCH_RULE_NAME}")
    except Exception as e:
        print(f"Deployment failed: {e}")


def delete_uptime_bot():
    """
    Deletes all AWS resources created by UptimeBot.
    """
    print("\n--- Deleting UptimeBot --- ")
    try:
        # Remove CloudWatch Event Rule targets and rule
        print(f"Removing targets from CloudWatch Event Rule {CLOUDWATCH_RULE_NAME}...")
        try:
            events_client.remove_targets(Rule=CLOUDWATCH_RULE_NAME, Ids=[LAMBDA_FUNCTION_NAME])
            print("CloudWatch Event Rule targets removed.")
        except events_client.exceptions.ResourceNotFoundException:
            print("CloudWatch Event Rule targets not found, skipping.")

        print(f"Deleting CloudWatch Event Rule {CLOUDWATCH_RULE_NAME}...")
        try:
            events_client.delete_rule(Name=CLOUDWATCH_RULE_NAME)
            print("CloudWatch Event Rule deleted.")
        except events_client.exceptions.ResourceNotFoundException:
            print("CloudWatch Event Rule not found, skipping.")

        # Remove Lambda permissions
        print(f"Removing Lambda permissions for {LAMBDA_FUNCTION_NAME}...")
        try:
            lambda_client.remove_permission(
                FunctionName=LAMBDA_FUNCTION_NAME,
                StatementId=f"{LAMBDA_FUNCTION_NAME}-InvokePermission",
            )
            print("Lambda invocation permission removed.")
        except lambda_client.exceptions.ResourceNotFoundException:
            print("Lambda invocation permission not found, skipping.")

        # Delete Lambda function
        print(f"Deleting Lambda function {LAMBDA_FUNCTION_NAME}...")
        try:
            lambda_client.delete_function(FunctionName=LAMBDA_FUNCTION_NAME)
            print("Lambda function deleted.")
        except lambda_client.exceptions.ResourceNotFoundException:
            print("Lambda function not found, skipping.")

        # Delete DynamoDB table
        print(f"Deleting DynamoDB table {DYNAMODB_TABLE_NAME}...")
        try:
            dynamodb_client.delete_table(TableName=DYNAMODB_TABLE_NAME)
            print("DynamoDB table deleted.")
            waiter = dynamodb_client.get_waiter("table_not_exists")
            waiter.wait(TableName=DYNAMODB_TABLE_NAME)
            print(f"DynamoDB table {DYNAMODB_TABLE_NAME} is deleted.")
        except dynamodb_client.exceptions.ResourceNotFoundException:
            print("DynamoDB table not found, skipping.")

        # Delete SNS topic
        print(f"Deleting SNS topic {SNS_TOPIC_NAME}...")
        try:
            # Need to get the ARN first as delete_topic requires it
            topics = sns_client.list_topics()
            topic_arn_to_delete = None
            for topic in topics["Topics"]:
                if SNS_TOPIC_NAME in topic["TopicArn"]:
                    topic_arn_to_delete = topic["TopicArn"]
                    break
            if topic_arn_to_delete:
                sns_client.delete_topic(TopicArn=topic_arn_to_delete)
                print("SNS topic deleted.")
            else:
                print("SNS topic not found, skipping.")
        except sns_client.exceptions.ResourceNotFoundException:
            print("SNS topic not found, skipping.")

        # Detach and delete IAM role policy
        print(f"Detaching IAM role policies for {IAM_ROLE_NAME}...")
        try:
            attached_policies = iam_client.list_attached_role_policies(RoleName=IAM_ROLE_NAME)
            for policy in attached_policies["AttachedPolicies"]:
                iam_client.detach_role_policy(RoleName=IAM_ROLE_NAME, PolicyArn=policy["PolicyArn"])
                print(f"Detached policy: {policy['PolicyName']}")

            inline_policies = iam_client.list_role_policies(RoleName=IAM_ROLE_NAME)
            for policy_name in inline_policies["PolicyNames"]:
                iam_client.delete_role_policy(RoleName=IAM_ROLE_NAME, PolicyName=policy_name)
                print(f"Deleted inline policy: {policy_name}")

        except iam_client.exceptions.NoSuchEntityException:
            print("IAM role policies not found, skipping detachment.")

        print(f"Deleting IAM role {IAM_ROLE_NAME}...")
        try:
            iam_client.delete_role(RoleName=IAM_ROLE_NAME)
            print("IAM role deleted.")
        except iam_client.exceptions.NoSuchEntityException:
            print("IAM role not found, skipping.")

        print("\nUptimeBot deletion complete!")
    except Exception as e:
        print(f"Deletion failed: {e}")


def add_monitor(monitor_config_path):
    """
    Adds a new monitor configuration to DynamoDB from a JSON file.
    """
    print(f"\n--- Adding Monitor from {monitor_config_path} ---")
    try:
        with open(monitor_config_path, 'r') as f:
            monitors = json.load(f)

        if not isinstance(monitors, list):
            monitors = [monitors]

        for monitor in monitors:
            monitor_id = monitor.get('id')
            if not monitor_id:
                print("Error: Monitor configuration must have an 'id' field.")
                continue

            # Convert Python dict to DynamoDB item format
            item = json.loads(json.dumps(monitor), parse_float=str)
            for key, value in item.items():
                if isinstance(value, str):
                    item[key] = {'S': value}
                elif isinstance(value, int) or isinstance(value, float):
                    item[key] = {'N': str(value)}
                elif isinstance(value, bool):
                    item[key] = {'BOOL': value}
                # Add other types as needed

            # Initialize state fields if not present
            if 'status' not in item:
                item['status'] = {'S': 'UNKNOWN'}
            if 'last_checked' not in item:
                item['last_checked'] = {'S': '0'}
            if 'consecutive_failures' not in item:
                item['consecutive_failures'] = {'N': '0'}
            if 'alert_threshold' not in item:
                item['alert_threshold'] = {'N': '1'}

            dynamodb_client.put_item(
                TableName=DYNAMODB_TABLE_NAME,
                Item=item
            )
            print(f"Monitor '{monitor_id}' added/updated successfully.")
    except FileNotFoundError:
        print(f"Error: Monitor configuration file not found at {monitor_config_path}")
    except json.JSONDecodeError as e:
        print(f"Error decoding JSON from {monitor_config_path}: {e}")
    except Exception as e:
        print(f"Error adding monitor: {e}")


def remove_monitor(monitor_id):
    """
    Removes a monitor configuration from DynamoDB.
    """
    print(f"\n--- Removing Monitor '{monitor_id}' ---")
    try:
        dynamodb_client.delete_item(
            TableName=DYNAMODB_TABLE_NAME,
            Key={'id': {'S': monitor_id}}
        )
        print(f"Monitor '{monitor_id}' removed successfully.")
    except Exception as e:
        print(f"Error removing monitor '{monitor_id}': {e}")


def list_monitors():
    """
    Lists all configured monitors from DynamoDB.
    """
    print("\n--- Listing Monitors ---")
    try:
        response = dynamodb_client.scan(TableName=DYNAMODB_TABLE_NAME)
        items = response.get('Items', [])
        if not items:
            print("No monitors configured.")
            return

        for item in items:
            # Convert DynamoDB item format back to Python dict for display
            monitor = {}
            for key, value in item.items():
                if 'S' in value:
                    monitor[key] = value['S']
                elif 'N' in value:
                    monitor[key] = value['N']
                elif 'BOOL' in value:
                    monitor[key] = value['BOOL']
            print(json.dumps(monitor, indent=2))
            print("-" * 20)
    except Exception as e:
        print(f"Error listing monitors: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="UptimeBot: Lambda-powered uptime monitoring system."
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Deploy command
    deploy_parser = subparsers.add_parser("deploy", help="Deploy UptimeBot AWS resources.")
    deploy_parser.set_defaults(func=deploy_uptime_bot)

    # Delete command
    delete_parser = subparsers.add_parser("delete", help="Delete UptimeBot AWS resources.")
    delete_parser.set_defaults(func=delete_uptime_bot)

    # Add monitor command
    add_monitor_parser = subparsers.add_parser("add-monitor", help="Add a new monitor configuration.")
    add_monitor_parser.add_argument(
        "--file",
        required=True,
        help="Path to a JSON file containing monitor configuration(s)."
    )
    add_monitor_parser.set_defaults(func=lambda args: add_monitor(args.file))

    # Remove monitor command
    remove_monitor_parser = subparsers.add_parser("remove-monitor", help="Remove an existing monitor configuration.")
    remove_monitor_parser.add_argument(
        "--id",
        required=True,
        help="ID of the monitor to remove."
    )
    remove_monitor_parser.set_defaults(func=lambda args: remove_monitor(args.id))

    # List monitors command
    list_monitors_parser = subparsers.add_parser("list-monitors", help="List all configured monitors.")
    list_monitors_parser.set_defaults(func=list_monitors)

    args = parser.parse_args()

    if hasattr(args, 'func'):
        if args.command in ['add-monitor', 'remove-monitor']:
            args.func(args)
        else:
            args.func()
    else:
        parser.print_help()


if __name__ == "__main__":
    main()

