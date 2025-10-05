#!/usr/bin/env python3
"""
LambdaFlow - Serverless Job Orchestration Tool

Automate scheduled Lambda functions with CloudWatch Events integration
and comprehensive error handling.

Author: [Your Name]
License: MIT
"""

import argparse
import json
import sys
from typing import Dict, List, Optional
import boto3
from botocore.exceptions import ClientError


class LambdaFlow:
    """Serverless job orchestration manager for AWS Lambda."""
    
    def __init__(self, region: str = 'us-east-1'):
        """
        Initialize LambdaFlow.
        
        Args:
            region: AWS region
        """
        self.lambda_client = boto3.client('lambda', region_name=region)
        self.events_client = boto3.client('events', region_name=region)
        self.iam_client = boto3.client('iam', region_name=region)
        self.region = region
    
    def create_schedule(
        self,
        function_name: str,
        schedule_expression: str,
        rule_name: str,
        description: Optional[str] = None,
        input_data: Optional[Dict] = None,
        enabled: bool = True
    ) -> Dict:
        """
        Create a scheduled execution for a Lambda function.
        
        Args:
            function_name: Name of the Lambda function
            schedule_expression: CloudWatch Events schedule expression
            rule_name: Name for the CloudWatch Events rule
            description: Description of the schedule
            input_data: Optional input data to pass to the function
            enabled: Whether the rule should be enabled
            
        Returns:
            Dictionary containing schedule details
        """
        try:
            # Get Lambda function ARN
            lambda_response = self.lambda_client.get_function(
                FunctionName=function_name
            )
            function_arn = lambda_response['Configuration']['FunctionArn']
            
            # Create CloudWatch Events rule
            print(f"📅 Creating schedule rule: {rule_name}")
            rule_response = self.events_client.put_rule(
                Name=rule_name,
                ScheduleExpression=schedule_expression,
                State='ENABLED' if enabled else 'DISABLED',
                Description=description or f"Scheduled execution for {function_name}"
            )
            
            # Add Lambda permission for EventBridge
            try:
                self.lambda_client.add_permission(
                    FunctionName=function_name,
                    StatementId=f"{rule_name}-permission",
                    Action='lambda:InvokeFunction',
                    Principal='events.amazonaws.com',
                    SourceArn=rule_response['RuleArn']
                )
                print("✅ Lambda permission added")
            except ClientError as e:
                if e.response['Error']['Code'] != 'ResourceConflictException':
                    raise
                print("ℹ️ Permission already exists")
            
            # Add Lambda function as target
            target_input = json.dumps(input_data) if input_data else None
            targets_response = self.events_client.put_targets(
                Rule=rule_name,
                Targets=[{
                    'Id': '1',
                    'Arn': function_arn,
                    'Input': target_input
                }]
            )
            
            if targets_response['FailedEntryCount'] > 0:
                raise Exception(f"Failed to add target: {targets_response['FailedEntries']}")
            
            print(f"✅ Schedule created successfully: {rule_name}")
            
            return {
                'success': True,
                'rule_name': rule_name,
                'rule_arn': rule_response['RuleArn'],
                'function_name': function_name,
                'schedule': schedule_expression,
                'enabled': enabled
            }
            
        except ClientError as e:
            error_msg = f"AWS API Error: {e.response['Error']['Message']}"
            print(f"❌ {error_msg}")
            return {'success': False, 'error': error_msg}
        except Exception as e:
            error_msg = f"Error: {str(e)}"
            print(f"❌ {error_msg}")
            return {'success': False, 'error': error_msg}
    
    def list_schedules(self, prefix: Optional[str] = None) -> List[Dict]:
        """
        List all scheduled Lambda executions.
        
        Args:
            prefix: Optional prefix to filter rules
            
        Returns:
            List of schedule dictionaries
        """
        try:
            schedules = []
            
            # List CloudWatch Events rules
            if prefix:
                response = self.events_client.list_rules(NamePrefix=prefix)
            else:
                response = self.events_client.list_rules()
            
            for rule in response['Rules']:
                # Get targets for this rule
                targets_response = self.events_client.list_targets_by_rule(
                    Rule=rule['Name']
                )
                
                for target in targets_response['Targets']:
                    if target['Arn'].split(':')[2] == 'lambda':
                        function_name = target['Arn'].split(':')[-1]
                        
                        schedules.append({
                            'rule_name': rule['Name'],
                            'function_name': function_name,
                            'schedule': rule.get('ScheduleExpression', 'N/A'),
                            'state': rule['State'],
                            'description': rule.get('Description', 'N/A')
                        })
            
            return schedules
            
        except Exception as e:
            print(f"⚠️ Error listing schedules: {str(e)}")
            return []
    
    def delete_schedule(self, rule_name: str) -> bool:
        """
        Delete a scheduled Lambda execution.
        
        Args:
            rule_name: Name of the CloudWatch Events rule
            
        Returns:
            True if successful, False otherwise
        """
        try:
            # Remove all targets
            targets_response = self.events_client.list_targets_by_rule(
                Rule=rule_name
            )
            
            if targets_response['Targets']:
                target_ids = [t['Id'] for t in targets_response['Targets']]
                self.events_client.remove_targets(
                    Rule=rule_name,
                    Ids=target_ids
                )
                print(f"✅ Removed {len(target_ids)} target(s)")
            
            # Delete the rule
            self.events_client.delete_rule(Name=rule_name)
            print(f"✅ Deleted schedule: {rule_name}")
            
            return True
            
        except ClientError as e:
            print(f"❌ Error deleting schedule: {e.response['Error']['Message']}")
            return False
        except Exception as e:
            print(f"❌ Error: {str(e)}")
            return False
    
    def enable_schedule(self, rule_name: str) -> bool:
        """Enable a scheduled Lambda execution."""
        try:
            self.events_client.enable_rule(Name=rule_name)
            print(f"✅ Enabled schedule: {rule_name}")
            return True
        except Exception as e:
            print(f"❌ Error enabling schedule: {str(e)}")
            return False
    
    def disable_schedule(self, rule_name: str) -> bool:
        """Disable a scheduled Lambda execution."""
        try:
            self.events_client.disable_rule(Name=rule_name)
            print(f"✅ Disabled schedule: {rule_name}")
            return True
        except Exception as e:
            print(f"❌ Error disabling schedule: {str(e)}")
            return False
    
    def invoke_function(self, function_name: str, payload: Optional[Dict] = None) -> Dict:
        """
        Manually invoke a Lambda function.
        
        Args:
            function_name: Name of the Lambda function
            payload: Optional payload to send
            
        Returns:
            Dictionary containing invocation results
        """
        try:
            print(f"🚀 Invoking function: {function_name}")
            
            response = self.lambda_client.invoke(
                FunctionName=function_name,
                InvocationType='RequestResponse',
                Payload=json.dumps(payload or {})
            )
            
            result = json.loads(response['Payload'].read())
            
            print(f"✅ Function executed successfully")
            
            return {
                'success': True,
                'status_code': response['StatusCode'],
                'result': result
            }
            
        except Exception as e:
            error_msg = f"Error invoking function: {str(e)}"
            print(f"❌ {error_msg}")
            return {'success': False, 'error': error_msg}


