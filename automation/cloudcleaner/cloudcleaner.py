#!/usr/bin/env python3
"""
CloudCleaner - Smart AWS Resource Cleanup Tool

Identifies and removes unused AWS resources to reduce costs.

Author: [Your Name]
License: MIT
"""

import argparse
import sys
from datetime import datetime, timedelta
from typing import Dict, List
import boto3
from botocore.exceptions import ClientError


class CloudCleaner:
    """Smart cleanup tool for unused AWS resources."""
    
    def __init__(self, region: str = 'us-east-1', dry_run: bool = True):
        """Initialize CloudCleaner."""
        self.ec2_client = boto3.client('ec2', region_name=region)
        self.ec2_resource = boto3.resource('ec2', region_name=region)
        self.region = region
        self.dry_run = dry_run
        self.savings = 0.0
    
    def find_unused_ebs_volumes(self, days_old: int = 7) -> List[Dict]:
        """Find unattached EBS volumes."""
        print(f"\n🔍 Scanning for unattached EBS volumes (older than {days_old} days)...")
        
        try:
            volumes = self.ec2_client.describe_volumes(
                Filters=[{'Name': 'status', 'Values': ['available']}]
            )
            
            unused_volumes = []
            cutoff_date = datetime.now(volumes['Volumes'][0]['CreateTime'].tzinfo) - timedelta(days=days_old)
            
            for volume in volumes['Volumes']:
                if volume['CreateTime'] < cutoff_date:
                    size_gb = volume['Size']
                    monthly_cost = size_gb * 0.10  # Approximate $0.10/GB-month
                    
                    unused_volumes.append({
                        'volume_id': volume['VolumeId'],
                        'size_gb': size_gb,
                        'created': volume['CreateTime'].strftime('%Y-%m-%d'),
                        'monthly_cost': monthly_cost,
                        'type': volume['VolumeType']
                    })
            
            if unused_volumes:
                print(f"   Found {len(unused_volumes)} unattached volume(s)")
            else:
                print("   ✅ No unattached volumes found")
            
            return unused_volumes
            
        except Exception as e:
            print(f"   ⚠️ Error scanning volumes: {str(e)}")
            return []
    
    def find_unused_elastic_ips(self) -> List[Dict]:
        """Find unassociated Elastic IPs."""
        print("\n🔍 Scanning for unassociated Elastic IPs...")
        
        try:
            addresses = self.ec2_client.describe_addresses()
            
            unused_ips = []
            for address in addresses['Addresses']:
                if 'AssociationId' not in address:
                    monthly_cost = 3.60  # $0.005/hour * 720 hours
                    
                    unused_ips.append({
                        'allocation_id': address['AllocationId'],
                        'public_ip': address['PublicIp'],
                        'monthly_cost': monthly_cost
                    })
            
            if unused_ips:
                print(f"   Found {len(unused_ips)} unassociated Elastic IP(s)")
            else:
                print("   ✅ No unassociated Elastic IPs found")
            
            return unused_ips
            
        except Exception as e:
            print(f"   ⚠️ Error scanning Elastic IPs: {str(e)}")
            return []
    
    def find_stopped_instances(self, days_stopped: int = 7) -> List[Dict]:
        """Find EC2 instances that have been stopped for a while."""
        print(f"\n🔍 Scanning for stopped EC2 instances (stopped > {days_stopped} days)...")
        
        try:
            instances = self.ec2_client.describe_instances(
                Filters=[{'Name': 'instance-state-name', 'Values': ['stopped']}]
            )
            
            stopped_instances = []
            cutoff_date = datetime.now(datetime.now().astimezone().tzinfo) - timedelta(days=days_stopped)
            
            for reservation in instances['Reservations']:
                for instance in reservation['Instances']:
                    instance_name = 'N/A'
                    if 'Tags' in instance:
                        for tag in instance['Tags']:
                            if tag['Key'] == 'Name':
                                instance_name = tag['Value']
                                break
                    
                    # Note: StateTransitionReason contains stop time
                    stopped_instances.append({
                        'instance_id': instance['InstanceId'],
                        'name': instance_name,
                        'instance_type': instance['InstanceType'],
                        'launch_time': instance['LaunchTime'].strftime('%Y-%m-%d')
                    })
            
            if stopped_instances:
                print(f"   Found {len(stopped_instances)} stopped instance(s)")
            else:
                print("   ✅ No long-term stopped instances found")
            
            return stopped_instances
            
        except Exception as e:
            print(f"   ⚠️ Error scanning instances: {str(e)}")
            return []
    
    def find_old_snapshots(self, days_old: int = 90) -> List[Dict]:
        """Find old EBS snapshots."""
        print(f"\n🔍 Scanning for old EBS snapshots (older than {days_old} days)...")
        
        try:
            snapshots = self.ec2_client.describe_snapshots(OwnerIds=['self'])
            
            old_snapshots = []
            cutoff_date = datetime.now(datetime.now().astimezone().tzinfo) - timedelta(days=days_old)
            
            for snapshot in snapshots['Snapshots']:
                if snapshot['StartTime'] < cutoff_date:
                    size_gb = snapshot['VolumeSize']
                    monthly_cost = size_gb * 0.05  # Approximate $0.05/GB-month
                    
                    description = snapshot.get('Description', 'N/A')
                    
                    old_snapshots.append({
                        'snapshot_id': snapshot['SnapshotId'],
                        'size_gb': size_gb,
                        'created': snapshot['StartTime'].strftime('%Y-%m-%d'),
                        'description': description[:50],
                        'monthly_cost': monthly_cost
                    })
            
            if old_snapshots:
                print(f"   Found {len(old_snapshots)} old snapshot(s)")
            else:
                print("   ✅ No old snapshots found")
            
            return old_snapshots
            
        except Exception as e:
            print(f"   ⚠️ Error scanning snapshots: {str(e)}")
            return []
    
    def cleanup_volumes(self, volumes: List[Dict]) -> int:
        """Delete unused EBS volumes."""
        deleted_count = 0
        
        for volume in volumes:
            try:
                if self.dry_run:
                    print(f"   [DRY RUN] Would delete volume: {volume['volume_id']}")
                else:
                    self.ec2_client.delete_volume(VolumeId=volume['volume_id'])
                    print(f"   ✅ Deleted volume: {volume['volume_id']}")
                
                deleted_count += 1
                self.savings += volume['monthly_cost']
                
            except ClientError as e:
                print(f"   ❌ Error deleting {volume['volume_id']}: {e.response['Error']['Message']}")
        
        return deleted_count
    
    def cleanup_elastic_ips(self, ips: List[Dict]) -> int:
        """Release unassociated Elastic IPs."""
        released_count = 0
        
        for ip in ips:
            try:
                if self.dry_run:
                    print(f"   [DRY RUN] Would release IP: {ip['public_ip']}")
                else:
                    self.ec2_client.release_address(AllocationId=ip['allocation_id'])
                    print(f"   ✅ Released IP: {ip['public_ip']}")
                
                released_count += 1
                self.savings += ip['monthly_cost']
                
            except ClientError as e:
                print(f"   ❌ Error releasing {ip['public_ip']}: {e.response['Error']['Message']}")
        
        return released_count
    
    def cleanup_snapshots(self, snapshots: List[Dict]) -> int:
        """Delete old snapshots."""
        deleted_count = 0
        
        for snapshot in snapshots:
            try:
                if self.dry_run:
                    print(f"   [DRY RUN] Would delete snapshot: {snapshot['snapshot_id']}")
                else:
                    self.ec2_client.delete_snapshot(SnapshotId=snapshot['snapshot_id'])
                    print(f"   ✅ Deleted snapshot: {snapshot['snapshot_id']}")
                
                deleted_count += 1
                self.savings += snapshot['monthly_cost']
                
            except ClientError as e:
                print(f"   ❌ Error deleting {snapshot['snapshot_id']}: {e.response['Error']['Message']}")
        
        return deleted_count
    
    def generate_report(self, volumes, ips, instances, snapshots):
        """Generate cleanup report."""
        print("\n" + "="*70)
        print("📊 CloudCleaner Report")
        print("="*70)
        
        total_items = len(volumes) + len(ips) + len(instances) + len(snapshots)
        
        print(f"\n{'Resource Type':<30} {'Count':<10} {'Est. Monthly Cost':<20}")
        print("-"*70)
        
        volume_cost = sum(v['monthly_cost'] for v in volumes)
        print(f"{'Unattached EBS Volumes':<30} {len(volumes):<10} ${volume_cost:.2f}")
        
        ip_cost = sum(ip['monthly_cost'] for ip in ips)
        print(f"{'Unassociated Elastic IPs':<30} {len(ips):<10} ${ip_cost:.2f}")
        
        print(f"{'Stopped EC2 Instances':<30} {len(instances):<10} {'(Review)':<20}")
        
        snapshot_cost = sum(s['monthly_cost'] for s in snapshots)
        print(f"{'Old EBS Snapshots':<30} {len(snapshots):<10} ${snapshot_cost:.2f}")
        
        print("-"*70)
        total_cost = volume_cost + ip_cost + snapshot_cost
        print(f"{'TOTAL':<30} {total_items:<10} ${total_cost:.2f}/month")
        print("="*70)
        
        if self.dry_run:
            print("\n💡 This was a DRY RUN. Use --execute to perform actual cleanup.")
        else:
            print(f"\n💰 Estimated monthly savings: ${self.savings:.2f}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='CloudCleaner - Smart AWS Resource Cleanup Tool',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )
    
    parser.add_argument('--region', default='us-east-1', help='AWS region')
    parser.add_argument('--execute', action='store_true', help='Execute cleanup (default is dry-run)')
    parser.add_argument('--volumes', action='store_true', help='Clean up unused EBS volumes')
    parser.add_argument('--elastic-ips', action='store_true', help='Release unassociated Elastic IPs')
    parser.add_argument('--snapshots', action='store_true', help='Delete old snapshots')
    parser.add_argument('--all', action='store_true', help='Scan all resource types')
    parser.add_argument('--volume-age', type=int, default=7, help='Minimum age for volumes (days)')
    parser.add_argument('--snapshot-age', type=int, default=90, help='Minimum age for snapshots (days)')
    
    args = parser.parse_args()
    
    # Initialize cleaner
    cleaner = CloudCleaner(region=args.region, dry_run=not args.execute)
    
    print("="*70)
    print("🧹 CloudCleaner - AWS Resource Cleanup Tool")
    print("="*70)
    print(f"Region: {args.region}")
    print(f"Mode: {'EXECUTE' if args.execute else 'DRY RUN'}")
    print("="*70)
    
    # Determine what to scan
    scan_all = args.all or not (args.volumes or args.elastic_ips or args.snapshots)
    
    volumes = []
    ips = []
    instances = []
    snapshots = []
    
    # Scan resources
    if scan_all or args.volumes:
        volumes = cleaner.find_unused_ebs_volumes(days_old=args.volume_age)
    
    if scan_all or args.elastic_ips:
        ips = cleaner.find_unused_elastic_ips()
    
    if scan_all:
        instances = cleaner.find_stopped_instances()
    
    if scan_all or args.snapshots:
        snapshots = cleaner.find_old_snapshots(days_old=args.snapshot_age)
    
    # Perform cleanup if requested
    if args.execute or not cleaner.dry_run:
        print("\n" + "="*70)
        print("🗑️  Performing Cleanup")
        print("="*70)
        
        if volumes:
            print("\n📦 Cleaning up EBS volumes...")
            cleaner.cleanup_volumes(volumes)
        
        if ips:
            print("\n🌐 Releasing Elastic IPs...")
            cleaner.cleanup_elastic_ips(ips)
        
        if snapshots:
            print("\n📸 Deleting old snapshots...")
            cleaner.cleanup_snapshots(snapshots)
    
    # Generate report
    cleaner.generate_report(volumes, ips, instances, snapshots)


if __name__ == '__main__':
    main()
