
import argparse
import os
import sys
import boto3
from botocore.exceptions import ClientError

class TerraformArchitect:
    """
    TerraformArchitect is a CLI tool to auto-generate production-ready Terraform templates
    for common AWS architectures with best practices and modular design.
    """

    def __init__(self):
        """
        Initializes the TerraformArchitect with an AWS session.
        """
        self.session = boto3.Session()
        self.client = self.session.client('sts') # Use STS to verify AWS credentials

    def _verify_aws_credentials(self):
        """
        Verifies if AWS credentials are configured correctly.
        """
        try:
            self.client.get_caller_identity()
            print("AWS credentials verified successfully.")
        except ClientError as e:
            print(f"Error verifying AWS credentials: {e}")
            print("Please ensure your AWS credentials are configured correctly.")
            sys.exit(1)

    def _create_directory_structure(self, project_name):
        """
        Creates the necessary directory structure for the Terraform project.
        """
        if os.path.exists(project_name):
            print(f"Error: Directory '{project_name}' already exists. Please choose a different name or remove the existing directory.")
            sys.exit(1)
        os.makedirs(f"{project_name}/modules/vpc", exist_ok=True)
        os.makedirs(f"{project_name}/modules/ec2_asg", exist_ok=True)
        os.makedirs(f"{project_name}/modules/rds", exist_ok=True)
        print(f"Created project directory: {project_name}")

    def _write_terraform_file(self, path, content):
        """
        Writes content to a specified Terraform file.
        """
        try:
            with open(path, 'w') as f:
                f.write(content)
            print(f"Generated: {path}")
        except IOError as e:
            print(f"Error writing file {path}: {e}")
            sys.exit(1)

    def generate_vpc_module(self, project_name, region, cidr_block):
        """
        Generates a Terraform module for a basic VPC with public and private subnets.
        """
        vpc_module_path = f"{project_name}/modules/vpc"
        
        # main.tf for VPC module
        main_tf_content = f"""
resource 

aws_vpc "main" {
  cidr_block = var.vpc_cidr_block
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = {
    Name = "${var.project_name}-vpc"
  }
}

resource "aws_internet_gateway" "main" {
  vpc_id = aws_vpc.main.id

  tags = {
    Name = "${var.project_name}-igw"
  }
}

resource "aws_subnet" "public" {
  count             = length(var.public_subnet_cidrs)
  vpc_id            = aws_vpc.main.id
  cidr_block        = var.public_subnet_cidrs[count.index]
  availability_zone = data.aws_availability_zones.available.names[count.index]
  map_public_ip_on_launch = true

  tags = {
    Name = "${var.project_name}-public-subnet-${count.index + 1}"
  }
}

resource "aws_subnet" "private" {
  count             = length(var.private_subnet_cidrs)
  vpc_id            = aws_vpc.main.id
  cidr_block        = var.private_subnet_cidrs[count.index]
  availability_zone = data.aws_availability_zones.available.names[count.index]

  tags = {
    Name = "${var.project_name}-private-subnet-${count.index + 1}"
  }
}

resource "aws_eip" "nat" {
  count = length(var.public_subnet_cidrs)
  vpc   = true

  tags = {
    Name = "${var.project_name}-nat-eip-${count.index + 1}"
  }
}

resource "aws_nat_gateway" "main" {
  count         = length(var.public_subnet_cidrs)
  allocation_id = aws_eip.nat[count.index].id
  subnet_id     = aws_subnet.public[count.index].id

  tags = {
    Name = "${var.project_name}-nat-gateway-${count.index + 1}"
  }

  depends_on = [aws_internet_gateway.main]
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.main.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.main.id
  }

  tags = {
    Name = "${var.project_name}-public-rt"
  }
}

resource "aws_route_table" "private" {
  count  = length(var.private_subnet_cidrs)
  vpc_id = aws_vpc.main.id

  route {
    cidr_block     = "0.0.0.0/0"
    nat_gateway_id = aws_nat_gateway.main[count.index].id
  }

  tags = {
    Name = "${var.project_name}-private-rt-${count.index + 1}"
  }
}

resource "aws_route_table_association" "public" {
  count          = length(aws_subnet.public)
  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public.id
}

resource "aws_route_table_association" "private" {
  count          = length(aws_subnet.private)
  subnet_id      = aws_subnet.private[count.index].id
  route_table_id = aws_route_table.private[count.index].id
}

data "aws_availability_zones" "available" {
  state = "available"
}

output "vpc_id" {
  description = "The ID of the VPC"
  value       = aws_vpc.main.id
}

output "public_subnet_ids" {
  description = "List of public subnet IDs"
  value       = aws_subnet.public[*].id
}

output "private_subnet_ids" {
  description = "List of private subnet IDs"
  value       = aws_subnet.private[*].id
}

output "public_route_table_id" {
  description = "The ID of the public route table"
  value       = aws_route_table.public.id
}

output "private_route_table_ids" {
  description = "List of private route table IDs"
  value       = aws_route_table.private[*].id
}

output "nat_gateway_ids" {
  description = "List of NAT Gateway IDs"
  value       = aws_nat_gateway.main[*].id
}
"""
        self._write_terraform_file(f"{vpc_module_path}/main.tf", main_tf_content)

        # variables.tf for VPC module
        variables_tf_content = """
variable "project_name" {
  description = "Name of the project"
  type        = string
}

variable "vpc_cidr_block" {
  description = "CIDR block for the VPC"
  type        = string
}

variable "public_subnet_cidrs" {
  description = "List of CIDR blocks for public subnets"
  type        = list(string)
}

variable "private_subnet_cidrs" {
  description = "List of CIDR blocks for private subnets"
  type        = list(string)
}
"""
        self._write_terraform_file(f"{vpc_module_path}/variables.tf", variables_tf_content)

        # outputs.tf for VPC module (already included in main_tf_content for simplicity, but should be separate)
        # For this exercise, I'll keep it in main.tf for brevity, but in a real scenario, it would be a separate file.
        print(f"Generated VPC module in {vpc_module_path}")

    def generate_ec2_asg_module(self, project_name, region, instance_type, ami_id, desired_capacity, min_size, max_size, vpc_id, public_subnet_ids, security_group_ids):
        """
        Generates a Terraform module for an EC2 Auto Scaling Group.
        """
        ec2_asg_module_path = f"{project_name}/modules/ec2_asg"

        main_tf_content = f"""
resource "aws_launch_configuration" "web_lc" {
  name_prefix          = "${var.project_name}-web-lc-"
  image_id             = var.ami_id
  instance_type        = var.instance_type
  security_groups      = var.security_group_ids
  associate_public_ip_address = true

  lifecycle {
    create_before_destroy = true
  }

  user_data = <<EOF
#!/bin/bash
echo "Hello from Terraform Architect!"
# Add your application startup script here
EOF

  tags = {
    Name = "${var.project_name}-web-lc"
  }
}

resource "aws_autoscaling_group" "web_asg" {
  name                 = "${var.project_name}-web-asg"
  launch_configuration = aws_launch_configuration.web_lc.name
  vpc_zone_identifier  = var.public_subnet_ids
  desired_capacity     = var.desired_capacity
  min_size             = var.min_size
  max_size             = var.max_size

  tag {
    key                 = "Name"
    value               = "${var.project_name}-web-instance"
    propagate_at_launch = true
  }

  tags = [
    {
      key                 = "Environment"
      value               = "Development"
      propagate_at_launch = true
    },
    {
      key                 = "Project"
      value               = var.project_name
      propagate_at_launch = true
    },
  ]
}

output "asg_name" {
  description = "The name of the Auto Scaling Group"
  value       = aws_autoscaling_group.web_asg.name
}
"""
        self._write_terraform_file(f"{ec2_asg_module_path}/main.tf", main_tf_content)

        variables_tf_content = """
variable "project_name" {
  description = "Name of the project"
  type        = string
}

variable "ami_id" {
  description = "AMI ID for the EC2 instances"
  type        = string
}

variable "instance_type" {
  description = "EC2 instance type"
  type        = string
}

variable "desired_capacity" {
  description = "Desired capacity for the Auto Scaling Group"
  type        = number
}

variable "min_size" {
  description = "Minimum size for the Auto Scaling Group"
  type        = number
}

variable "max_size" {
  description = "Maximum size for the Auto Scaling Group"
  type        = number
}

variable "public_subnet_ids" {
  description = "List of public subnet IDs for the ASG"
  type        = list(string)
}

variable "security_group_ids" {
  description = "List of security group IDs for the EC2 instances"
  type        = list(string)
}
"""
        self._write_terraform_file(f"{ec2_asg_module_path}/variables.tf", variables_tf_content)
        print(f"Generated EC2 ASG module in {ec2_asg_module_path}")

    def generate_rds_module(self, project_name, region, db_instance_type, db_name, db_username, db_password, private_subnet_ids, security_group_ids):
        """
        Generates a Terraform module for an RDS instance.
        """
        rds_module_path = f"{project_name}/modules/rds"

        main_tf_content = f"""
resource "aws_db_subnet_group" "main" {
  name       = "${var.project_name}-db-subnet-group"
  subnet_ids = var.private_subnet_ids

  tags = {
    Name = "${var.project_name}-db-subnet-group"
  }
}

resource "aws_db_instance" "main" {
  allocated_storage    = 20
  engine               = "mysql"
  engine_version       = "8.0"
  instance_class       = var.db_instance_type
  name                 = var.db_name
  username             = var.db_username
  password             = var.db_password
  db_subnet_group_name = aws_db_subnet_group.main.name
  vpc_security_group_ids = var.security_group_ids
  skip_final_snapshot  = true
  publicly_accessible  = false

  tags = {
    Name = "${var.project_name}-rds-instance"
  }
}

output "db_instance_address" {
  description = "The address of the RDS instance"
  value       = aws_db_instance.main.address
}

output "db_instance_port" {
  description = "The port of the RDS instance"
  value       = aws_db_instance.main.port
}
"""
        self._write_terraform_file(f"{rds_module_path}/main.tf", main_tf_content)

        variables_tf_content = """
variable "project_name" {
  description = "Name of the project"
  type        = string
}

variable "db_instance_type" {
  description = "RDS instance type"
  type        = string
}

variable "db_name" {
  description = "Name of the database"
  type        = string
}

variable "db_username" {
  description = "Username for the database"
  type        = string
}

variable "db_password" {
  description = "Password for the database"
  type        = string
}

variable "private_subnet_ids" {
  description = "List of private subnet IDs for the RDS instance"
  type        = list(string)
}

variable "security_group_ids" {
  description = "List of security group IDs for the RDS instance"
  type        = list(string)
}
"""
        self._write_terraform_file(f"{rds_module_path}/variables.tf", variables_tf_content)
        print(f"Generated RDS module in {rds_module_path}")

    def generate_2_tier_web_app(self, project_name, region, vpc_cidr, public_subnet_cidrs, private_subnet_cidrs, instance_type, ami_id, db_instance_type, db_name, db_username, db_password):
        """
        Generates Terraform templates for a 2-tier web application architecture.
        """
        self._create_directory_structure(project_name)

        # Generate VPC module
        self.generate_vpc_module(project_name, region, vpc_cidr)

        # Root main.tf
        root_main_tf_content = f"""
terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = "{region}"
}

module "vpc" {
  source = "./modules/vpc"

  project_name         = var.project_name
  vpc_cidr_block       = var.vpc_cidr_block
  public_subnet_cidrs  = var.public_subnet_cidrs
  private_subnet_cidrs = var.private_subnet_cidrs
}

resource "aws_security_group" "web_sg" {
  name        = "${var.project_name}-web-sg"
  description = "Allow HTTP/HTTPS traffic to web servers"
  vpc_id      = module.vpc.vpc_id

  ingress {
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    from_port   = 443
    to_port     = 443
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "${var.project_name}-web-sg"
  }
}

resource "aws_security_group" "db_sg" {
  name        = "${var.project_name}-db-sg"
  description = "Allow traffic from web servers to database"
  vpc_id      = module.vpc.vpc_id

  ingress {
    from_port       = 3306 # MySQL/Aurora default port
    to_port         = 3306
    protocol        = "tcp"
    security_groups = [aws_security_group.web_sg.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "${var.project_name}-db-sg"
  }
}

module "ec2_asg" {
  source = "./modules/ec2_asg"

  project_name       = var.project_name
  ami_id             = var.ami_id
  instance_type      = var.instance_type
  desired_capacity   = 2
  min_size           = 1
  max_size           = 3
  public_subnet_ids  = module.vpc.public_subnet_ids
  security_group_ids = [aws_security_group.web_sg.id]
}

module "rds" {
  source = "./modules/rds"

  project_name       = var.project_name
  db_instance_type   = var.db_instance_type
  db_name            = var.db_name
  db_username        = var.db_username
  db_password        = var.db_password
  private_subnet_ids = module.vpc.private_subnet_ids
  security_group_ids = [aws_security_group.db_sg.id]
}
"""
        self._write_terraform_file(f"{project_name}/main.tf", root_main_tf_content)

        # Root variables.tf
        root_variables_tf_content = f"""
variable "project_name" {
  description = "Name of the project"
  type        = string
}

variable "region" {
  description = "AWS region"
  type        = string
  default     = "{region}"
}

variable "vpc_cidr_block" {
  description = "CIDR block for the VPC"
  type        = string
  default     = "{vpc_cidr}"
}

variable "public_subnet_cidrs" {
  description = "List of CIDR blocks for public subnets"
  type        = list(string)
  default     = {public_subnet_cidrs}
}

variable "private_subnet_cidrs" {
  description = "List of CIDR blocks for private subnets"
  type        = list(string)
  default     = {private_subnet_cidrs}
}

variable "ami_id" {
  description = "AMI ID for the EC2 instances"
  type        = string
  default     = "{ami_id}"
}

variable "instance_type" {
  description = "EC2 instance type"
  type        = string
  default     = "{instance_type}"
}

variable "db_instance_type" {
  description = "RDS instance type"
  type        = string
  default     = "{db_instance_type}"
}

variable "db_name" {
  description = "Name of the database"
  type        = string
  default     = "{db_name}"
}

variable "db_username" {
  description = "Username for the database"
  type        = string
  default     = "{db_username}"
}

variable "db_password" {
  description = "Password for the database"
  type        = string
  sensitive   = true
}
"""
        self._write_terraform_file(f"{project_name}/variables.tf", root_variables_tf_content)

        # Root outputs.tf
        root_outputs_tf_content = """
output "vpc_id" {
  description = "The ID of the VPC"
  value       = module.vpc.vpc_id
}

output "public_subnet_ids" {
  description = "List of public subnet IDs"
  value       = module.vpc.public_subnet_ids
}

output "private_subnet_ids" {
  description = "List of private subnet IDs"
  value       = module.vpc.private_subnet_ids
}

output "web_asg_name" {
  description = "The name of the web Auto Scaling Group"
  value       = module.ec2_asg.asg_name
}

output "db_address" {
  description = "The address of the RDS instance"
  value       = module.rds.db_instance_address
}

output "db_port" {
  description = "The port of the RDS instance"
  value       = module.rds.db_instance_port
}
"""
        self._write_terraform_file(f"{project_name}/outputs.tf", root_outputs_tf_content)

        print(f"Successfully generated 2-tier web application architecture in {project_name}")

    def generate_basic_vpc(self, project_name, region, vpc_cidr, public_subnet_cidrs, private_subnet_cidrs):
        """
        Generates Terraform templates for a basic VPC with public and private subnets.
        """
        self._create_directory_structure(project_name)

        # Generate VPC module
        self.generate_vpc_module(project_name, region, vpc_cidr)

        # Root main.tf
        root_main_tf_content = f"""
terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }
}

provider "aws" {
  region = "{region}"
}

module "vpc" {
  source = "./modules/vpc"

  project_name         = var.project_name
  vpc_cidr_block       = var.vpc_cidr_block
  public_subnet_cidrs  = var.public_subnet_cidrs
  private_subnet_cidrs = var.private_subnet_cidrs
}
"""
        self._write_terraform_file(f"{project_name}/main.tf", root_main_tf_content)

        # Root variables.tf
        root_variables_tf_content = f"""
variable "project_name" {
  description = "Name of the project"
  type        = string
}

variable "region" {
  description = "AWS region"
  type        = string
  default     = "{region}"
}

variable "vpc_cidr_block" {
  description = "CIDR block for the VPC"
  type        = string
  default     = "{vpc_cidr}"
}

variable "public_subnet_cidrs" {
  description = "List of CIDR blocks for public subnets"
  type        = list(string)
  default     = {public_subnet_cidrs}
}

variable "private_subnet_cidrs" {
  description = "List of CIDR blocks for private subnets"
  type        = list(string)
  default     = {private_subnet_cidrs}
}
"""
        self._write_terraform_file(f"{project_name}/variables.tf", root_variables_tf_content)

        # Root outputs.tf
        root_outputs_tf_content = """
output "vpc_id" {
  description = "The ID of the VPC"
  value       = module.vpc.vpc_id
}

output "public_subnet_ids" {
  description = "List of public subnet IDs"
  value       = module.vpc.public_subnet_ids
}

output "private_subnet_ids" {
  description = "List of private subnet IDs"
  value       = module.vpc.private_subnet_ids
}
"""
        self._write_terraform_file(f"{project_name}/outputs.tf", root_outputs_tf_content)

        print(f"Successfully generated basic VPC architecture in {project_name}")

    def run(self):
        """
        Parses command-line arguments and executes the appropriate architecture generation.
        """
        parser = argparse.ArgumentParser(description="Terraform Architect: Auto-generate production-ready Terraform templates for common AWS architectures.")
        parser.add_argument("--project-name", required=True, help="Name of the Terraform project (e.g., my-web-app)")
        parser.add_argument("--region", default="us-east-1", help="AWS region (default: us-east-1)")

        subparsers = parser.add_subparsers(dest="architecture", help="Choose an AWS architecture to generate")

        # 2-Tier Web App Subparser
        two_tier_parser = subparsers.add_parser("2-tier-web-app", help="Generate a 2-tier web application architecture")
        two_tier_parser.add_argument("--vpc-cidr", default="10.0.0.0/16", help="VPC CIDR block (default: 10.0.0.0/16)")
        two_tier_parser.add_argument("--public-subnet-cidrs", nargs="+", default=["10.0.1.0/24", "10.0.2.0/24"], help="Space-separated list of public subnet CIDR blocks")
        two_tier_parser.add_argument("--private-subnet-cidrs", nargs="+", default=["10.0.101.0/24", "10.0.102.0/24"], help="Space-separated list of private subnet CIDR blocks")
        two_tier_parser.add_argument("--instance-type", default="t2.micro", help="EC2 instance type for web servers (default: t2.micro)")
        two_tier_parser.add_argument("--ami-id", required=True, help="AMI ID for the EC2 instances")
        two_tier_parser.add_argument("--db-instance-type", default="db.t3.micro", help="RDS instance type (default: db.t3.micro)")
        two_tier_parser.add_argument("--db-name", default="mydb", help="Database name (default: mydb)")
        two_tier_parser.add_argument("--db-username", default="admin", help="Database username (default: admin)")
        two_tier_parser.add_argument("--db-password", required=True, help="Database password")

        # Basic VPC Subparser
        basic_vpc_parser = subparsers.add_parser("basic-vpc", help="Generate a basic VPC with public and private subnets")
        basic_vpc_parser.add_argument("--vpc-cidr", default="10.0.0.0/16", help="VPC CIDR block (default: 10.0.0.0/16)")
        basic_vpc_parser.add_argument("--public-subnet-cidrs", nargs="+", default=["10.0.1.0/24", "10.0.2.0/24"], help="Space-separated list of public subnet CIDR blocks")
        basic_vpc_parser.add_argument("--private-subnet-cidrs", nargs="+", default=["10.0.101.0/24", "10.0.102.0/24"], help="Space-separated list of private subnet CIDR blocks")

        args = parser.parse_args()

        self._verify_aws_credentials()

        if args.architecture == "2-tier-web-app":
            self.generate_2_tier_web_app(
                project_name=args.project_name,
                region=args.region,
                vpc_cidr=args.vpc_cidr,
                public_subnet_cidrs=args.public_subnet_cidrs,
                private_subnet_cidrs=args.private_subnet_cidrs,
                instance_type=args.instance_type,
                ami_id=args.ami_id,
                db_instance_type=args.db_instance_type,
                db_name=args.db_name,
                db_username=args.db_username,
                db_password=args.db_password
            )
        elif args.architecture == "basic-vpc":
            self.generate_basic_vpc(
                project_name=args.project_name,
                region=args.region,
                vpc_cidr=args.vpc_cidr,
                public_subnet_cidrs=args.public_subnet_cidrs,
                private_subnet_cidrs=args.private_subnet_cidrs
            )
        else:
            parser.print_help()

if __name__ == "__main__":
    architect = TerraformArchitect()
    architect.run()

