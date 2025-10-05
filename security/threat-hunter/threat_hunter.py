
import argparse
import json
import logging
import os
from datetime import datetime, timedelta

import boto3
import pandas as pd
from sklearn.ensemble import IsolationForest

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class CloudTrailAnalyzer:
    """
    A class to analyze AWS CloudTrail logs for suspicious activities using anomaly detection.
    """

    def __init__(self, region_name='us-east-1'):
        """
        Initializes the CloudTrailAnalyzer with a specific AWS region.

        Args:
            region_name (str): The AWS region to connect to CloudTrail.
        """
        self.cloudtrail_client = boto3.client('cloudtrail', region_name=region_name)
        self.s3_client = boto3.client('s3', region_name=region_name)
        self.isolation_forest = IsolationForest(random_state=42)
        logging.info(f"CloudTrailAnalyzer initialized for region: {region_name}")

    def _get_cloudtrail_event_history(self, start_time, end_time, lookup_attributes=None, max_results=50):
        """
        Fetches CloudTrail event history within a specified time range.

        Args:
            start_time (datetime): The start time for event lookup.
            end_time (datetime): The end time for event lookup.
            lookup_attributes (list): A list of dictionaries for filtering events.
                                      Example: [{'AttributeKey': 'EventName', 'AttributeValue': 'ConsoleLogin'}]
            max_results (int): The maximum number of events to retrieve per API call.

        Returns:
            list: A list of CloudTrail events.
        """
        events = []
        paginator = self.cloudtrail_client.get_paginator('lookup_events')
        try:
            pages = paginator.paginate(
                StartTime=start_time,
                EndTime=end_time,
                LookupAttributes=lookup_attributes if lookup_attributes else [],
                MaxResults=max_results
            )
            for page in pages:
                events.extend(page['Events'])
            logging.info(f"Fetched {len(events)} events from CloudTrail between {start_time} and {end_time}.")
        except Exception as e:
            logging.error(f"Error fetching CloudTrail events: {e}")
        return events

    def _process_events_for_ml(self, events):
        """
        Processes raw CloudTrail events into a format suitable for ML anomaly detection.
        This is a simplified example. A real-world scenario would involve more sophisticated
        feature engineering (e.g., event frequency, user behavior patterns, geo-location).

        Args:
            events (list): A list of raw CloudTrail events.

        Returns:
            pd.DataFrame: A DataFrame with features for ML.
        """
        if not events:
            return pd.DataFrame()

        processed_data = []
        for event in events:
            cloud_trail_event = json.loads(event['CloudTrailEvent'])
            event_name = cloud_trail_event.get('eventName', 'UNKNOWN')
            user_identity_type = cloud_trail_event.get('userIdentity', {}).get('type', 'UNKNOWN')
            source_ip_address = cloud_trail_event.get('sourceIPAddress', 'UNKNOWN')
            event_source = cloud_trail_event.get('eventSource', 'UNKNOWN')

            # Simple numerical encoding for demonstration
            # In a real scenario, use more robust encoding or embeddings
            processed_data.append({
                'EventName': event_name,
                'UserIdentityType': user_identity_type,
                'SourceIPAddress': source_ip_address,
                'EventSource': event_source,
                'EventTime': pd.to_datetime(event['EventTime'])
            })

        df = pd.DataFrame(processed_data)
        if df.empty:
            return df

        # For anomaly detection, we need numerical features. This is a very basic example.
        # A more advanced approach would involve one-hot encoding, frequency counts, etc.
        df['EventName_encoded'] = df['EventName'].astype('category').cat.codes
        df['UserIdentityType_encoded'] = df['UserIdentityType'].astype('category').cat.codes
        df['EventSource_encoded'] = df['EventSource'].astype('category').cat.codes

        # Drop original categorical columns and non-numerical ones not used for ML
        ml_df = df[['EventName_encoded', 'UserIdentityType_encoded', 'EventSource_encoded']]
        return ml_df

    def detect_anomalies(self, events_df):
        """
        Detects anomalies in the processed event data using Isolation Forest.

        Args:
            events_df (pd.DataFrame): DataFrame of processed events with numerical features.

        Returns:
            pd.Series: Anomaly scores for each event.
        """
        if events_df.empty:
            logging.info("No events to analyze for anomalies.")
            return pd.Series()

        try:
            self.isolation_forest.fit(events_df)
            anomaly_scores = self.isolation_forest.decision_function(events_df)
            logging.info(f"Anomaly detection performed on {len(events_df)} events.")
            return pd.Series(anomaly_scores, index=events_df.index)
        except Exception as e:
            logging.error(f"Error during anomaly detection: {e}")
            return pd.Series()

    def analyze_cloudtrail_logs(self, days_back=7, event_name=None, user_name=None, min_anomaly_score=-0.1):
        """
        Main function to fetch, process, and analyze CloudTrail logs for anomalies.

        Args:
            days_back (int): Number of days to look back for CloudTrail events.
            event_name (str, optional): Filter events by a specific event name.
            user_name (str, optional): Filter events by a specific user name.
            min_anomaly_score (float): Threshold for anomaly score. Lower values indicate higher anomaly.

        Returns:
            pd.DataFrame: DataFrame of potentially anomalous events.
        """
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=days_back)

        lookup_attributes = []
        if event_name:
            lookup_attributes.append({'AttributeKey': 'EventName', 'AttributeValue': event_name})
        if user_name:
            lookup_attributes.append({'AttributeKey': 'Username', 'AttributeValue': user_name})

        logging.info(f"Fetching CloudTrail events from {start_time} to {end_time}...")
        raw_events = self._get_cloudtrail_event_history(start_time, end_time, lookup_attributes)

        if not raw_events:
            logging.warning("No CloudTrail events found for the specified criteria.")
            return pd.DataFrame()

        # Convert raw events to a DataFrame for easier manipulation and to preserve original event data
        events_df_full = pd.DataFrame([json.loads(e['CloudTrailEvent']) for e in raw_events])
        events_df_full['EventTime'] = pd.to_datetime([e['EventTime'] for e in raw_events])

        ml_features_df = self._process_events_for_ml(raw_events)

        if ml_features_df.empty:
            logging.warning("No suitable features extracted for ML analysis.")
            return pd.DataFrame()

        anomaly_scores = self.detect_anomalies(ml_features_df)

        if anomaly_scores.empty:
            return pd.DataFrame()

        # Add anomaly scores back to the full events DataFrame
        events_df_full['AnomalyScore'] = anomaly_scores

        # Filter for anomalous events
        anomalous_events = events_df_full[events_df_full['AnomalyScore'] < min_anomaly_score].sort_values(by='AnomalyScore')

        logging.info(f"Found {len(anomalous_events)} potentially anomalous events.")
        return anomalous_events

