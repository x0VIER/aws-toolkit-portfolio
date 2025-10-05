#!/bin/bash

# This script demonstrates how to tag AWS EC2 and RDS resources
# for use with ScheduleMaster.

# --- Configuration Variables ---
EC2_INSTANCE_ID="i-xxxxxxxxxxxxxxxxx" # Replace with your EC2 instance ID
RDS_DB_IDENTIFIER="your-rds-instance" # Replace with your RDS DB instance identifier
AWS_REGION="us-east-1"              # Replace with your desired AWS region

START_TIME="09:00"
STOP_TIME="17:00"
TIMEZONE="America/New_York" # Example: America/New_York, Europe/London, Asia/Tokyo

echo "--- Tagging EC2 Instance: ${EC2_INSTANCE_ID} ---"
aws ec2 create-tags \
    --resources "${EC2_INSTANCE_ID}" \
    --tags Key=ScheduleStart,Value="${START_TIME}" \
             Key=ScheduleStop,Value="${STOP_TIME}" \
             Key=ScheduleTimezone,Value="${TIMEZONE}" \
    --region "${AWS_REGION}"

if [ $? -eq 0 ]; then
    echo "EC2 instance ${EC2_INSTANCE_ID} tagged successfully."
else
    echo "Error tagging EC2 instance ${EC2_INSTANCE_ID}."
fi

echo "\n--- Tagging RDS DB Instance: ${RDS_DB_IDENTIFIER} ---"
aws rds add-tags-to-resource \
    --resource-name arn:aws:rds:"${AWS_REGION}":$(aws sts get-caller-identity --query Account --output text):db:"${RDS_DB_IDENTIFIER}" \
    --tags Key=ScheduleStart,Value="${START_TIME}" \
           Key=ScheduleStop,Value="${STOP_TIME}" \
           Key=ScheduleTimezone,Value="${TIMEZONE}"

if [ $? -eq 0 ]; then
    echo "RDS DB instance ${RDS_DB_IDENTIFIER} tagged successfully."
else
    echo "Error tagging RDS DB instance ${RDS_DB_IDENTIFIER}."
fi

echo "\n--- Remember to replace placeholder values with your actual resource IDs and desired region/times. ---"

