
import boto3
import json
import argparse
from datetime import datetime, timedelta
from jinja2 import Environment, FileSystemLoader
import os

class AWSHealthMonitor:
    """
    A class to interact with AWS Health API and retrieve health events.
    """

    def __init__(self, region_name=
'us-east-1'
):
        """
        Initializes the AWSHealthMonitor with a Boto3 Health client.

        Args:
            region_name (str): The AWS region to connect to the Health API.
                               AWS Health API is multi-regional, but a region must be specified.
        """
        try:
            self.client = boto3.client(
'health'
, region_name=region_name)
            print(f"Successfully initialized Boto3 Health client in region: {region_name}")
        except Exception as e:
            print(f"Error initializing Boto3 Health client: {e}")
            raise

    def get_health_events(self, event_type_categories=None, services=None, regions=None, start_time_days_ago=30):
        """
        Retrieves AWS Health events based on specified filters.

        Args:
            event_type_categories (list, optional): A list of event type categories (e.g., 
'issue'
, 
'scheduledChange'
).
            services (list, optional): A list of AWS services (e.g., 
'EC2'
, 
'RDS'
).
            regions (list, optional): A list of AWS regions.
            start_time_days_ago (int): Number of days ago to start looking for events.

        Returns:
            list: A list of dictionaries, each representing an AWS Health event.
        """
        filters = {}
        if event_type_categories:
            filters[
'eventTypeCategories'
] = event_type_categories
        if services:
            filters[
'services'
] = services
        if regions:
            filters[
'regions'
] = regions

        # Filter by start time
        start_time = datetime.now() - timedelta(days=start_time_days_ago)
        filters[
'startTimes'
] = [{
'from'
: start_time}]

        events = []
        next_token = None

        while True:
            try:
                response = self.client.describe_events(
                    filter=filters,
                    nextToken=next_token,
                    maxResults=100  # Fetch up to 100 events at a time
                )
                events.extend(response.get(
'events'
, []))
                next_token = response.get(
'nextToken'
)
                if not next_token:
                    break
            except self.client.exceptions.SubscriptionRequiredException:
                print("Error: AWS Health API requires a Business, Enterprise On-Ramp, or Enterprise Support plan.")
                return []
            except Exception as e:
                print(f"Error describing events: {e}")
                return []
        return events

    def get_event_details(self, event_arns):
        """
        Retrieves detailed information for a list of event ARNs.

        Args:
            event_arns (list): A list of AWS Health event ARNs.

        Returns:
            list: A list of dictionaries, each representing detailed information for an event.
        """
        if not event_arns:
            return []

        details = []
        # The API allows up to 10 event ARNs per call for describe_event_details
        for i in range(0, len(event_arns), 10):
            batch_arns = event_arns[i:i + 10]
            try:
                response = self.client.describe_event_details(eventArns=batch_arns)
                details.extend(response.get(
'successfulSet'
, []))
                if response.get(
'failedSet'
):
                    for failed_event in response.get(
'failedSet'
):
                        print(f"Failed to retrieve details for event {failed_event.get(
'eventArn'
)}: {failed_event.get(
'errorMessage'
)}")
            except self.client.exceptions.SubscriptionRequiredException:
                print("Error: AWS Health API requires a Business, Enterprise On-Ramp, or Enterprise Support plan.")
                return []
            except Exception as e:
                print(f"Error describing event details: {e}")
                return []
        return details

    def get_affected_entities(self, event_arns):
        """
        Retrieves affected entities for a list of event ARNs.

        Args:
            event_arns (list): A list of AWS Health event ARNs.

        Returns:
            dict: A dictionary where keys are event ARNs and values are lists of affected entities.
        """
        if not event_arns:
            return {}

        all_entities = {}
        for event_arn in event_arns:
            entities = []
            next_token = None
            while True:
                try:
                    response = self.client.describe_affected_entities(
                        filter={
'eventArns'
: [event_arn]},
                        nextToken=next_token
                    )
                    entities.extend(response.get(
'entities'
, []))
                    next_token = response.get(
'nextToken'
)
                    if not next_token:
                        break
                except self.client.exceptions.SubscriptionRequiredException:
                    print("Error: AWS Health API requires a Business, Enterprise On-Ramp, or Enterprise Support plan.")
                    return {}
                except Exception as e:
                    print(f"Error describing affected entities for {event_arn}: {e}")
                    break
            all_entities[event_arn] = entities
        return all_entities

