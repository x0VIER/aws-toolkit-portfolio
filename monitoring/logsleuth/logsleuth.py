
import argparse
import boto3
import datetime
import json
import re
import sys

class LogSleuth:
    """
    LogSleuth provides intelligent log analysis for AWS CloudWatch and CloudTrail.
    It identifies patterns, errors, and anomalies using advanced search algorithms.
    """

    def __init__(self, region_name=None):
        """
        Initializes the LogSleuth client.

        Args:
            region_name (str, optional): The AWS region to connect to. If None, uses the default region
                                         configured in the AWS CLI or environment variables.
        """
        try:
            self.logs_client = boto3.client('logs', region_name=region_name)
            self.cloudtrail_client = boto3.client('cloudtrail', region_name=region_name)
            self.region_name = region_name
        except Exception as e:
            print(f"Error initializing AWS clients: {e}", file=sys.stderr)
            sys.exit(1)

    def _convert_timestamp_to_milliseconds(self, timestamp_str):
        """
        Converts a human-readable timestamp string to milliseconds since epoch.

        Args:
            timestamp_str (str): Timestamp string (e.g., '2023-01-01 10:00:00' or '1h ago').

        Returns:
            int: Timestamp in milliseconds.

        Raises:
            ValueError: If the timestamp format is invalid.
        """
        if timestamp_str.endswith('h ago'):
            hours = int(timestamp_str[:-5])
            dt = datetime.datetime.now() - datetime.timedelta(hours=hours)
        elif timestamp_str.endswith('m ago'):
            minutes = int(timestamp_str[:-5])
            dt = datetime.datetime.now() - datetime.timedelta(minutes=minutes)
        elif timestamp_str.endswith('d ago'):
            days = int(timestamp_str[:-5])
            dt = datetime.datetime.now() - datetime.timedelta(days=days)
        else:
            try:
                dt = datetime.datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')
            except ValueError:
                raise ValueError("Invalid timestamp format. Use 'YYYY-MM-DD HH:MM:SS', 'Xh ago', 'Xm ago', or 'Xd ago'.")
        return int(dt.timestamp() * 1000)

    def filter_cloudwatch_logs(self, log_group_name, start_time=None, end_time=None, filter_pattern=None,
                               limit=100, log_stream_names=None):
        """
        Filters and retrieves log events from a specified CloudWatch log group.

        Args:
            log_group_name (str): The name of the CloudWatch log group.
            start_time (str, optional): Start time for filtering (e.g., '2023-01-01 10:00:00', '1h ago').
            end_time (str, optional): End time for filtering (e.g., '2023-01-01 11:00:00', '5m ago').
            filter_pattern (str, optional): The filter pattern to apply.
            limit (int, optional): The maximum number of log events to return. Defaults to 100.
            log_stream_names (list, optional): List of log stream names to filter by.

        Returns:
            list: A list of dictionaries, each representing a log event.
        """
        params = {
            'logGroupName': log_group_name,
            'limit': limit
        }

        if start_time:
            try:
                params['startTime'] = self._convert_timestamp_to_milliseconds(start_time)
            except ValueError as e:
                print(f"Error with start_time: {e}", file=sys.stderr)
                return []
        if end_time:
            try:
                params['endTime'] = self._convert_timestamp_to_milliseconds(end_time)
            except ValueError as e:
                print(f"Error with end_time: {e}", file=sys.stderr)
                return []
        if filter_pattern:
            params['filterPattern'] = filter_pattern
        if log_stream_names:
            params['logStreamNames'] = log_stream_names

        all_events = []
        try:
            while True:
                response = self.logs_client.filter_log_events(**params)
                all_events.extend(response.get('events', []))
                next_token = response.get('nextToken')
                if not next_token or len(all_events) >= limit:
                    break
                params['nextToken'] = next_token
                if len(all_events) >= limit:
                    break
        except self.logs_client.exceptions.ResourceNotFoundException:
            print(f"Error: Log group '{log_group_name}' not found.", file=sys.stderr)
            return []
        except Exception as e:
            print(f"Error filtering CloudWatch logs: {e}", file=sys.stderr)
            return []

        return all_events[:limit]

    def analyze_cloudwatch_logs(self, log_group_name, start_time=None, end_time=None, filter_pattern=None,
                                 limit=100, keywords=None, regex_pattern=None, log_stream_names=None):
        """
        Analyzes CloudWatch log events for patterns, errors, and anomalies.

        Args:
            log_group_name (str): The name of the CloudWatch log group.
            start_time (str, optional): Start time for filtering.
            end_time (str, optional): End time for filtering.
            filter_pattern (str, optional): CloudWatch filter pattern.
            limit (int, optional): Maximum number of log events to process. Defaults to 100.
            keywords (list, optional): List of keywords to search for within log messages.
            regex_pattern (str, optional): Regular expression pattern to search for within log messages.
            log_stream_names (list, optional): List of log stream names to filter by.

        Returns:
            dict: A dictionary containing analysis results, including matching events, error counts,
                  and anomaly detection (basic).
        """
        print(f"Analyzing CloudWatch logs for group: {log_group_name}")
        events = self.filter_cloudwatch_logs(log_group_name, start_time, end_time, filter_pattern, limit, log_stream_names)

        analysis_results = {
            'total_events_processed': len(events),
            'matching_events': [],
            'error_count': 0,
            'warning_count': 0,
            'anomaly_candidates': []
        }

        error_keywords = ['error', 'exception', 'fail', 'failed', 'denied', 'timeout']
        warning_keywords = ['warn', 'warning', 'deprecated']

        compiled_regex = None
        if regex_pattern:
            try:
                compiled_regex = re.compile(regex_pattern, re.IGNORECASE)
            except re.error as e:
                print(f"Invalid regex pattern '{regex_pattern}': {e}", file=sys.stderr)
                return analysis_results

        for event in events:
            message = event.get('message', '').lower()
            event_timestamp = datetime.datetime.fromtimestamp(event['timestamp'] / 1000).isoformat()
            log_stream_name = event.get('logStreamName', 'N/A')

            is_match = False
            if keywords:
                if any(keyword.lower() in message for keyword in keywords):
                    is_match = True
            if compiled_regex:
                if compiled_regex.search(message):
                    is_match = True

            if is_match:
                analysis_results['matching_events'].append({
                    'timestamp': event_timestamp,
                    'logStreamName': log_stream_name,
                    'message': event.get('message')
                })

            if any(err_kw in message for err_kw in error_keywords):
                analysis_results['error_count'] += 1
                # Simple anomaly detection: flag events with errors that also match specific patterns
                if compiled_regex and compiled_regex.search(message):
                    analysis_results['anomaly_candidates'].append({
                        'timestamp': event_timestamp,
                        'logStreamName': log_stream_name,
                        'message': event.get('message'),
                        'reason': 'Error matching regex'
                    })

            if any(warn_kw in message for warn_kw in warning_keywords):
                analysis_results['warning_count'] += 1

        return analysis_results

    def lookup_cloudtrail_events(self, start_time=None, end_time=None, lookup_attributes=None, limit=50):
        """
        Looks up CloudTrail events.

        Args:
            start_time (str, optional): Start time for filtering (e.g., '2023-01-01 10:00:00', '1h ago').
            end_time (str, optional): End time for filtering (e.g., '2023-01-01 11:00:00', '5m ago').
            lookup_attributes (list, optional): A list of dictionaries, where each dictionary contains
                                                'AttributeKey' and 'AttributeValue' for filtering.
                                                Example: [{'AttributeKey': 'EventName', 'AttributeValue': 'RunInstances'}]
            limit (int, optional): The maximum number of events to return. Defaults to 50.

        Returns:
            list: A list of dictionaries, each representing a CloudTrail event.
        """
        params = {
            'MaxResults': limit
        }

        if start_time:
            try:
                params['StartTime'] = datetime.datetime.fromtimestamp(self._convert_timestamp_to_milliseconds(start_time) / 1000)
            except ValueError as e:
                print(f"Error with start_time: {e}", file=sys.stderr)
                return []
        if end_time:
            try:
                params['EndTime'] = datetime.datetime.fromtimestamp(self._convert_timestamp_to_milliseconds(end_time) / 1000)
            except ValueError as e:
                print(f"Error with end_time: {e}", file=sys.stderr)
                return []
        if lookup_attributes:
            params['LookupAttributes'] = lookup_attributes

        all_events = []
        try:
            while True:
                response = self.cloudtrail_client.lookup_events(**params)
                events = response.get('Events', [])
                all_events.extend(events)
                next_token = response.get('NextToken')
                if not next_token or len(all_events) >= limit:
                    break
                params['NextToken'] = next_token
                if len(all_events) >= limit:
                    break
        except Exception as e:
            print(f"Error looking up CloudTrail events: {e}", file=sys.stderr)
            return []

        return all_events[:limit]

    def analyze_cloudtrail_events(self, start_time=None, end_time=None, lookup_attributes=None, limit=50,
                                  event_name_keywords=None, user_name_keywords=None):
        """
        Analyzes CloudTrail events for suspicious activities or patterns.

        Args:
            start_time (str, optional): Start time for filtering.
            end_time (str, optional): End time for filtering.
            lookup_attributes (list, optional): CloudTrail lookup attributes.
            limit (int, optional): Maximum number of events to process. Defaults to 50.
            event_name_keywords (list, optional): Keywords to search in EventName.
            user_name_keywords (list, optional): Keywords to search in Username.

        Returns:
            dict: A dictionary containing analysis results, including matching events and potential security findings.
        """
        print(f"Analyzing CloudTrail events...")
        events = self.lookup_cloudtrail_events(start_time, end_time, lookup_attributes, limit)

        analysis_results = {
            'total_events_processed': len(events),
            'matching_events': [],
            'suspicious_activities': []
        }

        suspicious_event_names = [
            'DeleteUser', 'DeleteRole', 'DeleteAccessKey', 'DetachUserPolicy', 'DetachGroupPolicy',
            'DetachRolePolicy', 'PutGroupPolicy', 'PutRolePolicy', 'PutUserPolicy', 'UpdateAssumeRolePolicy',
            'ConsoleLogin', 'AssumeRole', 'SwitchRole', 'CreateUser', 'CreateAccessKey'
        ]

        for event in events:
            event_name = event.get('EventName', '').lower()
            user_identity = event.get('CloudTrailEvent', '{}')
            try:
                user_identity_dict = json.loads(user_identity)
                user_name = user_identity_dict.get('userIdentity', {}).get('userName', '').lower()
                event_source = user_identity_dict.get('eventSource', '').lower()
                aws_region = user_identity_dict.get('awsRegion', 'N/A')
                event_time = event.get('EventTime', 'N/A').isoformat()
            except json.JSONDecodeError:
                user_name = ''
                event_source = ''
                aws_region = 'N/A'
                event_time = event.get('EventTime', 'N/A').isoformat()

            is_match = False
            if event_name_keywords:
                if any(keyword.lower() in event_name for keyword in event_name_keywords):
                    is_match = True
            if user_name_keywords:
                if any(keyword.lower() in user_name for keyword in user_name_keywords):
                    is_match = True

            if is_match:
                analysis_results['matching_events'].append({
                    'eventTime': event_time,
                    'eventName': event.get('EventName'),
                    'userName': user_name,
                    'eventSource': event_source,
                    'awsRegion': aws_region,
                    'eventID': event.get('EventId')
                })

            # Basic suspicious activity detection
            if event_name in [s.lower() for s in suspicious_event_names]:
                analysis_results['suspicious_activities'].append({
                    'eventTime': event_time,
                    'eventName': event.get('EventName'),
                    'userName': user_name,
                    'eventSource': event_source,
                    'awsRegion': aws_region,
                    'eventID': event.get('EventId'),
                    'reason': 'Potentially suspicious event name'
                })

        return analysis_results

