
import boto3
import argparse
from datetime import datetime, timedelta
import json
import sys

class CostVision:
    """
    CostVision provides AWS cost analysis, forecasting, and budget alerting capabilities.
    It leverages AWS Cost Explorer and Budgets APIs to give insights into AWS spending.
    """

    def __init__(self, profile_name=None, region_name=None):
        """
        Initializes the CostVision client.

        Args:
            profile_name (str, optional): The name of the AWS shared credential file profile
                                          to use. Defaults to None, using default credentials.
            region_name (str, optional): The AWS region to use. Defaults to None, using
                                         default region from environment or config.
        """
        try:
            if profile_name and region_name:
                self.session = boto3.Session(profile_name=profile_name, region_name=region_name)
            elif profile_name:
                self.session = boto3.Session(profile_name=profile_name)
            elif region_name:
                self.session = boto3.Session(region_name=region_name)
            else:
                self.session = boto3.Session()

            self.ce_client = self.session.client("ce")
            self.budgets_client = self.session.client("budgets")
            print(f"Successfully initialized AWS session. Region: {self.session.region_name}")
        except Exception as e:
            print(f"Error initializing AWS session: {e}", file=sys.stderr)
            sys.exit(1)

    def get_cost_and_usage(self, start_date, end_date, granularity='MONTHLY', metrics=['UnblendedCost'], group_by=None):
        """
        Retrieves AWS cost and usage data for a specified period.

        Args:
            start_date (str): The start date for the report in 'YYYY-MM-DD' format.
            end_date (str): The end date for the report in 'YYYY-MM-DD' format.
            granularity (str): The granularity of the data. 'DAILY', 'MONTHLY', or 'HOURLY'.
                               Defaults to 'MONTHLY'.
            metrics (list): A list of metrics to retrieve. E.g., ['UnblendedCost', 'UsageQuantity'].
                            Defaults to ['UnblendedCost'].
            group_by (list, optional): A list of dictionaries to group results by.
                                       E.g., [{'Type': 'DIMENSION', 'Key': 'SERVICE'}].
                                       Defaults to None.

        Returns:
            dict: A dictionary containing cost and usage data.
        """
        try:
            params = {
                'TimePeriod': {
                    'Start': start_date,
                    'End': end_date
                },
                'Granularity': granularity,
                'Metrics': metrics
            }
            if group_by:
                params['GroupBy'] = group_by

            response = self.ce_client.get_cost_and_usage(**params)
            return response
        except Exception as e:
            print(f"Error retrieving cost and usage data: {e}", file=sys.stderr)
            return {}

    def get_cost_forecast(self, time_period_start, time_period_end, granularity='MONTHLY', metric='UNBLENDED_COST', prediction_interval_level=80):
        """
        Retrieves AWS cost forecast data.

        Args:
            time_period_start (str): The start date for the forecast in 'YYYY-MM-DD' format.
            time_period_end (str): The end date for the forecast in 'YYYY-MM-DD' format.
            granularity (str): The granularity of the forecast. 'DAILY', 'MONTHLY', or 'HOURLY'.
                               Defaults to 'MONTHLY'.
            metric (str): The metric to forecast. E.g., 'UNBLENDED_COST', 'USAGE_QUANTITY'.
                          Defaults to 'UNBLENDED_COST'.
            prediction_interval_level (int): The level of the prediction interval. 0-100.
                                             Defaults to 80.

        Returns:
            dict: A dictionary containing cost forecast data.
        """
        try:
            response = self.ce_client.get_cost_forecast(
                TimePeriod={
                    'Start': time_period_start,
                    'End': time_period_end
                },
                Metric=metric,
                Granularity=granularity,
                PredictionIntervalLevel=prediction_interval_level
            )
            return response
        except Exception as e:
            print(f"Error retrieving cost forecast: {e}", file=sys.stderr)
            return {}

    def list_budgets(self, account_id=None):
        """
        Lists existing AWS budgets for a given account.

        Args:
            account_id (str, optional): The AWS account ID. If None, attempts to infer from session.

        Returns:
            list: A list of budget dictionaries.
        """
        try:
            if not account_id:
                # Attempt to get account ID from STS
                sts_client = self.session.client('sts')
                account_id = sts_client.get_caller_identity()['Account']

            response = self.budgets_client.describe_budgets(AccountId=account_id)
            return response.get('Budgets', [])
        except Exception as e:
            print(f"Error listing budgets: {e}", file=sys.stderr)
            return []

    def create_budget(self, account_id, budget_name, budget_amount, budget_type='COST', time_unit='MONTHLY', 
                      cost_filters=None, notifications=None):
        """
        Creates a new AWS budget.

        Args:
            account_id (str): The AWS account ID.
            budget_name (str): The name of the budget.
            budget_amount (str): The amount of the budget (e.g., '100.00').
            budget_type (str): The type of budget. 'COST', 'USAGE', 'RI_UTILIZATION', or 'RI_COVERAGE'.
                               Defaults to 'COST'.
            time_unit (str): The time unit for the budget. 'DAILY', 'MONTHLY', 'QUARTERLY', or 'ANNUALLY'.
                             Defaults to 'MONTHLY'.
            cost_filters (dict, optional): A dictionary of filters for the budget.
                                           E.g., {'Service': ['Amazon Elastic Compute Cloud - Compute']}.
                                           Defaults to None.
            notifications (list, optional): A list of notification dictionaries.
                                            E.g., [{'NotificationType': 'ACTUAL', 'ComparisonOperator': 'GREATER_THAN',
                                                   'Threshold': 80, 'ThresholdType': 'PERCENTAGE',
                                                   'SubscriberEmailAddresses': ['user@example.com']}]
                                            Defaults to None.

        Returns:
            bool: True if budget creation was successful, False otherwise.
        """
        try:
            budget = {
                'BudgetName': budget_name,
                'BudgetLimit': {'Amount': budget_amount, 'Unit': 'USD'},
                'BudgetType': budget_type,
                'TimeUnit': time_unit,
            }
            if cost_filters:
                budget['CostFilters'] = cost_filters
            
            notifications_with_subscribers = []
            if notifications:
                for notification in notifications:
                    # Ensure required fields are present for notification
                    if all(k in notification for k in ['NotificationType', 'ComparisonOperator', 'Threshold', 'ThresholdType']):
                        notifications_with_subscribers.append({
                            'Notification': {
                                'NotificationType': notification['NotificationType'],
                                'ComparisonOperator': notification['ComparisonOperator'],
                                'Threshold': notification['Threshold'],
                                'ThresholdType': notification['ThresholdType']
                            },
                            'Subscribers': [{'SubscriptionType': 'EMAIL', 'Address': email} 
                                            for email in notification.get('SubscriberEmailAddresses', [])]
                        })

            response = self.budgets_client.create_budget(
                AccountId=account_id,
                Budget=budget,
                NotificationsWithSubscribers=notifications_with_subscribers
            )
            print(f"Budget '{budget_name}' created successfully.")
            return True
        except Exception as e:
            print(f"Error creating budget '{budget_name}': {e}", file=sys.stderr)
            return False

    def delete_budget(self, account_id, budget_name):
        """
        Deletes an existing AWS budget.

        Args:
            account_id (str): The AWS account ID.
            budget_name (str): The name of the budget to delete.

        Returns:
            bool: True if budget deletion was successful, False otherwise.
        """
        try:
            self.budgets_client.delete_budget(AccountId=account_id, BudgetName=budget_name)
            print(f"Budget '{budget_name}' deleted successfully.")
            return True
        except Exception as e:
            print(f"Error deleting budget '{budget_name}': {e}", file=sys.stderr)
            return False

