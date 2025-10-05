#!/bin/bash

# Example usage of LogSleuth

# Ensure logsleuth.py is executable
# chmod +x logsleuth.py

# --- CloudWatch Logs Examples ---

echo "\n--- CloudWatch Logs Examples ---"

# 1. Search for 'ERROR' in a specific log group for the last hour
echo "\nSearching for 'ERROR' in /aws/lambda/my-function for the last hour..."
python logsleuth.py cloudwatch --log-group-name /aws/lambda/my-function --start-time "1h ago" --keywords ERROR --limit 5

# 2. Filter CloudWatch logs for a specific pattern within a time range (replace with your log group and a valid filter)
# Note: Replace '/var/log/apache/access.log' with an actual log group name you have access to.
#       Replace the filter pattern with something relevant to your logs.
# echo "\nFiltering CloudWatch logs for HTTP 500 errors in /var/log/apache/access.log for a specific day..."
# python logsleuth.py cloudwatch --log-group-name /var/log/apache/access.log --start-time "2025-10-01 00:00:00" --end-time "2025-10-01 23:59:59" --filter-pattern "{ $.statusCode = 500 }" --limit 5

# 3. Find events matching a regex pattern in a specific log stream
# Note: Replace '/ecs/my-app' and 'ecs/my-app/container-123' with actual values.
# echo "\nFinding events matching regex 'failed to connect' in /ecs/my-app log stream..."
# python logsleuth.py cloudwatch --log-group-name /ecs/my-app --regex-pattern "failed to connect to database" --log-stream-names "ecs/my-app/container-123" --limit 5

# --- CloudTrail Events Examples ---

echo "\n--- CloudTrail Events Examples ---"

# 1. Look up all CloudTrail events for the last 24 hours
echo "\nLooking up all CloudTrail events for the last 24 hours..."
python logsleuth.py cloudtrail --start-time "24h ago" --limit 5

# 2. Find 'RunInstances' events performed by a specific user (replace 'john.doe' with an actual user)
# echo "\nFinding 'RunInstances' events by user 'john.doe'..."
# python logsleuth.py cloudtrail --attribute-key EventName --attribute-value RunInstances --attribute-key Username --attribute-value "john.doe" --limit 5

# 3. Analyze CloudTrail for suspicious activities related to IAM changes in the last 7 days
echo "\nAnalyzing CloudTrail for suspicious IAM activities in the last 7 days..."
python logsleuth.py cloudtrail --start-time "7d ago" --event-name-keywords DeleteUser DetachRolePolicy --user-name-keywords root --limit 5