def generate_dashboard(events_data, output_file=
'health_dashboard.html'
):
    """
    Generates an interactive HTML dashboard from AWS Health event data.

    Args:
        events_data (list): A list of dictionaries containing processed event data.
        output_file (str): The name of the output HTML file.
    """
    template_dir = os.path.dirname(os.path.abspath(__file__))
    env = Environment(loader=FileSystemLoader(template_dir))
    template = env.get_template(
'dashboard_template.html'
)

    unique_services = sorted(list(set([event[
'service'
] for event in events_data])))
    unique_regions = sorted(list(set([event[
'region'
] for event in events_data])))

    rendered_html = template.render(
        events=events_data,
        unique_services=unique_services,
        unique_regions=unique_regions
    )

    with open(output_file, 
'w'
) as f:
        f.write(rendered_html)
    print(f"Interactive dashboard generated at {output_file}")

def main():
    parser = argparse.ArgumentParser(description="AWS HealthRadar: Monitor AWS service health and generate an interactive dashboard.")
    parser.add_argument(
'--region'
, type=str, default=
'us-east-1'
, help=
'AWS region for Health API (default: us-east-1)'
)
    parser.add_argument(
'--event-categories'
, nargs=
'*'
, help=
'Filter by event type categories (e.g., issue scheduledChange)'
)
    parser.add_argument(
'--services'
, nargs=
'*'
, help=
'Filter by AWS services (e.g., EC2 RDS)'
)
    parser.add_argument(
'--time-ago'
, type=int, default=30, help=
'Number of days ago to look for events (default: 30)'
)
    parser.add_argument(
'--output'
, type=str, default=
'health_dashboard.html'
, help=
'Output HTML dashboard filename (default: health_dashboard.html)'
)

    args = parser.parse_args()

    monitor = AWSHealthMonitor(region_name=args.region)

    print(f"\nFetching AWS Health events for the last {args.time_ago} days...")
    events = monitor.get_health_events(
        event_type_categories=args.event_categories,
        services=args.services,
        regions=[args.region] if args.region else None, # Filter by specified region
        start_time_days_ago=args.time_ago
    )

    processed_events = []
    if events:
        print(f"Found {len(events)} events. Retrieving details and affected entities...")
        event_arns = [event[
'eventArn'
] for event in events]
        detailed_events = monitor.get_event_details(event_arns)
        affected_entities_map = monitor.get_affected_entities(event_arns)

        for detail in detailed_events:
            event_data = detail.get(
'event'
, {})
            event_arn = event_data.get(
'arn'
)
            description = detail.get(
'eventDescription'
, {}).get(
'latestDescription'
, 
'No description available.'
)
            
            # Format timestamps for display
            start_time_ts = event_data.get(
'startTime'
)
            end_time_ts = event_data.get(
'endTime'
)
            last_updated_time_ts = event_data.get(
'lastUpdatedTime'
)

            processed_event = {
'arn'
: event_arn,
'service'
: event_data.get(
'service'
),
'region'
: event_data.get(
'region'
),
'eventTypeCategory'
: event_data.get(
'eventTypeCategory'
),
'eventTypeCode'
: event_data.get(
'eventTypeCode'
),
'statusCode'
: event_data.get(
'statusCode'
),
'startTime'
: datetime.fromtimestamp(start_time_ts / 1000).strftime(
'%Y-%m-%d %H:%M:%S'
) if start_time_ts else 
'N/A'
,
'endTime'
: datetime.fromtimestamp(end_time_ts / 1000).strftime(
'%Y-%m-%d %H:%M:%S'
) if end_time_ts else None,
'lastUpdatedTime'
: datetime.fromtimestamp(last_updated_time_ts / 1000).strftime(
'%Y-%m-%d %H:%M:%S'
) if last_updated_time_ts else 
'N/A'
,
'description'
: description,
'affectedEntities'
: affected_entities_map.get(event_arn, [])
            }
            processed_events.append(processed_event)
    else:
        print("No AWS Health events found matching the criteria.")

    if processed_events:
        generate_dashboard(processed_events, args.output)
    else:
        print("No events to generate dashboard. An empty dashboard will be created if output file is specified.")
        # Generate an empty dashboard if no events but output file is specified
        if args.output:
            generate_dashboard([], args.output)

if __name__ == 
'__main__'
:
    main()

