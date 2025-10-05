
import argparse
import boto3
import logging
from datetime import datetime, time
import pytz

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class ScheduleMaster:
    """
    ScheduleMaster automates the starting and stopping of AWS EC2 and RDS instances
    based on defined schedules to optimize costs.
    """

    def __init__(self, region=None):
        """
        Initializes the ScheduleMaster with AWS clients for EC2 and RDS.

        Args:
            region (str, optional): The AWS region to operate in. If None, uses default Boto3 region.
        """
        try:
            self.ec2_client = boto3.client('ec2', region_name=region)
            self.rds_client = boto3.client('rds', region_name=region)
            self.region = region
            logging.info(f"ScheduleMaster initialized for region: {self.region or 'default'}")
        except Exception as e:
            logging.error(f"Error initializing AWS clients: {e}")
            raise

    def _get_tag_value(self, tags, key):
        """
        Helper function to extract a tag value from a list of tags.

        Args:
            tags (list): List of tag dictionaries.
            key (str): The key of the tag to find.

        Returns:
            str or None: The value of the tag if found, otherwise None.
        """
        if not tags:
            return None
        for tag in tags:
            if tag.get('Key') == key:
                return tag.get('Value')
        return None

    def _get_current_time_in_timezone(self, timezone_str):
        """
        Gets the current time in the specified timezone.

        Args:
            timezone_str (str): The timezone string (e.g., 'America/New_York').

        Returns:
            datetime.time: The current time in the specified timezone.
        """
        try:
            tz = pytz.timezone(timezone_str)
            return datetime.now(tz).time()
        except pytz.exceptions.UnknownTimeZoneError:
            logging.error(f"Unknown timezone: {timezone_str}")
            return None

    def _is_time_to_act(self, current_time, schedule_time_str):
        """
        Checks if the current time matches the scheduled time.

        Args:
            current_time (datetime.time): The current time in the resource's timezone.
            schedule_time_str (str): The scheduled time string (e.g., '09:00').

        Returns:
            bool: True if current time is past or at schedule time, False otherwise.
        """
        try:
            schedule_hour, schedule_minute = map(int, schedule_time_str.split(':'))
            schedule_time = time(schedule_hour, schedule_minute)
            # Check if current time is within a reasonable window around the schedule time
            # to account for script execution delays. Let's say +/- 5 minutes.
            # This logic can be refined based on requirements.
            time_diff = datetime.combine(datetime.min, current_time) - datetime.combine(datetime.min, schedule_time)
            return abs(time_diff.total_seconds()) <= 300 # 5 minutes
        except ValueError:
            logging.error(f"Invalid schedule time format: {schedule_time_str}. Expected HH:MM.")
            return False

    def process_ec2_instances(self):
        """
        Processes EC2 instances to start or stop them based on 'ScheduleStart' and 'ScheduleStop' tags.
        Instances must also have a 'ScheduleTimezone' tag.
        """
        logging.info("Processing EC2 instances...")
        try:
            response = self.ec2_client.describe_instances(
                Filters=[
                    {'Name': 'instance-state-name', 'Values': ['running', 'stopped']},
                    {'Name': 'tag-key', 'Values': ['ScheduleStart', 'ScheduleStop']},
                    {'Name': 'tag-key', 'Values': ['ScheduleTimezone']}
                ]
            )

            instances_to_start = []
            instances_to_stop = []

            for reservation in response['Reservations']:
                for instance in reservation['Instances']:
                    instance_id = instance['InstanceId']
                    instance_state = instance['State']['Name']
                    tags = instance.get('Tags', [])

                    schedule_start = self._get_tag_value(tags, 'ScheduleStart')
                    schedule_stop = self._get_tag_value(tags, 'ScheduleStop')
                    schedule_timezone = self._get_tag_value(tags, 'ScheduleTimezone')

                    if not schedule_timezone:
                        logging.warning(f"EC2 instance {instance_id} missing 'ScheduleTimezone' tag. Skipping.")
                        continue

                    current_time_in_tz = self._get_current_time_in_timezone(schedule_timezone)
                    if not current_time_in_tz:
                        continue # Error already logged

                    if schedule_start and instance_state == 'stopped':
                        if self._is_time_to_act(current_time_in_tz, schedule_start):
                            instances_to_start.append(instance_id)
                            logging.info(f"EC2 instance {instance_id} scheduled to start at {schedule_start} in {schedule_timezone}.")

                    if schedule_stop and instance_state == 'running':
                        if self._is_time_to_act(current_time_in_tz, schedule_stop):
                            instances_to_stop.append(instance_id)
                            logging.info(f"EC2 instance {instance_id} scheduled to stop at {schedule_stop} in {schedule_timezone}.")

            if instances_to_start:
                logging.info(f"Starting EC2 instances: {instances_to_start}")
                self.ec2_client.start_instances(InstanceIds=instances_to_start)
            else:
                logging.info("No EC2 instances to start.")

            if instances_to_stop:
                logging.info(f"Stopping EC2 instances: {instances_to_stop}")
                self.ec2_client.stop_instances(InstanceIds=instances_to_stop)
            else:
                logging.info("No EC2 instances to stop.")

        except Exception as e:
            logging.error(f"Error processing EC2 instances: {e}")

    def process_rds_instances(self):
        """
        Processes RDS instances to start or stop them based on 'ScheduleStart' and 'ScheduleStop' tags.
        Instances must also have a 'ScheduleTimezone' tag.
        """
        logging.info("Processing RDS instances...")
        try:
            response = self.rds_client.describe_db_instances()

            db_instances_to_start = []
            db_instances_to_stop = []

            for db_instance in response['DBInstances']:
                db_instance_identifier = db_instance['DBInstanceIdentifier']
                db_instance_status = db_instance['DBInstanceStatus']

                # RDS tags are retrieved differently than EC2
                arn = db_instance['DBInstanceArn']
                tags_response = self.rds_client.list_tags_for_resource(ResourceName=arn)
                tags = tags_response.get('TagList', [])

                schedule_start = self._get_tag_value(tags, 'ScheduleStart')
                schedule_stop = self._get_tag_value(tags, 'ScheduleStop')
                schedule_timezone = self._get_tag_value(tags, 'ScheduleTimezone')

                if not schedule_timezone:
                    logging.warning(f"RDS instance {db_instance_identifier} missing 'ScheduleTimezone' tag. Skipping.")
                    continue

                current_time_in_tz = self._get_current_time_in_timezone(schedule_timezone)
                if not current_time_in_tz:
                    continue # Error already logged

                # RDS instances can be 'stopped' or 'available'
                if schedule_start and db_instance_status == 'stopped':
                    if self._is_time_to_act(current_time_in_tz, schedule_start):
                        db_instances_to_start.append(db_instance_identifier)
                        logging.info(f"RDS instance {db_instance_identifier} scheduled to start at {schedule_start} in {schedule_timezone}.")

                if schedule_stop and db_instance_status == 'available':
                    if self._is_time_to_act(current_time_in_tz, schedule_stop):
                        db_instances_to_stop.append(db_instance_identifier)
                        logging.info(f"RDS instance {db_instance_identifier} scheduled to stop at {schedule_stop} in {schedule_timezone}.")

            if db_instances_to_start:
                logging.info(f"Starting RDS instances: {db_instances_to_start}")
                for db_id in db_instances_to_start:
                    self.rds_client.start_db_instance(DBInstanceIdentifier=db_id)
            else:
                logging.info("No RDS instances to start.")

            if db_instances_to_stop:
                logging.info(f"Stopping RDS instances: {db_instances_to_stop}")
                for db_id in db_instances_to_stop:
                    self.rds_client.stop_db_instance(DBInstanceIdentifier=db_id)
            else:
                logging.info("No RDS instances to stop.")

        except Exception as e:
            logging.error(f"Error processing RDS instances: {e}")

def main():
    parser = argparse.ArgumentParser(
        description="ScheduleMaster: Automate starting and stopping of AWS EC2 and RDS instances."
    )
    parser.add_argument('--region', type=str, help='AWS region to operate in (e.g., us-east-1).')
    parser.add_argument('--service', type=str, choices=['ec2', 'rds', 'all'], default='all',
                        help='Specify which service to process (ec2, rds, or all).')

    args = parser.parse_args()

    try:
        scheduler = ScheduleMaster(region=args.region)

        if args.service == 'ec2' or args.service == 'all':
            scheduler.process_ec2_instances()
        if args.service == 'rds' or args.service == 'all':
            scheduler.process_rds_instances()

    except Exception as e:
        logging.critical(f"ScheduleMaster failed to run: {e}")

if __name__ == '__main__':
    main()

