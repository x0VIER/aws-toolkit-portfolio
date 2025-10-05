#!/usr/bin/env python3
"""
EC2 AutoLauncher - Automated EC2 Instance Deployment Tool

This tool automates the deployment of EC2 instances with preconfigured
security groups, IAM roles, and user data scripts.

Author: [Your Name]
License: MIT
"""

import argparse
import sys
import json
from typing import Dict, List, Optional
import boto3
from botocore.exceptions import ClientError, BotoCoreError


class EC2AutoLauncher:
    """Automated EC2 instance launcher with security best practices."""
    
    def __init__(self, region: str = 'us-east-1'):
        """
        Initialize EC2 AutoLauncher.
        
        Args:
            region: AWS region to launch instances in
        """
        self.ec2_client = boto3.client('ec2', region_name=region)
        self.ec2_resource = boto3.resource('ec2', region_name=region)
        self.region = region
        
    def launch_instance(
        self,
        instance_type: str,
        ami_id: str,
        key_name: str,
        security_group_ids: List[str],
        subnet_id: Optional[str] = None,
        iam_role: Optional[str] = None,
        user_data: Optional[str] = None,
        tags: Optional[Dict[str, str]] = None,
        monitoring: bool = True,
        ebs_optimized: bool = False
    ) -> Dict:
        """
        Launch an EC2 instance with specified configuration.
        
        Args:
            instance_type: EC2 instance type (e.g., 't3.micro')
            ami_id: AMI ID to use for the instance
            key_name: SSH key pair name
            security_group_ids: List of security group IDs
            subnet_id: Subnet ID (optional)
            iam_role: IAM instance profile name (optional)
            user_data: User data script (optional)
            tags: Dictionary of tags to apply
            monitoring: Enable detailed monitoring
            ebs_optimized: Enable EBS optimization
            
        Returns:
            Dictionary containing instance details
        """
        try:
            # Prepare launch parameters
            launch_params = {
                'ImageId': ami_id,
                'InstanceType': instance_type,
                'KeyName': key_name,
                'SecurityGroupIds': security_group_ids,
                'MinCount': 1,
                'MaxCount': 1,
                'Monitoring': {'Enabled': monitoring},
                'EbsOptimized': ebs_optimized,
            }
            
            # Add optional parameters
            if subnet_id:
                launch_params['SubnetId'] = subnet_id
                
            if iam_role:
                launch_params['IamInstanceProfile'] = {'Name': iam_role}
                
            if user_data:
                launch_params['UserData'] = user_data
                
            # Add tags
            if tags:
                tag_specifications = [{
                    'ResourceType': 'instance',
                    'Tags': [{'Key': k, 'Value': v} for k, v in tags.items()]
                }]
                launch_params['TagSpecifications'] = tag_specifications
            
            # Launch instance
            print(f"🚀 Launching EC2 instance in {self.region}...")
            response = self.ec2_client.run_instances(**launch_params)
            
            instance_id = response['Instances'][0]['InstanceId']
            print(f"✅ Instance launched successfully: {instance_id}")
            
            # Wait for instance to be running
            print("⏳ Waiting for instance to enter running state...")
            waiter = self.ec2_client.get_waiter('instance_running')
            waiter.wait(InstanceIds=[instance_id])
            
            # Get instance details
            instance_details = self.get_instance_details(instance_id)
            
            return {
                'success': True,
                'instance_id': instance_id,
                'details': instance_details
            }
            
        except ClientError as e:
            error_msg = f"AWS API Error: {e.response['Error']['Message']}"
            print(f"❌ {error_msg}")
            return {'success': False, 'error': error_msg}
        except BotoCoreError as e:
            error_msg = f"BotoCore Error: {str(e)}"
            print(f"❌ {error_msg}")
            return {'success': False, 'error': error_msg}
        except Exception as e:
            error_msg = f"Unexpected error: {str(e)}"
            print(f"❌ {error_msg}")
            return {'success': False, 'error': error_msg}
    
    def get_instance_details(self, instance_id: str) -> Dict:
        """
        Get detailed information about an instance.
        
        Args:
            instance_id: EC2 instance ID
            
        Returns:
            Dictionary containing instance details
        """
        try:
            response = self.ec2_client.describe_instances(InstanceIds=[instance_id])
            instance = response['Reservations'][0]['Instances'][0]
            
            return {
                'instance_id': instance['InstanceId'],
                'instance_type': instance['InstanceType'],
                'state': instance['State']['Name'],
                'public_ip': instance.get('PublicIpAddress', 'N/A'),
                'private_ip': instance.get('PrivateIpAddress', 'N/A'),
                'launch_time': str(instance['LaunchTime']),
                'availability_zone': instance['Placement']['AvailabilityZone']
            }
        except Exception as e:
            print(f"⚠️ Warning: Could not retrieve instance details: {str(e)}")
            return {}
    
    def list_available_amis(self, name_filter: str = "ubuntu") -> List[Dict]:
        """
        List available AMIs matching the filter.
        
        Args:
            name_filter: Name filter for AMIs
            
        Returns:
            List of AMI dictionaries
        """
        try:
            response = self.ec2_client.describe_images(
                Filters=[
                    {'Name': 'name', 'Values': [f'*{name_filter}*']},
                    {'Name': 'state', 'Values': ['available']},
                    {'Name': 'architecture', 'Values': ['x86_64']}
                ],
                Owners=['amazon', 'self']
            )
            
            amis = []
            for image in response['Images'][:10]:  # Limit to 10 results
                amis.append({
                    'ami_id': image['ImageId'],
                    'name': image.get('Name', 'N/A'),
                    'description': image.get('Description', 'N/A')[:50]
                })
            
            return amis
        except Exception as e:
            print(f"⚠️ Warning: Could not list AMIs: {str(e)}")
            return []


