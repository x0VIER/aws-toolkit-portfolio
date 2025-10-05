
import argparse
import json
import os
import boto3
from botocore.exceptions import ClientError

# Initialize AWS clients
sns_client = boto3.client('sns')
lambda_client = boto3.client('lambda')
ssm_client = boto3.client('ssm')

def create_sns_topic(topic_name, display_name):
    """
    Creates an SNS topic if it doesn't exist.

    Args:
        topic_name (str): The name of the SNS topic.
        display_name (str): The display name for the SNS topic.

    Returns:
        str: The ARN of the created or existing SNS topic.
    """
    try:
        response = sns_client.create_topic(Name=topic_name, Attributes={'DisplayName': display_name})
        print(f"SNS Topic '{topic_name}' created or already exists: {response['TopicArn']}")
        return response['TopicArn']
    except ClientError as e:
        print(f"Error creating SNS topic: {e}")
        raise

def subscribe_sns_topic(topic_arn, protocol, endpoint):
    """
    Subscribes an endpoint to an SNS topic.

    Args:
        topic_arn (str): The ARN of the SNS topic.
        protocol (str): The protocol for the subscription (e.g., 'email', 'sms', 'lambda').
        endpoint (str): The endpoint to subscribe (e.g., email address, phone number, Lambda ARN).

    Returns:
        str: The ARN of the subscription.
    """
    try:
        response = sns_client.subscribe(TopicArn=topic_arn, Protocol=protocol, Endpoint=endpoint)
        print(f"Subscribed {endpoint} to SNS topic {topic_arn}. Subscription ARN: {response['SubscriptionArn']}")
        return response['SubscriptionArn']
    except ClientError as e:
        print(f"Error subscribing to SNS topic: {e}")
        raise

def publish_sns_message(topic_arn, subject, message):
    """
    Publishes a message to an SNS topic.

    Args:
        topic_arn (str): The ARN of the SNS topic.
        subject (str): The subject of the message.
        message (str): The body of the message.
    """
    try:
        sns_client.publish(TopicArn=topic_arn, Subject=subject, Message=message)
        print(f"Message published to SNS topic {topic_arn}")
    except ClientError as e:
        print(f"Error publishing message to SNS topic: {e}")
        raise

def create_lambda_function(function_name, runtime, role_arn, handler, zip_file_path, description):
    """
    Creates an AWS Lambda function.

    Args:
        function_name (str): The name of the Lambda function.
        runtime (str): The runtime for the Lambda function (e.g., 'python3.9').
        role_arn (str): The ARN of the IAM role for the Lambda function.
        handler (str): The handler function (e.g., 'main.handler').
        zip_file_path (str): The path to the deployment package zip file.
        description (str): A description for the Lambda function.

    Returns:
        dict: The response from the create_function API call.
    """
    try:
        with open(zip_file_path, 'rb') as f:
            zipped_code = f.read()

        response = lambda_client.create_function(
            FunctionName=function_name,
            Runtime=runtime,
            Role=role_arn,
            Handler=handler,
            Code={'ZipFile': zipped_code},
            Description=description,
            Timeout=30,
            MemorySize=128
        )
        print(f"Lambda function '{function_name}' created: {response['FunctionArn']}")
        return response
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceConflictException':
            print(f"Lambda function '{function_name}' already exists. Skipping creation.")
            return lambda_client.get_function(FunctionName=function_name)
        print(f"Error creating Lambda function: {e}")
        raise

def add_lambda_permission(function_name, statement_id, action, principal, source_arn):
    """
    Adds a permission to the resource policy of a Lambda function.

    Args:
        function_name (str): The name of the Lambda function.
        statement_id (str): A statement identifier.
        action (str): The API action for which to grant permissions (e.g., 'lambda:InvokeFunction').
        principal (str): The AWS service or account that grants permission (e.g., 'sns.amazonaws.com').
        source_arn (str): The ARN of the source that is invoking the function.
    """
    try:
        lambda_client.add_permission(
            FunctionName=function_name,
            StatementId=statement_id,
            Action=action,
            Principal=principal,
            SourceArn=source_arn
        )
        print(f"Permission added to Lambda function '{function_name}' for source '{source_arn}'")
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceConflictException':
            print(f"Permission already exists for Lambda function '{function_name}' and source '{source_arn}'. Skipping.")
        else:
            print(f"Error adding permission to Lambda function: {e}")
            raise

def put_event_rule(rule_name, event_pattern, description, state='ENABLED'):
    """
    Creates or updates an EventBridge rule.

    Args:
        rule_name (str): The name of the rule.
        event_pattern (str): The event pattern for the rule (JSON string).
        description (str): A description for the rule.
        state (str): The state of the rule ('ENABLED' or 'DISABLED').

    Returns:
        str: The ARN of the rule.
    """
    try:
        response = boto3.client('events').put_rule(
            Name=rule_name,
            EventPattern=event_pattern,
            Description=description,
            State=state
        )
        print(f"EventBridge rule '{rule_name}' created/updated: {response['RuleArn']}")
        return response['RuleArn']
    except ClientError as e:
        print(f"Error creating/updating EventBridge rule: {e}")
        raise

