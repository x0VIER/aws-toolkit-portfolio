# 🚀 EC2 AutoLauncher

![Python](https://img.shields.io/badge/python-3.8+-blue.svg)
![AWS](https://img.shields.io/badge/AWS-EC2-orange.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)

**Automated EC2 instance deployment tool with preconfigured security groups, IAM roles, and user data scripts.**

## 📋 Overview

EC2 AutoLauncher is a production-ready Python tool that simplifies and automates the deployment of Amazon EC2 instances. It handles all the complexity of instance configuration, including security groups, IAM roles, monitoring, and tagging, allowing you to launch fully configured instances with a single command.

### ✨ Key Features

- **Automated Deployment** - Launch EC2 instances with one command
- **Security Best Practices** - Preconfigured security groups and IAM roles
- **Flexible Configuration** - Support for custom user data scripts
- **Comprehensive Tagging** - Automatic resource tagging for organization
- **Detailed Monitoring** - Optional CloudWatch detailed monitoring
- **Error Handling** - Robust error handling and validation
- **Instance Tracking** - Real-time status updates and instance details

## 🛠️ Prerequisites

Before using EC2 AutoLauncher, ensure you have:

- **AWS Account** with appropriate permissions
- **Python 3.8+** installed
- **AWS CLI** configured with credentials
- **boto3** library installed

### Required AWS Permissions

```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "ec2:RunInstances",
        "ec2:DescribeInstances",
        "ec2:DescribeImages",
        "ec2:CreateTags",
        "iam:PassRole"
      ],
      "Resource": "*"
    }
  ]
}
```

## 📦 Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/aws-toolkit-portfolio.git
cd aws-toolkit-portfolio/automation/ec2-autolauncher

# Install dependencies
pip install boto3

# Make script executable
chmod +x ec2_autolauncher.py
```

## 🚀 Usage

### Basic Usage

Launch a basic EC2 instance:

```bash
python ec2_autolauncher.py \
  --instance-type t3.micro \
  --ami-id ami-0c55b159cbfafe1f0 \
  --key-name my-ssh-key \
  --security-groups sg-0123456789abcdef0 \
  --region us-east-1
```

### Advanced Usage

Launch an instance with IAM role, custom tags, and monitoring:

```bash
python ec2_autolauncher.py \
  --instance-type t3.small \
  --ami-id ami-0c55b159cbfafe1f0 \
  --key-name my-ssh-key \
  --security-groups sg-0123456789abcdef0 \
  --subnet-id subnet-0123456789abcdef0 \
  --iam-role EC2-Admin-Role \
  --tags "Name=WebServer,Environment=Production,Team=DevOps" \
  --monitoring \
  --ebs-optimized \
  --region us-east-1
```

### With User Data Script

Launch an instance with a custom user data script:

```bash
python ec2_autolauncher.py \
  --instance-type t3.micro \
  --ami-id ami-0c55b159cbfafe1f0 \
  --key-name my-ssh-key \
  --security-groups sg-0123456789abcdef0 \
  --user-data-file ./scripts/install-apache.sh \
  --tags "Name=WebServer,Role=Frontend" \
  --region us-east-1
```

### List Available AMIs

Search for available AMIs:

```bash
python ec2_autolauncher.py --list-amis ubuntu --region us-east-1
```

## 📝 Command-Line Options

| Option | Required | Description |
|--------|----------|-------------|
| `--instance-type` | Yes | EC2 instance type (e.g., t3.micro, t3.small) |
| `--ami-id` | Yes | AMI ID to use for the instance |
| `--key-name` | Yes | SSH key pair name for instance access |
| `--security-groups` | Yes | Security group IDs (comma-separated) |
| `--subnet-id` | No | Subnet ID for VPC placement |
| `--iam-role` | No | IAM instance profile name |
| `--user-data-file` | No | Path to user data script file |
| `--tags` | No | Tags in format "Key1=Value1,Key2=Value2" |
| `--region` | No | AWS region (default: us-east-1) |
| `--monitoring` | No | Enable detailed CloudWatch monitoring |
| `--ebs-optimized` | No | Enable EBS optimization |
| `--list-amis` | No | List available AMIs matching filter |

## 📊 Example Output

```
🚀 Launching EC2 instance in us-east-1...
✅ Instance launched successfully: i-0123456789abcdef0
⏳ Waiting for instance to enter running state...

==================================================
🎉 Instance Launch Summary
==================================================
Instance ID:       i-0123456789abcdef0
Instance Type:     t3.micro
State:             running
Public IP:         54.123.45.67
Private IP:        10.0.1.25
Availability Zone: us-east-1a
Launch Time:       2025-01-04 10:30:45
==================================================
```

## 🔧 Configuration Examples

### Example 1: Web Server Deployment

```bash
python ec2_autolauncher.py \
  --instance-type t3.small \
  --ami-id ami-0c55b159cbfafe1f0 \
  --key-name prod-key \
  --security-groups sg-web-server \
  --subnet-id subnet-public-1a \
  --iam-role WebServer-Role \
  --user-data-file scripts/setup-nginx.sh \
  --tags "Name=WebServer-01,Environment=Production,Application=Website" \
  --monitoring \
  --region us-east-1
```

### Example 2: Database Server

```bash
python ec2_autolauncher.py \
  --instance-type r5.large \
  --ami-id ami-0c55b159cbfafe1f0 \
  --key-name db-key \
  --security-groups sg-database \
  --subnet-id subnet-private-1a \
  --iam-role Database-Role \
  --tags "Name=MySQL-Primary,Environment=Production,Backup=Daily" \
  --ebs-optimized \
  --monitoring \
  --region us-east-1
```

## 📁 Project Structure

```
ec2-autolauncher/
├── ec2_autolauncher.py    # Main script
├── README.md              # This file
├── requirements.txt       # Python dependencies
├── examples/              # Example configurations
│   ├── web-server.sh     # Web server user data
│   └── database.sh       # Database setup script
└── tests/                # Unit tests
    └── test_launcher.py
```

## 🧪 Testing

Run the included tests:

```bash
# Install test dependencies
pip install pytest moto

# Run tests
pytest tests/
```

## 🔒 Security Best Practices

When using EC2 AutoLauncher, follow these security guidelines:

1. **Use IAM Roles** - Always attach IAM roles instead of embedding credentials
2. **Restrict Security Groups** - Only open necessary ports
3. **Enable Monitoring** - Use detailed monitoring for production instances
4. **Tag Resources** - Always tag instances for cost tracking and management
5. **Use Private Subnets** - Deploy sensitive workloads in private subnets
6. **Rotate Keys** - Regularly rotate SSH key pairs
7. **Enable Encryption** - Use encrypted EBS volumes for sensitive data

## 🐛 Troubleshooting

### Common Issues

**Issue: "UnauthorizedOperation" error**
- **Solution**: Ensure your IAM user/role has the required EC2 permissions

**Issue: "InvalidAMIID.NotFound" error**
- **Solution**: Verify the AMI ID exists in your target region

**Issue: "InvalidKeyPair.NotFound" error**
- **Solution**: Create the SSH key pair in the target region first

**Issue: Instance launches but can't connect**
- **Solution**: Check security group rules allow SSH (port 22) from your IP

## 📚 Additional Resources

- [AWS EC2 Documentation](https://docs.aws.amazon.com/ec2/)
- [Boto3 EC2 Reference](https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ec2.html)
- [EC2 Best Practices](https://docs.aws.amazon.com/AWSEC2/latest/UserGuide/ec2-best-practices.html)

## 🤝 Contributing

Contributions are welcome! Please read the [Contributing Guidelines](../../CONTRIBUTING.md) before submitting pull requests.

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](../../LICENSE) file for details.

## 👤 Author

**[Your Name]**
- GitHub: [@yourusername](https://github.com/yourusername)
- LinkedIn: [Your LinkedIn](https://linkedin.com/in/yourprofile)

---

**Part of the [AWS & IT Automation Toolkit Portfolio](../../README.md)**