def main():
    parser = argparse.ArgumentParser(
        description="LogSleuth: Intelligent log analyzer for AWS CloudWatch and CloudTrail."
    )

    parser.add_argument('--region', type=str, help="AWS region (e.g., us-east-1).")

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # CloudWatch Logs sub-parser
    cw_parser = subparsers.add_parser('cloudwatch', help='Analyze AWS CloudWatch Logs.')
    cw_parser.add_argument('--log-group-name', required=True, help='Name of the CloudWatch log group.')
    cw_parser.add_argument('--start-time', help="Start time (e.g., '2023-01-01 10:00:00', '1h ago').")
    cw_parser.add_argument('--end-time', help="End time (e.g., '2023-01-01 11:00:00', '5m ago').")
    cw_parser.add_argument('--filter-pattern', help='CloudWatch filter pattern (e.g., "ERROR").')
    cw_parser.add_argument('--limit', type=int, default=100, help='Maximum number of log events to retrieve.')
    cw_parser.add_argument('--keywords', nargs='+', help='List of keywords to search for in log messages.')
    cw_parser.add_argument('--regex-pattern', help='Regular expression pattern to search for in log messages.')
    cw_parser.add_argument('--log-stream-names', nargs='+', help='List of log stream names to filter by.')

    # CloudTrail Events sub-parser
    ct_parser = subparsers.add_parser('cloudtrail', help='Analyze AWS CloudTrail Events.')
    ct_parser.add_argument('--start-time', help="Start time (e.g., '2023-01-01 10:00:00', '1h ago').")
    ct_parser.add_argument('--end-time', help="End time (e.g., '2023-01-01 11:00:00', '5m ago').")
    ct_parser.add_argument('--attribute-key', help='CloudTrail lookup attribute key (e.g., EventName, Username).')
    ct_parser.add_argument('--attribute-value', help='CloudTrail lookup attribute value.')
    ct_parser.add_argument('--limit', type=int, default=50, help='Maximum number of events to retrieve.')
    ct_parser.add_argument('--event-name-keywords', nargs='+', help='List of keywords to search in EventName.')
    ct_parser.add_argument('--user-name-keywords', nargs='+', help='List of keywords to search in Username.')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    sleuth = LogSleuth(region_name=args.region)

    if args.command == 'cloudwatch':
        if not args.log_group_name:
            print("Error: --log-group-name is required for cloudwatch command.", file=sys.stderr)
            sys.exit(1)

        results = sleuth.analyze_cloudwatch_logs(
            log_group_name=args.log_group_name,
            start_time=args.start_time,
            end_time=args.end_time,
            filter_pattern=args.filter_pattern,
            limit=args.limit,
            keywords=args.keywords,
            regex_pattern=args.regex_pattern,
            log_stream_names=args.log_stream_names
        )
        print(json.dumps(results, indent=2))

    elif args.command == 'cloudtrail':
        lookup_attributes = None
        if args.attribute_key and args.attribute_value:
            lookup_attributes = [{'AttributeKey': args.attribute_key, 'AttributeValue': args.attribute_value}]
        elif args.attribute_key or args.attribute_value:
            print("Error: Both --attribute-key and --attribute-value must be provided together for CloudTrail lookup.", file=sys.stderr)
            sys.exit(1)

        results = sleuth.analyze_cloudtrail_events(
            start_time=args.start_time,
            end_time=args.end_time,
            lookup_attributes=lookup_attributes,
            limit=args.limit,
            event_name_keywords=args.event_name_keywords,
            user_name_keywords=args.user_name_keywords
        )
        print(json.dumps(results, indent=2))

if __name__ == '__main__':
    main()
    
