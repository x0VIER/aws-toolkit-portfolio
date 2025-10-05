
import argparse
import boto3
import logging
import sys

# Configure logging
logging.basicConfig(level=logging.INFO, format=\'%(asctime)s - %(levelname)s - %(message)s\')

class VPCGuardian:
    """
    VPCGuardian is an AWS automation tool designed to monitor VPC security in real-time.
    It detects open ports, misconfigured security groups, and network vulnerabilities,
    with capabilities for automated remediation.
    """

    def __init__(self, region_name=None):
        """
        Initializes the VPCGuardian with an AWS EC2 client.

        Args:
            region_name (str, optional): The AWS region to operate in. If None, uses the default
                                         region from environment variables or AWS config.
        """
        self.ec2_client = boto3.client(\'ec2\', region_name=region_name)
        self.ec2_resource = boto3.resource(\'ec2\', region_name=region_name)
        logging.info(f"VPCGuardian initialized for region: {self.ec2_client.meta.region_name}")

    def _get_all_security_groups(self):
        """
        Retrieves all security groups in the current AWS region.

        Returns:
            list: A list of security group dictionaries.
        """
        try:
            response = self.ec2_client.describe_security_groups()
            return response[\'SecurityGroups\']
        except Exception as e:
            logging.error(f"Error describing security groups: {e}")
            return []

    def _get_all_vpcs(self):
        """
        Retrieves all VPCs in the current AWS region.

        Returns:
            list: A list of VPC dictionaries.
        """
        try:
            response = self.ec2_client.describe_vpcs()
            return response[\'Vpcs\']
        except Exception as e:
            logging.error(f"Error describing VPCs: {e}")
            return []

    def _get_all_network_acls(self):
        """
        Retrieves all Network ACLs in the current AWS region.

        Returns:
            list: A list of Network ACL dictionaries.
        """
        try:
            response = self.ec2_client.describe_network_acls()
            return response[\'NetworkAcls\']
        except Exception as e:
            logging.error(f"Error describing Network ACLs: {e}")
            return []

    def _is_port_open_to_internet(self, ip_permissions):
        """
        Checks if any port in the given IP permissions is open to the entire internet (0.0.0.0/0).

        Args:
            ip_permissions (list): A list of IP permission dictionaries.

        Returns:
            bool: True if any port is open to the internet, False otherwise.
        """
        for perm in ip_permissions:
            for ip_range in perm.get(\'IpRanges\', []):
                if ip_range.get(\'CidrIp\') == \'0.0.0.0/0\':
                    return True
            for ipv6_range in perm.get(\'Ipv6Ranges\', []):
                if ipv6_range.get(\'CidrIpv6\') == \'::/0\':
                    return True
        return False

    def scan_open_ports_and_misconfigured_sgs(self):
        """
        Scans all security groups for overly permissive rules (ports open to 0.0.0.0/0 or ::/0).

        Returns:
            dict: A dictionary containing lists of vulnerable security groups.
        """
        logging.info("Scanning for open ports and misconfigured security groups...")
        vulnerable_sgs = {
            \'ingress_all_ports_open\': [],
            \'ingress_specific_ports_open\': [],
            \'egress_all_ports_open\': [],
            \'egress_specific_ports_open\': []
        }

        security_groups = self._get_all_security_groups()

        for sg in security_groups:
            sg_id = sg[\'GroupId\']
            sg_name = sg.get(\'GroupName\', \'N/A\')
            vpc_id = sg.get(\'VpcId\', \'N/A\')

            # Check Ingress rules
            if self._is_port_open_to_internet(sg.get(\'IpPermissions\', [])):
                # Check if all ports are open
                for perm in sg.get(\'IpPermissions\', []):
                    if perm.get(\'FromPort\') is None and perm.get(\'ToPort\') is None and self._is_port_open_to_internet([perm]):
                        vulnerable_sgs[\'ingress_all_ports_open\'].append({
                            \'GroupId\': sg_id,
                            \'GroupName\': sg_name,
                            \'VpcId\': vpc_id,
                            \'Permissions\': perm
                        })
                        break # Only add once if all ports are open
                else:
                    # Specific ports open to internet
                    for perm in sg.get(\'IpPermissions\', []):
                        if self._is_port_open_to_internet([perm]):
                            vulnerable_sgs[\'ingress_specific_ports_open\'].append({
                                \'GroupId\': sg_id,
                                \'GroupName\': sg_name,
                                \'VpcId\': vpc_id,
                                \'Permissions\': perm
                            })

            # Check Egress rules (less common for direct internet exposure, but good practice)
            if self._is_port_open_to_internet(sg.get(\'IpPermissionsEgress\', [])):
                # Check if all ports are open
                for perm in sg.get(\'IpPermissionsEgress\', []):
                    if perm.get(\'FromPort\') is None and perm.get(\'ToPort\') is None and self._is_port_open_to_internet([perm]):
                        vulnerable_sgs[\'egress_all_ports_open\'].append({
                            \'GroupId\': sg_id,
                            \'GroupName\': sg_name,
                            \'VpcId\': vpc_id,
                            \'Permissions\': perm
                        })
                        break
                else:
                    # Specific ports open to internet
                    for perm in sg.get(\'IpPermissionsEgress\', []):
                        if self._is_port_open_to_internet([perm]):
                            vulnerable_sgs[\'egress_specific_ports_open\'].append({
                                \'GroupId\': sg_id,
                                \'GroupName\': sg_name,
                                \'VpcId\': vpc_id,
                                \'Permissions\': perm
                            })

        logging.info("Security group scan complete.")
        return vulnerable_sgs

    def scan_network_acls_for_vulnerabilities(self):
        """
        Scans Network ACLs for overly permissive rules (e.g., allowing all traffic from 0.0.0.0/0).

        Returns:
            list: A list of dictionaries, each representing a vulnerable Network ACL entry.
        """
        logging.info("Scanning Network ACLs for vulnerabilities...")
        vulnerable_acls = []
        network_acls = self._get_all_network_acls()

        for nacl in network_acls:
            nacl_id = nacl[\'NetworkAclId\']
            vpc_id = nacl.get(\'VpcId\', \'N/A\')
            for entry in nacl.get(\'Entries\', []):
                # Check for ALLOW rules that are overly permissive to the internet
                if entry.get(\'RuleAction\') == \'allow\' and entry.get(\'CidrBlock\') == \'0.0.0.0/0\':
                    # Check if it\'s an ingress rule or egress rule
                    direction = \'ingress\' if not entry.get(\'Egress\') else \'egress\'
                    # Check if all ports are allowed (PortRange is not specified or covers all)
                    if entry.get(\'PortRange\') is None or (entry[\'PortRange\'].get(\'From\') == 0 and entry[\'PortRange\'].get(\'To\') == 65535):
                        vulnerable_acls.append({
                            \'NetworkAclId\': nacl_id,
                            \'VpcId\': vpc_id,
                            \'RuleNumber\': entry.get(\'RuleNumber\'),
                            \'Protocol\': entry.get(\'Protocol\'),
                            \'CidrBlock\': entry.get(\'CidrBlock\'),
                            \'RuleAction\': entry.get(\'RuleAction\'),
                            \'Egress\': entry.get(\'Egress\'),
                            \'Direction\': direction,
                            \'Description\': \'Allows all traffic from/to 0.0.0.0/0 on all ports\'
                        })
                    elif entry.get(\'PortRange\'):
                         vulnerable_acls.append({
                            \'NetworkAclId\': nacl_id,
                            \'VpcId\': vpc_id,
                            \'RuleNumber\': entry.get(\'RuleNumber\'),
                            \'Protocol\': entry.get(\'Protocol\'),
                            \'CidrBlock\': entry.get(\'CidrBlock\'),
                            \'RuleAction\': entry.get(\'RuleAction\'),
                            \'Egress\': entry.get(\'Egress\'),
                            \'Direction\': direction,
                            \'Description\': f"Allows traffic from/to 0.0.0.0/0 on ports {entry[\'PortRange\'].get(\'From\')}-{entry[\'PortRange\'].get(\'To\')}"
                        })

        logging.info("Network ACL scan complete.")
        return vulnerable_acls

    def get_vpc_flow_logs_status(self, vpc_id=None):
        """
        Checks the status of VPC Flow Logs for a specific VPC or all VPCs.

        Args:
            vpc_id (str, optional): The ID of the VPC to check. If None, checks all VPCs.

        Returns:
            dict: A dictionary where keys are VPC IDs and values are their Flow Log status.
        """
        logging.info(f"Checking VPC Flow Logs status for VPC: {vpc_id if vpc_id else \'all\'}")
        flow_log_statuses = {}
        try:
            filters = []
            if vpc_id:
                filters.append({\'Name\': \'resource-id\', \'Values\': [vpc_id]})

            response = self.ec2_client.describe_flow_logs(Filters=filters)
            existing_flow_logs = {fl[\'ResourceId\']: fl for fl in response[\'FlowLogs\']}

            vpcs_to_check = [v for v in self._get_all_vpcs() if v[\'VpcId\'] == vpc_id] if vpc_id else self._get_all_vpcs()

            for vpc in vpcs_to_check:
                current_vpc_id = vpc[\'VpcId\']
                if current_vpc_id in existing_flow_logs:
                    flow_log_statuses[current_vpc_id] = {
                        \'Status\': existing_flow_logs[current_vpc_id][\'FlowLogStatus\'],
                        \'LogDestinationType\': existing_flow_logs[current_vpc_id].get(\'LogDestinationType\'),
                        \'DeliverLogsStatus\': existing_flow_logs[current_vpc_id].get(\'DeliverLogsStatus\'),
                        \'DeliverLogsErrorMessage\': existing_flow_logs[current_vpc_id].get(\'DeliverLogsErrorMessage\')
                    }
                else:
                    flow_log_statuses[current_vpc_id] = {\'Status\': \'NOT_CONFIGURED\'}
        except Exception as e:
            logging.error(f"Error checking VPC Flow Logs status: {e}")
        logging.info("VPC Flow Logs status check complete.")
        return flow_log_statuses

    def get_network_interface_details(self, vpc_id=None):
        """
        Retrieves details for network interfaces within a specific VPC or all VPCs.

        Args:
            vpc_id (str, optional): The ID of the VPC to filter network interfaces. If None, retrieves all.

        Returns:
            list: A list of network interface dictionaries.
        """
        logging.info(f"Retrieving network interface details for VPC: {vpc_id if vpc_id else \'all\'}")
        filters = []
        if vpc_id:
            filters.append({\'Name\': \'vpc-id\', \'Values\': [vpc_id]})

        try:
            response = self.ec2_client.describe_network_interfaces(Filters=filters)
            return response[\'NetworkInterfaces\']
        except Exception as e:
            logging.error(f"Error describing network interfaces: {e}")
            return []

    def get_public_ips_in_vpc(self, vpc_id=None):
        """
        Identifies all public IP addresses associated with instances or network interfaces
        within a specific VPC or all VPCs.

        Args:
            vpc_id (str, optional): The ID of the VPC to filter. If None, checks all VPCs.

        Returns:
            list: A list of dictionaries, each containing public IP details.
        """
        logging.info(f"Identifying public IPs in VPC: {vpc_id if vpc_id else \'all\'}")
        public_ips = []
        try:
            filters = []
            if vpc_id:
                filters.append({\'Name\': \'vpc-id\', \'Values\': [vpc_id]})

            # Get Elastic IPs (EIPs)
            eip_response = self.ec2_client.describe_addresses(Filters=filters)
            for eip in eip_response[\'Addresses\']:
                public_ips.append({
                    \'Type\': \'Elastic IP\',
                    \'PublicIp\': eip.get(\'PublicIp\'),
                    \'AllocationId\': eip.get(\'AllocationId\'),
                    \'InstanceId\': eip.get(\'InstanceId\'),
                    \'NetworkInterfaceId\': eip.get(\'NetworkInterfaceId\'),
                    \'VpcId\': eip.get(\'VpcId\', vpc_id) # EIP might not directly have VpcId if not associated
                })

            # Get public IPs directly assigned to instances (if any, though EIPs are preferred)
            instance_filters = [{\'Name\': \'instance-state-name\', \'Values\': [\'running\']}]
            if vpc_id:
                instance_filters.append({\'Name\': \'vpc-id\', \'Values\': [vpc_id]})

            instances_response = self.ec2_client.describe_instances(Filters=instance_filters)
            for reservation in instances_response[\'Reservations\']:
                for instance in reservation[\'Instances\']:
                    if \'PublicIpAddress\' in instance:
                        public_ips.append({
                            \'Type\': \'Instance Public IP\',
                            \'PublicIp\': instance[\'PublicIpAddress\'],
                            \'InstanceId\': instance[\'InstanceId\'],
                            \'VpcId\': instance[\'VpcId\']
                        })
        except Exception as e:
            logging.error(f"Error identifying public IPs: {e}")
        logging.info("Public IP identification complete.")
        return public_ips

    def revoke_security_group_rule(self, group_id, ip_permissions, is_egress=False):
        """
        Revokes a specific security group rule.

        Args:
            group_id (str): The ID of the security group.
            ip_permissions (dict): The IP permissions dictionary of the rule to revoke.
            is_egress (bool): True if it\'s an egress rule, False for ingress.

        Returns:
            bool: True if revocation was successful, False otherwise.
        """
        try:
            if is_egress:
                self.ec2_client.revoke_security_group_egress(
                    GroupId=group_id,
                    IpPermissions=[ip_permissions]
                )
                logging.info(f"Successfully revoked egress rule from SG {group_id}: {ip_permissions}")
            else:
                self.ec2_client.revoke_security_group_ingress(
                    GroupId=group_id,
                    IpPermissions=[ip_permissions]
                )
                logging.info(f"Successfully revoked ingress rule from SG {group_id}: {ip_permissions}")
            return True
        except Exception as e:
            logging.error(f"Error revoking rule from SG {group_id}: {e}")
            return False

    def remediate_misconfigured_sgs(self, dry_run=True):
        """
        Remediates misconfigured security groups by revoking overly permissive rules.

        Args:
            dry_run (bool): If True, only reports actions without making changes. Defaults to True.

        Returns:
            dict: A dictionary summarizing remediation actions.
        """
        logging.info(f"Initiating remediation for misconfigured security groups (Dry Run: {dry_run})...")
        remediation_summary = {
            \'attempted\': 0,
            \'successful\': 0,
            \'failed\': 0,
            \'dry_run\': dry_run
        }

        vulnerable_sgs = self.scan_open_ports_and_misconfigured_sgs()

        for rule_type in [\'ingress_all_ports_open\', \'ingress_specific_ports_open\', \'egress_all_ports_open\', \'egress_specific_ports_open\']:
            is_egress = \'egress\' in rule_type
            for sg_info in vulnerable_sgs[rule_type]:
                sg_id = sg_info[\'GroupId\']
                permissions = sg_info[\'Permissions\']
                logging.warning(f"Found vulnerable rule in SG {sg_id} ({sg_info[\'GroupName\']}): {permissions}")

                remediation_summary[\'attempted\'] += 1
                if not dry_run:
                    if self.revoke_security_group_rule(sg_id, permissions, is_egress):
                        remediation_summary[\'successful\'] += 1
                    else:
                        remediation_summary[\'failed\'] += 1
                else:
                    logging.info(f"Dry run: Would revoke rule from SG {sg_id}: {permissions}")

        logging.info("Security group remediation complete.")
        return remediation_summary

def main():
    """
    Main function to parse arguments and run VPCGuardian.
    """
    parser = argparse.ArgumentParser(
        description="VPCGuardian: Real-time VPC security monitor and remediation tool."
    )
    parser.add_argument(
        "--region",
        type=str,
        help="AWS region to operate in (e.g., us-east-1)."
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Scan command
    scan_parser = subparsers.add_parser("scan", help="Scan VPC for security vulnerabilities.")
    scan_parser.add_argument(
        "--type",
        choices=["all", "sgs", "acls", "flowlogs", "publicips"],
        default="all",
        help="Type of scan to perform: security groups (sgs), network ACLs (acls), flow logs (flowlogs), public IPs (publicips), or all."
    )
    scan_parser.add_argument(
        "--vpc-id",
        type=str,
        help="Optional VPC ID to narrow down the scan."
    )

    # Remediate command
    remediate_parser = subparsers.add_parser("remediate", help="Remediate misconfigured security groups.")
    remediate_parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Perform a dry run without making actual changes."
    )

    args = parser.parse_args()

    guardian = VPCGuardian(region_name=args.region)

    if args.command == "scan":
        if args.type == "sgs" or args.type == "all":
            vulnerable_sgs = guardian.scan_open_ports_and_misconfigured_sgs()
            print("\n--- Vulnerable Security Groups ---")
            for sg_type, sgs in vulnerable_sgs.items():
                if sgs:
                    print(f"  {sg_type.replace(\'_\', \' \').title()}:")
                    for sg in sgs:
                        print(f"    SG ID: {sg[\'GroupId"]}, Name: {sg[\'GroupName"]}, VPC: {sg[\'VpcId"]}, Permissions: {sg[\'Permissions
']}")
                else:
                    print(f"  No {sg_type.replace(\'_\', \' \').title()} found.")

        if args.type == "acls" or args.type == "all":
            vulnerable_acls = guardian.scan_network_acls_for_vulnerabilities()
            print("\n--- Vulnerable Network ACLs ---")
            if vulnerable_acls:
                for acl in vulnerable_acls:
                    print(f"  NACL ID: {acl[\'NetworkAclId"]}, VPC: {acl[\'VpcId"]}, Rule: {acl[\'RuleNumber
']}, Direction: {acl[\'Direction
']}, Description: {acl[\'Description
']}")
            else:
                print("  No vulnerable Network ACLs found.")

        if args.type == "flowlogs" or args.type == "all":
            flow_log_status = guardian.get_vpc_flow_logs_status(vpc_id=args.vpc_id)
            print("\n--- VPC Flow Logs Status ---")
            if flow_log_status:
                for vpc_id, status in flow_log_status.items():
                    print(f"  VPC ID: {vpc_id}, Status: {status[\'Status
']}, Destination Type: {status.get(\'LogDestinationType\', \'N/A\')}")
                    if status.get(\'DeliverLogsStatus\') == \'FAILED\':
                        print(f"    Delivery Error: {status.get(\'DeliverLogsErrorMessage\', \'Unknown error\')}")
            else:
                print("  No VPC Flow Log statuses found.")

        if args.type == "publicips" or args.type == "all":
            public_ips = guardian.get_public_ips_in_vpc(vpc_id=args.vpc_id)
            print("\n--- Public IP Addresses ---")
            if public_ips:
                for ip in public_ips:
                    print(f"  Type: {ip[\'Type
']}, IP: {ip[\'PublicIp
']}, VPC: {ip.get(\'VpcId\', \'N/A\')}, Instance/NI: {ip.get(\'InstanceId\', ip.get(\'NetworkInterfaceId\', \'N/A\'))}")
            else:
                print("  No public IP addresses found.")

    elif args.command == "remediate":
        remediation_results = guardian.remediate_misconfigured_sgs(dry_run=args.dry_run)
        print("\n--- Remediation Summary ---")
        print(f"  Dry Run: {remediation_results[\'dry_run
']}")
        print(f"  Attempted remediations: {remediation_results[\'attempted
']}")
        print(f"  Successful remediations: {remediation_results[\'successful
']}")
        print(f"  Failed remediations: {remediation_results[\'failed
']}")

    else:
        parser.print_help()

if __name__ == \'__main__\':
    main()