def main():
    """Main entry point for CLI."""
    parser = argparse.ArgumentParser(
        description='EC2 AutoLauncher - Automated EC2 Instance Deployment',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Launch a basic t3.micro instance
  python ec2_autolauncher.py --instance-type t3.micro --ami-id ami-12345678 \\
    --key-name my-key --security-groups sg-12345678

  # Launch with IAM role and custom tags
  python ec2_autolauncher.py --instance-type t3.small --ami-id ami-12345678 \\
    --key-name my-key --security-groups sg-12345678 --iam-role EC2-Admin \\
    --tags "Name=WebServer,Environment=Production"
        """
    )
    
    parser.add_argument('--instance-type', required=True, help='EC2 instance type')
    parser.add_argument('--ami-id', required=True, help='AMI ID to use')
    parser.add_argument('--key-name', required=True, help='SSH key pair name')
    parser.add_argument('--security-groups', required=True, help='Security group IDs (comma-separated)')
    parser.add_argument('--subnet-id', help='Subnet ID (optional)')
    parser.add_argument('--iam-role', help='IAM instance profile name (optional)')
    parser.add_argument('--user-data-file', help='Path to user data script file')
    parser.add_argument('--tags', help='Tags in format "Key1=Value1,Key2=Value2"')
    parser.add_argument('--region', default='us-east-1', help='AWS region')
    parser.add_argument('--monitoring', action='store_true', help='Enable detailed monitoring')
    parser.add_argument('--ebs-optimized', action='store_true', help='Enable EBS optimization')
    parser.add_argument('--list-amis', help='List available AMIs matching filter')
    
    args = parser.parse_args()
    
    # Initialize launcher
    launcher = EC2AutoLauncher(region=args.region)
    
    # Handle list AMIs command
    if args.list_amis:
        print(f"🔍 Searching for AMIs matching '{args.list_amis}'...\n")
        amis = launcher.list_available_amis(args.list_amis)
        if amis:
            for ami in amis:
                print(f"AMI ID: {ami['ami_id']}")
                print(f"  Name: {ami['name']}")
                print(f"  Description: {ami['description']}\n")
        else:
            print("No AMIs found.")
        return
    
    # Parse security groups
    security_group_ids = [sg.strip() for sg in args.security_groups.split(',')]
    
    # Parse tags
    tags = {}
    if args.tags:
        for tag in args.tags.split(','):
            key, value = tag.split('=')
            tags[key.strip()] = value.strip()
    
    # Read user data if provided
    user_data = None
    if args.user_data_file:
        try:
            with open(args.user_data_file, 'r') as f:
                user_data = f.read()
        except Exception as e:
            print(f"❌ Error reading user data file: {str(e)}")
            sys.exit(1)
    
    # Launch instance
    result = launcher.launch_instance(
        instance_type=args.instance_type,
        ami_id=args.ami_id,
        key_name=args.key_name,
        security_group_ids=security_group_ids,
        subnet_id=args.subnet_id,
        iam_role=args.iam_role,
        user_data=user_data,
        tags=tags,
        monitoring=args.monitoring,
        ebs_optimized=args.ebs_optimized
    )
    
    # Print results
    if result['success']:
        print("\n" + "="*50)
        print("🎉 Instance Launch Summary")
        print("="*50)
        details = result['details']
        print(f"Instance ID:       {details['instance_id']}")
        print(f"Instance Type:     {details['instance_type']}")
        print(f"State:             {details['state']}")
        print(f"Public IP:         {details['public_ip']}")
        print(f"Private IP:        {details['private_ip']}")
        print(f"Availability Zone: {details['availability_zone']}")
        print(f"Launch Time:       {details['launch_time']}")
        print("="*50)
    else:
        print(f"\n❌ Failed to launch instance: {result['error']}")
        sys.exit(1)


if __name__ == '__main__':
    main()
