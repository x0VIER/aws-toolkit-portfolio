#!/bin/bash

# This script demonstrates how to run CloudPulse to fetch EC2 metrics
# and pipe its JSON output to `jq` for pretty printing.

# Prerequisites:
# 1. CloudPulse script (cloudpulse.py) in the current directory.
# 2. AWS credentials configured (e.g., via ~/.aws/credentials or environment variables).
# 3. `jq` installed (sudo apt-get install jq or brew install jq).

# --- Configuration Variables (Replace with your actual values) ---
AWS_REGION="us-east-1" # e.g., us-west-2
EC2_INSTANCE_ID="i-0abcdef1234567890" # Replace with a valid EC2 instance ID

# --- Calculate start and end times for the last hour in UTC ---
# Note: The `date` command syntax might vary slightly between OS (Linux vs. macOS)
# This example uses GNU date syntax, common on Linux.
# For macOS, you might need `gdate` (install with `brew install coreutils`) or adjust the syntax.

# Get current UTC time
END_TIME=$(date -u +"%Y-%m-%d %H:%M:%S")
# Get UTC time 1 hour ago
START_TIME=$(date -u -d "1 hour ago" +"%Y-%m-%d %H:%M:%S")

echo "Fetching EC2 metrics for instance: ${EC2_INSTANCE_ID} in region ${AWS_REGION}"
echo "Time range: ${START_TIME} to ${END_TIME}"

# --- Run CloudPulse and pipe output to jq ---
python cloudpulse.py \
    --region "${AWS_REGION}" \
    --service ec2 \
    --resource-id "${EC2_INSTANCE_ID}" \
    --start-time "${START_TIME}" \
    --end-time "${END_TIME}" \
    --period 300 \
| jq .

echo "\n--- Example for Lambda metrics ---"
LAMBDA_FUNCTION_NAME="my-example-lambda-function" # Replace with a valid Lambda function name

# Get current UTC time
END_TIME_LAMBDA=$(date -u +"%Y-%m-%d %H:%M:%S")
# Get UTC time 2 hours ago
START_TIME_LAMBDA=$(date -u -d "2 hours ago" +"%Y-%m-%d %H:%M:%S")

echo "Fetching Lambda metrics for function: ${LAMBDA_FUNCTION_NAME} in region ${AWS_REGION}"
echo "Time range: ${START_TIME_LAMBDA} to ${END_TIME_LAMBDA}"

python cloudpulse.py \
    --region "${AWS_REGION}" \
    --service lambda \
    --resource-id "${LAMBDA_FUNCTION_NAME}" \
    --start-time "${START_TIME_LAMBDA}" \
    --end-time "${END_TIME_LAMBDA}" \
    --period 60 \
| jq .


echo "\nScript finished. Remember to replace placeholder IDs and names with your actual AWS resources."

