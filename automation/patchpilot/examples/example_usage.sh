#!/bin/bash

# This script demonstrates various usage examples for the PatchPilot tool.
# Before running, ensure you have configured your AWS CLI and installed boto3.
# python3 -m pip install boto3

# --- Configuration Variables (Update these with your actual values) ---
AWS_REGION="us-east-1" # e.g., us-east-1
INSTANCE_ID_1="i-0abcdef1234567890" # Replace with a valid EC2 instance ID
INSTANCE_ID_2="i-0fedcba9876543210" # Replace with another valid EC2 instance ID
PROD_TAG_KEY="Environment"
PROD_TAG_VALUE="Production"
DEV_TAG_KEY="Environment"
DEV_TAG_VALUE="Development"
CUSTOM_BASELINE_ID="pb-0abcdef1234567890" # Replace with a valid custom patch baseline ID if you have one

# --- Basic Usage Examples ---

echo "\n--- Listing available patch baselines ---"
python3 patchpilot.py list-baselines --region $AWS_REGION

echo "\n--- Initiating a patch scan on a specific instance ---"
# This command will only scan, not install patches.
python3 patchpilot.py scan --instance-ids $INSTANCE_ID_1 --region $AWS_REGION

echo "\n--- Initiating a patch installation on instances with a specific tag ---"
# This command will install missing patches on instances tagged as Production.
python3 patchpilot.py install --tags "$PROD_TAG_KEY=$PROD_TAG_VALUE" --region $AWS_REGION

echo "\n--- Getting patch compliance status for a specific instance ---"
python3 patchpilot.py compliance --instance-ids $INSTANCE_ID_1 --region $AWS_REGION

echo "\n--- Getting patch compliance status for instances with a specific tag ---"
python3 patchpilot.py compliance --tags "$DEV_TAG_KEY=$DEV_TAG_VALUE" --region $AWS_REGION

echo "\n--- Generating a compliance report in JSON format for all managed instances ---"
python3 patchpilot.py report --output-format json --region $AWS_REGION > patch_compliance_report.json
echo "Report saved to patch_compliance_report.json"

echo "\n--- Generating a compliance report in CSV format for instances with a specific tag ---"
python3 patchpilot.py report --tags "$PROD_TAG_KEY=$PROD_TAG_VALUE" --output-format csv --region $AWS_REGION > prod_compliance_report.csv
echo "Report saved to prod_compliance_report.csv"

echo "\n--- Scheduling a weekly patch scan for development instances ---
# This creates an SSM State Manager association that runs every Monday at 2 AM UTC.
# Ensure the cron expression is correct for your desired schedule."
python3 patchpilot.py schedule scan \
    --tags "$DEV_TAG_KEY=$DEV_TAG_VALUE" \
    --cron-expression "cron(0 2 ? * MON *)" \
    --region $AWS_REGION

echo "\n--- Scheduling a monthly patch installation for a specific instance using a custom baseline ---
# This creates an SSM State Manager association that runs on the first day of every month at 3 AM UTC."
python3 patchpilot.py schedule install \
    --instance-ids $INSTANCE_ID_2 \
    --baseline-id $CUSTOM_BASELINE_ID \
    --cron-expression "cron(0 3 1 * ? *)" \
    --region $AWS_REGION

echo "\n--- End of examples ---"