def main():
    """
    Main function to parse arguments and run the CloudTrail anomaly detection.
    """
    parser = argparse.ArgumentParser(
        description="ThreatHunter: CloudTrail log analyzer with ML-powered anomaly detection."
    )
    parser.add_argument('--region', type=str, default='us-east-1',
                        help='AWS region to analyze CloudTrail logs from (default: us-east-1)')
    parser.add_argument('--days-back', type=int, default=7,
                        help='Number of days to look back for CloudTrail events (default: 7)')
    parser.add_argument('--event-name', type=str,
                        help='Filter events by a specific event name (e.g., ConsoleLogin)')
    parser.add_argument('--user-name', type=str,
                        help='Filter events by a specific user name')
    parser.add_argument('--min-anomaly-score', type=float, default=-0.1,
                        help='Minimum anomaly score to consider an event anomalous (lower is more anomalous, default: -0.1)')

    args = parser.parse_args()

    analyzer = CloudTrailAnalyzer(region_name=args.region)
    anomalies = analyzer.analyze_cloudtrail_logs(
        days_back=args.days_back,
        event_name=args.event_name,
        user_name=args.user_name,
        min_anomaly_score=args.min_anomaly_score
    )

    if not anomalies.empty:
        print("\n--- Potentially Anomalous CloudTrail Events ---")
        print(anomalies[['eventTime', 'eventName', 'userIdentity', 'sourceIPAddress', 'AnomalyScore']].to_markdown(index=False))
        print("\nConsider investigating these events further.")
    else:
        print("\nNo significant anomalies detected based on the current criteria.")

if __name__ == '__main__':
    main()