def put_event_target(rule_name, target_id, arn, input_transformer=None):
    """
    Adds a target to an EventBridge rule.

    Args:
        rule_name (str): The name of the rule.
        target_id (str): The ID of the target.
        arn (str): The ARN of the target (e.g., Lambda function ARN).
        input_transformer (dict, optional): An InputTransformer object to customize the event content.
    """
    try:
        targets = [{'Id': target_id, 'Arn': arn}]
        if input_transformer:
            targets[0]['InputTransformer'] = input_transformer

        boto3.client('events').put_targets(
            Rule=rule_name,
            Targets=targets
        )
        print(f"Target '{target_id}' added to EventBridge rule '{rule_name}'")
    except ClientError as e:
        print(f"Error adding target to EventBridge rule: {e}")
        raise

def create_ops_item(source, title, description, severity, category, dedupe_string=None):
    """
    Creates an OpsItem in AWS Systems Manager OpsCenter.

    Args:
        source (str): The origin of the OpsItem, typically an AWS service or application.
        title (str): The title of the OpsItem.
        description (str): The description of the OpsItem.
        severity (str): The severity of the OpsItem (e.g., '1', '2', '3', '4', '5').
        category (str): The category of the OpsItem (e.g., 'Availability', 'Performance').
        dedupe_string (str, optional): A string used to identify and deduplicate similar OpsItems.

    Returns:
        str: The ID of the created OpsItem.
    """
    try:
        params = {
            'Source': source,
            'Title': title,
            'Description': description,
            'Severity': severity,
            'Category': category
        }
        if dedupe_string:
            params['OpsItemDeduplicationString'] = dedupe_string

        response = ssm_client.create_ops_item(**params)
        print(f"OpsItem created: {response['OpsItemId']}")
        return response['OpsItemId']
    except ClientError as e:
        print(f"Error creating OpsItem: {e}")
        raise