def main():
    parser = argparse.ArgumentParser(description='CostVision: AWS Cost Analysis and Forecasting Tool.')
    parser.add_argument('--profile', type=str, help='The AWS profile to use from ~/.aws/credentials.')
    parser.add_argument('--region', type=str, help='The AWS region to use (e.g., us-east-1).')

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Cost and Usage command
    cost_usage_parser = subparsers.add_parser('cost-usage', help='Get AWS cost and usage data.')
    cost_usage_parser.add_argument('--start-date', required=True, help='Start date (YYYY-MM-DD).')
    cost_usage_parser.add_argument('--end-date', required=True, help='End date (YYYY-MM-DD).')
    cost_usage_parser.add_argument('--granularity', default='MONTHLY', choices=['DAILY', 'MONTHLY', 'HOURLY'],
                                   help='Granularity of the data.')
    cost_usage_parser.add_argument('--metrics', nargs='+', default=['UnblendedCost'],
                                   help='Metrics to retrieve (e.g., UnblendedCost UsageQuantity).')
    cost_usage_parser.add_argument('--group-by', nargs='+',
                                   help='Dimensions or tags to group by (e.g., SERVICE REGION TAG:Project).')

    # Forecast command
    forecast_parser = subparsers.add_parser('forecast', help='Get AWS cost forecast.')
    forecast_parser.add_argument('--start-date', required=True, help='Start date for forecast (YYYY-MM-DD).')
    forecast_parser.add_argument('--end-date', required=True, help='End date for forecast (YYYY-MM-DD).')
    forecast_parser.add_argument('--granularity', default='MONTHLY', choices=['DAILY', 'MONTHLY', 'HOURLY'],
                                 help='Granularity of the forecast.')
    forecast_parser.add_argument('--metric', default='UNBLENDED_COST', choices=['UNBLENDED_COST', 'USAGE_QUANTITY'],
                                help='Metric to forecast.')
    forecast_parser.add_argument('--prediction-interval', type=int, default=80,
                                 help='Prediction interval level (0-100).')

    # List Budgets command
    list_budgets_parser = subparsers.add_parser('list-budgets', help='List AWS budgets.')
    list_budgets_parser.add_argument('--account-id', type=str, help='AWS Account ID. If not provided, attempts to infer.')

    # Create Budget command
    create_budget_parser = subparsers.add_parser('create-budget', help='Create a new AWS budget.')
    create_budget_parser.add_argument('--account-id', required=True, help='AWS Account ID.')
    create_budget_parser.add_argument('--name', required=True, help='Name of the budget.')
    create_budget_parser.add_argument('--amount', required=True, help='Budget amount (e.g., 100.00).')
    create_budget_parser.add_argument('--type', default='COST', choices=['COST', 'USAGE', 'RI_UTILIZATION', 'RI_COVERAGE'],
                                      help='Type of budget.')
    create_budget_parser.add_argument('--time-unit', default='MONTHLY', choices=['DAILY', 'MONTHLY', 'QUARTERLY', 'ANNUALLY'],
                                     help='Time unit for the budget.')
    create_budget_parser.add_argument('--filters', type=json.loads,
                                     help='JSON string of cost filters (e.g., \'{"Service": ["Amazon EC2"]}\').')
    create_budget_parser.add_argument('--notifications', type=json.loads,
                                     help='JSON string of notifications (e.g., \'[{"NotificationType": "ACTUAL", "ComparisonOperator": "GREATER_THAN", "Threshold": 80, "ThresholdType": "PERCENTAGE", "SubscriberEmailAddresses": ["email@example.com"]}]\').')

    # Delete Budget command
    delete_budget_parser = subparsers.add_parser('delete-budget', help='Delete an AWS budget.')
    delete_budget_parser.add_argument('--account-id', required=True, help='AWS Account ID.')
    delete_budget_parser.add_argument('--name', required=True, help='Name of the budget to delete.')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    cv = CostVision(profile_name=args.profile, region_name=args.region)

    if args.command == 'cost-usage':
        group_by_parsed = []
        if args.group_by:
            for item in args.group_by:
                if ':' in item:
                    group_type, key = item.split(':', 1)
                    group_by_parsed.append({'Type': group_type.upper(), 'Key': key})
                else:
                    group_by_parsed.append({'Type': 'DIMENSION', 'Key': item.upper()})

        response = cv.get_cost_and_usage(args.start_date, args.end_date, args.granularity, args.metrics, group_by_parsed)
        print(json.dumps(response, indent=2))
    elif args.command == 'forecast':
        response = cv.get_cost_forecast(args.start_date, args.end_date, args.granularity, args.metric, args.prediction_interval)
        print(json.dumps(response, indent=2))
    elif args.command == 'list-budgets':
        budgets = cv.list_budgets(args.account_id)
        print(json.dumps(budgets, indent=2))
    elif args.command == 'create-budget':
        cv.create_budget(args.account_id, args.name, args.amount, args.type, args.time_unit, args.filters, args.notifications)
    elif args.command == 'delete-budget':
        cv.delete_budget(args.account_id, args.name)

if __name__ == '__main__':
    main()

