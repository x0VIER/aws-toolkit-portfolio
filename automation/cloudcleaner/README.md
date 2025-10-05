# 🧹 CloudCleaner

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![AWS](https://img.shields.io/badge/AWS-EC2-orange.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

**Smart AWS resource cleanup tool that identifies and removes unused resources to reduce costs.**

## 📋 Overview

CloudCleaner automatically scans your AWS environment for unused and forgotten resources that are costing you money. It identifies unattached EBS volumes, unassociated Elastic IPs, old snapshots, and long-stopped EC2 instances, providing detailed cost estimates and safe cleanup options.

### ✨ Key Features

- **Cost Savings** - Identify resources wasting money every month
- **Safe Operation** - Dry-run mode by default to preview changes
- **Comprehensive Scanning** - Multiple resource types in one tool
- **Cost Estimation** - Calculate potential monthly savings
- **Detailed Reports** - Clear breakdown of findings
- **Selective Cleanup** - Choose which resource types to clean
- **Age Filtering** - Configurable age thresholds for safety

## 💰 Resources Detected

| Resource Type | Detection Criteria | Avg. Monthly Cost |
|---------------|-------------------|-------------------|
| Unattached EBS Volumes | Not attached to any instance | $0.10/GB |
| Unassociated Elastic IPs | Not associated with instance | $3.60/IP |
| Old EBS Snapshots | Older than threshold (default 90 days) | $0.05/GB |
| Stopped EC2 Instances | Stopped for extended period | Review Required |

## 🚀 Usage

### Dry Run (Safe Preview)

Scan all resources without making changes:

```bash
python cloudcleaner.py --all --region us-east-1
```

### Execute Cleanup

Perform actual cleanup:

```bash
python cloudcleaner.py --all --execute --region us-east-1
```

### Selective Cleanup

Clean only specific resource types:

```bash
# Clean up only EBS volumes
python cloudcleaner.py --volumes --execute

# Clean up only Elastic IPs
python cloudcleaner.py --elastic-ips --execute

# Clean up only old snapshots
python cloudcleaner.py --snapshots --execute
```

### Custom Age Thresholds

```bash
# Find volumes older than 30 days
python cloudcleaner.py --volumes --volume-age 30

# Find snapshots older than 180 days
python cloudcleaner.py --snapshots --snapshot-age 180
```

## 📊 Example Output

```
======================================================================
🧹 CloudCleaner - AWS Resource Cleanup Tool
======================================================================
Region: us-east-1
Mode: DRY RUN
======================================================================

🔍 Scanning for unattached EBS volumes (older than 7 days)...
   Found 5 unattached volume(s)

🔍 Scanning for unassociated Elastic IPs...
   Found 2 unassociated Elastic IP(s)

🔍 Scanning for stopped EC2 instances (stopped > 7 days)...
   Found 3 stopped instance(s)

🔍 Scanning for old EBS snapshots (older than 90 days)...
   Found 12 old snapshot(s)

======================================================================
📊 CloudCleaner Report
======================================================================

Resource Type                  Count      Est. Monthly Cost   
----------------------------------------------------------------------
Unattached EBS Volumes         5          $50.00
Unassociated Elastic IPs       2          $7.20
Stopped EC2 Instances          3          (Review)
Old EBS Snapshots              12         $30.00
----------------------------------------------------------------------
TOTAL                          22         $87.20/month
======================================================================

💡 This was a DRY RUN. Use --execute to perform actual cleanup.
```

## 🛡️ Safety Features

CloudCleaner includes multiple safety mechanisms:

1. **Dry Run Default** - Always previews changes before execution
2. **Age Thresholds** - Only targets resources older than specified days
3. **Detailed Logging** - Shows exactly what will be deleted
4. **Error Handling** - Continues on errors, reports failures
5. **No Instance Termination** - Only reports stopped instances, never deletes

## 🔧 Command-Line Options

| Option | Description | Default |
|--------|-------------|---------|
| `--region` | AWS region to scan | us-east-1 |
| `--execute` | Perform actual cleanup | False (dry-run) |
| `--all` | Scan all resource types | False |
| `--volumes` | Scan EBS volumes | False |
| `--elastic-ips` | Scan Elastic IPs | False |
| `--snapshots` | Scan EBS snapshots | False |
| `--volume-age` | Minimum age for volumes (days) | 7 |
| `--snapshot-age` | Minimum age for snapshots (days) | 90 |

## 💡 Best Practices

### Weekly Cleanup Routine

```bash
# Monday: Dry run to review
python cloudcleaner.py --all --region us-east-1

# Review the output, then execute if safe
python cloudcleaner.py --all --execute --region us-east-1
```

### Conservative Approach

```bash
# Start with longer age thresholds
python cloudcleaner.py --all --volume-age 30 --snapshot-age 180
```

### Multi-Region Cleanup

```bash
#!/bin/bash
for region in us-east-1 us-west-2 eu-west-1; do
    echo "Cleaning $region..."
    python cloudcleaner.py --all --execute --region $region
done
```

## 🎯 Common Use Cases

### 1. Monthly Cost Optimization

Run CloudCleaner at the end of each month to identify waste:

```bash
python cloudcleaner.py --all --region us-east-1 > monthly-report.txt
```

### 2. Post-Project Cleanup

After completing a project, clean up leftover resources:

```bash
python cloudcleaner.py --all --volume-age 1 --execute
```

### 3. Snapshot Management

Regularly clean old snapshots to reduce storage costs:

```bash
python cloudcleaner.py --snapshots --snapshot-age 90 --execute
```

### 4. Elastic IP Audit

Find and release unused Elastic IPs:

```bash
python cloudcleaner.py --elastic-ips --execute
```

## 📈 Cost Savings Examples

### Example 1: Small Environment

```
Before CloudCleaner:
- 10 unattached volumes (100 GB): $10/month
- 3 unassociated Elastic IPs: $10.80/month
- 20 old snapshots (200 GB): $10/month
Total waste: $30.80/month = $369.60/year
```

### Example 2: Medium Environment

```
Before CloudCleaner:
- 50 unattached volumes (500 GB): $50/month
- 10 unassociated Elastic IPs: $36/month
- 100 old snapshots (1 TB): $50/month
Total waste: $136/month = $1,632/year
```

## 🔒 Required AWS Permissions

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ec2:DescribeVolumes",
        "ec2:DescribeAddresses",
        "ec2:DescribeInstances",
        "ec2:DescribeSnapshots",
        "ec2:DeleteVolume",
        "ec2:ReleaseAddress",
        "ec2:DeleteSnapshot"
      ],
      "Resource": "*"
    }
  ]
}
```

## ⚠️ Important Warnings

1. **Always test in non-production first**
2. **Review dry-run output carefully before executing**
3. **Ensure you have backups of important data**
4. **Some resources may be unused but still needed**
5. **Stopped instances are only reported, never terminated**

## 🤝 Contributing

Contributions welcome! See [Contributing Guidelines](../../CONTRIBUTING.md).

## 📄 License

MIT License - see [LICENSE](../../LICENSE).

## 👤 Author

**[Your Name]**

---

**Part of the [AWS & IT Automation Toolkit Portfolio](../../README.md)**