def main():
    parser = argparse.ArgumentParser(description="AlertManager Pro - Intelligent alert routing and escalation system for CloudWatch alarms.")

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # --- SNS Topic Commands ---
    sns_parser = subparsers.add_parser('sns', help='Manage SNS topics and subscriptions.')
    sns_subparsers = sns_parser.add_subparsers(dest='sns_command', help='SNS commands')

    # Create SNS Topic
    create_topic_parser = sns_subparsers.add_parser('create-topic', help='Create an SNS topic.')
    create_topic_parser.add_argument('--name', required=True, help='Name of the SNS topic.')
    create_topic_parser.add_argument('--display-name', required=True, help='Display name for the SNS topic.')

    # Subscribe SNS Topic
    subscribe_topic_parser = sns_subparsers.add_parser('subscribe-topic', help='Subscribe an endpoint to an SNS topic.')
    subscribe_topic_parser.add_argument('--topic-arn', required=True, help='ARN of the SNS topic.')
    subscribe_topic_parser.add_argument('--protocol', required=True, choices=['email', 'sms', 'lambda', 'sqs', 'http', 'https'], help='Protocol for the subscription.')
    subscribe_topic_parser.add_argument('--endpoint', required=True, help='Endpoint to subscribe (e.g., email address, phone number, Lambda ARN).')

    # Publish SNS Message
    publish_message_parser = sns_subparsers.add_parser('publish-message', help='Publish a message to an SNS topic.')
    publish_message_parser.add_argument('--topic-arn', required=True, help='ARN of the SNS topic.')
    publish_message_parser.add_argument('--subject', required=True, help='Subject of the message.')
    publish_message_parser.add_argument('--message', required=True, help='Body of the message.')

    # --- Lambda Function Commands ---
    lambda_parser = subparsers.add_parser('lambda', help='Manage Lambda functions.')
    lambda_subparsers = lambda_parser.add_subparsers(dest='lambda_command', help='Lambda commands')

    # Create Lambda Function
    create_lambda_parser = lambda_subparsers.add_parser('create-function', help='Create a Lambda function.')
    create_lambda_parser.add_argument('--name', required=True, help='Name of the Lambda function.')
    create_lambda_parser.add_argument('--runtime', default='python3.9', help='Runtime for the Lambda function (default: python3.9).')
    create_lambda_parser.add_argument('--role-arn', required=True, help='ARN of the IAM role for the Lambda function.')
    create_lambda_parser.add_argument('--handler', default='lambda_function.handler', help='Handler function (default: lambda_function.handler).')
    create_lambda_parser.add_argument('--zip-file', required=True, help='Path to the deployment package zip file.')
    create_lambda_parser.add_argument('--description', default='AlertManager Pro Lambda function', help='Description for the Lambda function.')

    # Add Lambda Permission
    add_permission_parser = lambda_subparsers.add_parser('add-permission', help='Add permission to a Lambda function.')
    add_permission_parser.add_argument('--function-name', required=True, help='Name of the Lambda function.')
    add_permission_parser.add_argument('--statement-id', required=True, help='Statement ID for the permission.')
    add_permission_parser.add_argument('--action', default='lambda:InvokeFunction', help='API action (default: lambda:InvokeFunction).')
    add_permission_parser.add_argument('--principal', required=True, help='AWS service or account that grants permission (e.g., sns.amazonaws.com).')
    add_permission_parser.add_argument('--source-arn', required=True, help='ARN of the source invoking the function.')

    # --- EventBridge Commands ---
    eventbridge_parser = subparsers.add_parser('eventbridge', help='Manage EventBridge rules and targets.')
    eventbridge_subparsers = eventbridge_parser.add_subparsers(dest='eventbridge_command', help='EventBridge commands')

    # Put Event Rule
    put_rule_parser = eventbridge_subparsers.add_parser('put-rule', help='Create or update an EventBridge rule.')
    put_rule_parser.add_argument('--name', required=True, help='Name of the rule.')
    put_rule_parser.add_argument('--event-pattern', required=True, help='Event pattern for the rule (JSON string).')
    put_rule_parser.add_argument('--description', default='EventBridge rule for AlertManager Pro', help='Description for the rule.')
    put_rule_parser.add_argument('--state', default='ENABLED', choices=['ENABLED', 'DISABLED'], help='State of the rule (default: ENABLED).')

    # Put Event Target
    put_target_parser = eventbridge_subparsers.add_parser('put-target', help='Add a target to an EventBridge rule.')
    put_target_parser.add_argument('--rule-name', required=True, help='Name of the rule.')
    put_target_parser.add_argument('--target-id', required=True, help='ID of the target.')
    put_target_parser.add_argument('--arn', required=True, help='ARN of the target.')
    put_target_parser.add_argument('--input-transformer', type=json.loads, help='InputTransformer object as JSON string.')

    # --- OpsCenter Commands ---
    opscenter_parser = subparsers.add_parser('opscenter', help='Manage AWS Systems Manager OpsItems.')
    opscenter_subparsers = opscenter_parser.add_subparsers(dest='opscenter_command', help='OpsCenter commands')

    # Create OpsItem
    create_opsitem_parser = opscenter_subparsers.add_parser('create-opsitem', help='Create an OpsItem.')
    create_opsitem_parser.add_argument('--source', required=True, help='Origin of the OpsItem.')
    create_opsitem_parser.add_argument('--title', required=True, help='Title of the OpsItem.')
    create_opsitem_parser.add_argument('--description', required=True, help='Description of the OpsItem.')
    create_opsitem_parser.add_argument('--severity', required=True, choices=['1', '2', '3', '4', '5'], help='Severity of the OpsItem (1-5).')
    create_opsitem_parser.add_argument('--category', required=True, help='Category of the OpsItem.')
    create_opsitem_parser.add_argument('--dedupe-string', help='Deduplication string for the OpsItem.')

    args = parser.parse_args()

    if args.command == 'sns':
        if args.sns_command == 'create-topic':
            create_sns_topic(args.name, args.display_name)
        elif args.sns_command == 'subscribe-topic':
            subscribe_sns_topic(args.topic_arn, args.protocol, args.endpoint)
        elif args.sns_command == 'publish-message':
            publish_sns_message(args.topic_arn, args.subject, args.message)
    elif args.command == 'lambda':
        if args.lambda_command == 'create-function':
            # For simplicity, this script assumes the zip file exists locally.
            # In a real-world scenario, you might upload to S3 first.
            if not os.path.exists(args.zip_file):
                print(f"Error: Lambda deployment package '{args.zip_file}' not found.")
                exit(1)
            create_lambda_function(args.name, args.runtime, args.role_arn, args.handler, args.zip_file, args.description)
        elif args.lambda_command == 'add-permission':
            add_lambda_permission(args.function_name, args.statement_id, args.action, args.principal, args.source_arn)
    elif args.command == 'eventbridge':
        if args.eventbridge_command == 'put-rule':
            put_event_rule(args.name, args.event_pattern, args.description, args.state)
        elif args.eventbridge_command == 'put-target':
            put_event_target(args.rule_name, args.target_id, args.arn, args.input_transformer)
    elif args.command == 'opscenter':
        if args.opscenter_command == 'create-opsitem':
            create_ops_item(args.source, args.title, args.description, args.severity, args.category, args.dedupe_string)
    else:
        parser.print_help()

if __name__ == '__main__':
    main()