def main():
    """Main entry point for CLI."""
    parser = argparse.ArgumentParser(
        description='LambdaFlow - Serverless Job Orchestration',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Create a schedule to run every hour
  python lambdaflow.py create --function my-function --rule hourly-job \\
    --schedule "rate(1 hour)"

  # Create a schedule with cron expression
  python lambdaflow.py create --function backup-db --rule daily-backup \\
    --schedule "cron(0 2 * * ? *)" --description "Daily backup at 2 AM"

  # List all schedules
  python lambdaflow.py list

  # Delete a schedule
  python lambdaflow.py delete --rule hourly-job

  # Invoke a function manually
  python lambdaflow.py invoke --function my-function
        """
    )
    
    parser.add_argument('--region', default='us-east-1', help='AWS region')
    
    subparsers = parser.add_subparsers(dest='command', help='Command to execute')
    
    # Create schedule command
    create_parser = subparsers.add_parser('create', help='Create a new schedule')
    create_parser.add_argument('--function', required=True, help='Lambda function name')
    create_parser.add_argument('--rule', required=True, help='Rule name')
    create_parser.add_argument('--schedule', required=True, help='Schedule expression')
    create_parser.add_argument('--description', help='Schedule description')
    create_parser.add_argument('--input', help='JSON input data')
    create_parser.add_argument('--disabled', action='store_true', help='Create disabled')
    
    # List schedules command
    list_parser = subparsers.add_parser('list', help='List all schedules')
    list_parser.add_argument('--prefix', help='Filter by rule name prefix')
    
    # Delete schedule command
    delete_parser = subparsers.add_parser('delete', help='Delete a schedule')
    delete_parser.add_argument('--rule', required=True, help='Rule name to delete')
    
    # Enable schedule command
    enable_parser = subparsers.add_parser('enable', help='Enable a schedule')
    enable_parser.add_argument('--rule', required=True, help='Rule name to enable')
    
    # Disable schedule command
    disable_parser = subparsers.add_parser('disable', help='Disable a schedule')
    disable_parser.add_argument('--rule', required=True, help='Rule name to disable')
    
    # Invoke function command
    invoke_parser = subparsers.add_parser('invoke', help='Invoke a Lambda function')
    invoke_parser.add_argument('--function', required=True, help='Function name')
    invoke_parser.add_argument('--payload', help='JSON payload')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    # Initialize LambdaFlow
    flow = LambdaFlow(region=args.region)
    
    # Execute command
    if args.command == 'create':
        input_data = json.loads(args.input) if args.input else None
        result = flow.create_schedule(
            function_name=args.function,
            schedule_expression=args.schedule,
            rule_name=args.rule,
            description=args.description,
            input_data=input_data,
            enabled=not args.disabled
        )
        
        if result['success']:
            print("\n" + "="*50)
            print("✅ Schedule Created Successfully")
            print("="*50)
            print(f"Rule Name:     {result['rule_name']}")
            print(f"Function:      {result['function_name']}")
            print(f"Schedule:      {result['schedule']}")
            print(f"Status:        {'Enabled' if result['enabled'] else 'Disabled'}")
            print("="*50)
    
    elif args.command == 'list':
        schedules = flow.list_schedules(prefix=args.prefix)
        
        if schedules:
            print("\n" + "="*80)
            print("📅 Scheduled Lambda Functions")
            print("="*80)
            print(f"{'Rule Name':<25} {'Function':<20} {'Schedule':<20} {'State':<10}")
            print("-"*80)
            for schedule in schedules:
                print(f"{schedule['rule_name']:<25} {schedule['function_name']:<20} "
                      f"{schedule['schedule']:<20} {schedule['state']:<10}")
            print("="*80)
            print(f"Total: {len(schedules)} schedule(s)")
        else:
            print("No schedules found.")
    
    elif args.command == 'delete':
        flow.delete_schedule(args.rule)
    
    elif args.command == 'enable':
        flow.enable_schedule(args.rule)
    
    elif args.command == 'disable':
        flow.disable_schedule(args.rule)
    
    elif args.command == 'invoke':
        payload = json.loads(args.payload) if args.payload else None
        result = flow.invoke_function(args.function, payload)
        
        if result['success']:
            print("\n" + "="*50)
            print("✅ Function Invocation Result")
            print("="*50)
            print(f"Status Code: {result['status_code']}")
            print(f"Result: {json.dumps(result['result'], indent=2)}")
            print("="*50)


if __name__ == '__main__':
    main()
