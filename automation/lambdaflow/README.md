# ⚡ LambdaFlow

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![AWS Lambda](https://img.shields.io/badge/AWS-Lambda-orange.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

**Serverless job orchestration tool that automates scheduled Lambda functions with CloudWatch Events integration.**

## 📋 Overview

LambdaFlow simplifies the management of scheduled AWS Lambda functions by providing an intuitive command-line interface for creating, managing, and monitoring serverless job schedules. It integrates seamlessly with Amazon CloudWatch Events (EventBridge) to enable powerful automation workflows.

### ✨ Key Features

- **Easy Scheduling** - Create Lambda schedules with simple commands
- **Flexible Expressions** - Support for both rate and cron expressions
- **Schedule Management** - Enable, disable, and delete schedules effortlessly
- **Manual Invocation** - Test functions manually with custom payloads
- **Comprehensive Listing** - View all scheduled functions at a glance
- **Error Handling** - Robust error handling and validation
- **Permission Management** - Automatic IAM permission configuration

## 🛠️ Prerequisites

- **AWS Account** with Lambda and EventBridge permissions
- **Python 3.8+** installed
- **AWS CLI** configured with credentials
- **boto3** library installed

## 📦 Installation

```bash
# Navigate to the tool directory
cd automation/lambdaflow

# Install dependencies
pip install boto3

# Make script executable
chmod +x lambdaflow.py
```

## 🚀 Usage

### Create a Schedule

Create a schedule using a rate expression (runs every hour):

```bash
python lambdaflow.py create \
  --function my-lambda-function \
  --rule hourly-job \
  --schedule "rate(1 hour)" \
  --description "Runs every hour"
```

Create a schedule using a cron expression (runs daily at 2 AM UTC):

```bash
python lambdaflow.py create \
  --function backup-database \
  --rule daily-backup \
  --schedule "cron(0 2 * * ? *)" \
  --description "Daily database backup"
```

Create a schedule with input data:

```bash
python lambdaflow.py create \
  --function process-data \
  --rule data-processor \
  --schedule "rate(30 minutes)" \
  --input '{"bucket": "my-bucket", "prefix": "data/"}'
```

### List All Schedules

```bash
# List all schedules
python lambdaflow.py list

# List schedules with specific prefix
python lambdaflow.py list --prefix daily
```

### Enable/Disable Schedules

```bash
# Disable a schedule
python lambdaflow.py disable --rule hourly-job

# Enable a schedule
python lambdaflow.py enable --rule hourly-job
```

### Delete a Schedule

```bash
python lambdaflow.py delete --rule hourly-job
```

### Manually Invoke a Function

```bash
# Invoke without payload
python lambdaflow.py invoke --function my-function

# Invoke with payload
python lambdaflow.py invoke \
  --function my-function \
  --payload '{"key": "value"}'
```

## 📅 Schedule Expression Formats

### Rate Expressions

Rate expressions are simple and intuitive:

```
rate(1 minute)    # Every minute
rate(5 minutes)   # Every 5 minutes
rate(1 hour)      # Every hour
rate(12 hours)    # Every 12 hours
rate(1 day)       # Every day
rate(7 days)      # Every week
```

### Cron Expressions

Cron expressions provide more precise control:

```
Format: cron(Minutes Hours Day-of-month Month Day-of-week Year)

Examples:
cron(0 12 * * ? *)         # Every day at noon UTC
cron(15 10 ? * MON-FRI *)  # Weekdays at 10:15 AM UTC
cron(0 2 1 * ? *)          # First day of every month at 2 AM UTC
cron(0 */6 * * ? *)        # Every 6 hours
cron(0 0 * * ? *)          # Every day at midnight UTC
```

## 📊 Example Output

### Creating a Schedule

```
📅 Creating schedule rule: daily-backup
✅ Lambda permission added
✅ Schedule created successfully: daily-backup

==================================================
✅ Schedule Created Successfully
==================================================
Rule Name:     daily-backup
Function:      backup-database
Schedule:      cron(0 2 * * ? *)
Status:        Enabled
==================================================
```

### Listing Schedules

```
================================================================================
📅 Scheduled Lambda Functions
================================================================================
Rule Name                 Function             Schedule             State     
--------------------------------------------------------------------------------
daily-backup              backup-database      cron(0 2 * * ? *)    ENABLED   
hourly-cleanup            cleanup-temp         rate(1 hour)         ENABLED   
weekly-report             generate-report      rate(7 days)         DISABLED  
================================================================================
Total: 3 schedule(s)
```

## 🎯 Common Use Cases

### 1. Automated Backups

```bash
python lambdaflow.py create \
  --function s3-backup \
  --rule nightly-s3-backup \
  --schedule "cron(0 3 * * ? *)" \
  --description "Backup S3 buckets every night at 3 AM"
```

### 2. Data Processing Pipeline

```bash
python lambdaflow.py create \
  --function etl-processor \
  --rule hourly-etl \
  --schedule "rate(1 hour)" \
  --input '{"source": "raw-data", "destination": "processed-data"}'
```

### 3. Health Checks

```bash
python lambdaflow.py create \
  --function health-checker \
  --rule service-health-check \
  --schedule "rate(5 minutes)" \
  --description "Check service health every 5 minutes"
```

### 4. Report Generation

```bash
python lambdaflow.py create \
  --function weekly-report \
  --rule monday-morning-report \
  --schedule "cron(0 9 ? * MON *)" \
  --description "Generate weekly report every Monday at 9 AM"
```

## 🔧 Advanced Features

### Chaining Multiple Functions

Create multiple schedules that work together:

```bash
# Step 1: Extract data
python lambdaflow.py create \
  --function extract-data \
  --rule step1-extract \
  --schedule "cron(0 1 * * ? *)"

# Step 2: Transform data (30 minutes later)
python lambdaflow.py create \
  --function transform-data \
  --rule step2-transform \
  --schedule "cron(30 1 * * ? *)"

# Step 3: Load data (1 hour later)
python lambdaflow.py create \
  --function load-data \
  --rule step3-load \
  --schedule "cron(0 2 * * ? *)"
```

### Temporary Schedules

Create a schedule, then disable it when not needed:

```bash
# Create and immediately disable
python lambdaflow.py create \
  --function seasonal-job \
  --rule holiday-promotion \
  --schedule "rate(1 hour)" \
  --disabled

# Enable when needed
python lambdaflow.py enable --rule holiday-promotion

# Disable after the period
python lambdaflow.py disable --rule holiday-promotion
```

## 🔒 Security Best Practices

1. **Least Privilege** - Grant Lambda functions only necessary permissions
2. **Input Validation** - Validate all input data in Lambda functions
3. **Error Handling** - Implement comprehensive error handling in functions
4. **Monitoring** - Enable CloudWatch Logs for all Lambda functions
5. **Secrets Management** - Use AWS Secrets Manager for sensitive data
6. **VPC Configuration** - Run functions in VPC when accessing private resources

## 📚 Additional Resources

- [AWS Lambda Documentation](https://docs.aws.amazon.com/lambda/)
- [CloudWatch Events Rule Reference](https://docs.aws.amazon.com/eventbridge/latest/userguide/eb-create-rule-schedule.html)
- [Lambda Best Practices](https://docs.aws.amazon.com/lambda/latest/dg/best-practices.html)

## 🤝 Contributing

Contributions are welcome! Please read the [Contributing Guidelines](../../CONTRIBUTING.md).

## 📄 License

MIT License - see [LICENSE](../../LICENSE) for details.

## 👤 Author

**[Your Name]**

---

**Part of the [AWS & IT Automation Toolkit Portfolio](../../README.md)**
