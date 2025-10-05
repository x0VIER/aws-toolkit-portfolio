
import argparse
import boto3
from botocore.exceptions import ClientError
import sys

class TransitGatewayManager:
    """
    Manages AWS Transit Gateway (TGW) resources, including creation, VPC attachments,
    and route table configurations across multiple AWS accounts.
    """

    def __init__(self, region, profile=None):
        """
        Initializes the TransitGatewayManager with a specified AWS region and optional profile.

        Args:
            region (str): The AWS region to operate in (e.g., 'us-east-1').
            profile (str, optional): The AWS CLI profile to use. Defaults to None.
        """
        self.region = region
        if profile:
            self.session = boto3.Session(profile_name=profile, region_name=region)
        else:
            self.session = boto3.Session(region_name=region)
        self.ec2_client = self.session.client('ec2')

    def _get_client_for_account(self, account_id=None):
        """
        Returns an EC2 client, potentially assuming a role for cross-account operations.

        Args:
            account_id (str, optional): The target AWS account ID for cross-account operations.
                                        If None, uses the current account's client. Defaults to None.

        Returns:
            boto3.client: An EC2 client instance.
        """
        if account_id:
            # IMPORTANT: For true cross-account operations, you would typically assume an IAM role
            # in the target account using AWS STS (Security Token Service). This example
            # assumes that the credentials used to run the script have permissions
            # to manage resources in the target account, or that a suitable profile
            # with cross-account access is configured. A robust implementation would look like:
            #
            # sts_client = self.session.client(\'sts\')
            # assumed_role = sts_client.assume_role(
            #     RoleArn=f\'arn:aws:iam::{account_id}:role/YourCrossAccountRole\',
            #     RoleSessionName=\'TransitLinkCrossAccountSession\'
            # )
            # credentials = assumed_role[\'Credentials\']
            # return boto3.client(
            #     \'ec2\',
            #     region_name=self.region,
            #     aws_access_key_id=credentials[\'AccessKeyId\'],
            #     aws_secret_access_key=credentials[\'SecretAccessKey\'],
            #     aws_session_token=credentials[\'SessionToken\']
            # )
        return self.ec2_client

    def _create_tags(self, resource_id, tags, client):
        """
        Helper function to create tags for an AWS resource.

        Args:
            resource_id (str): The ID of the resource to tag.
            tags (list): A list of dictionaries, each with 'Key' and 'Value'.
            client (boto3.client): The boto3 client to use for tagging.
        """
        if tags:
            try:
                client.create_tags(Resources=[resource_id], Tags=tags)
                print(f"Successfully tagged resource {resource_id}.")
            except ClientError as e:
                print(f"Error tagging resource {resource_id}: {e}")
                raise

    def create_transit_gateway(self, name, description, tags=None, **kwargs):
        """
        Creates a new AWS Transit Gateway.

        Args:
            name (str): The name tag for the Transit Gateway.
            description (str): A description for the Transit Gateway.
            tags (list, optional): A list of dictionaries for tags. Defaults to None.
            **kwargs: Additional arguments for create_transit_gateway API call.

        Returns:
            dict: The created Transit Gateway details.
        """
        print(f"Attempting to create Transit Gateway '{name}'...")
        try:
            response = self.ec2_client.create_transit_gateway(
                Description=description,
                TagSpecifications=[{'ResourceType': 'transit-gateway', 'Tags': tags or []}],
                **kwargs
            )
            tgw = response['TransitGateway']
            self.ec2_client.create_tags(Resources=[tgw['TransitGatewayId']], Tags=[{'Key': 'Name', 'Value': name}])
            print(f"Transit Gateway '{name}' ({tgw['TransitGatewayId']}) created successfully.")
            return tgw
        except ClientError as e:
            if e.response['Error']['Code'] == 'TransitGatewayLimitExceeded':
                print(f"Error: Transit Gateway limit exceeded. {e}")
            else:
                print(f"Error creating Transit Gateway '{name}': {e}")
            raise

    def delete_transit_gateway(self, tgw_id):
        """
        Deletes an existing AWS Transit Gateway.

        Args:
            tgw_id (str): The ID of the Transit Gateway to delete.

        Returns:
            dict: The deleted Transit Gateway details.
        """
        print(f"Attempting to delete Transit Gateway '{tgw_id}'...")
        try:
            response = self.ec2_client.delete_transit_gateway(TransitGatewayId=tgw_id)
            print(f"Transit Gateway '{tgw_id}' deletion initiated successfully.")
            return response['TransitGateway']
        except ClientError as e:
            print(f"Error deleting Transit Gateway '{tgw_id}': {e}")
            raise

    def get_transit_gateway(self, name=None, tgw_id=None):
        """
        Retrieves details of a Transit Gateway by name or ID.

        Args:
            name (str, optional): The name tag of the Transit Gateway. Defaults to None.
            tgw_id (str, optional): The ID of the Transit Gateway. Defaults to None.

        Returns:
            dict or None: The Transit Gateway details if found, otherwise None.
        """
        filters = []
        if tgw_id:
            filters.append({'Name': 'transit-gateway-id', 'Values': [tgw_id]})
        if name:
            filters.append({'Name': 'tag:Name', 'Values': [name]})

        if not filters:
            raise ValueError("Either 'name' or 'tgw_id' must be provided.")

        try:
            response = self.ec2_client.describe_transit_gateways(Filters=filters)
            tgws = response['TransitGateways']
            if tgws:
                return tgws[0]
            return None
        except ClientError as e:
            print(f"Error describing Transit Gateway: {e}")
            raise

    def attach_vpc(self, tgw_id, vpc_id, subnet_ids, account_id=None):
        """
        Attaches a VPC to a Transit Gateway.

        Args:
            tgw_id (str): The ID of the Transit Gateway.
            vpc_id (str): The ID of the VPC to attach.
            subnet_ids (list): A list of subnet IDs from the VPC to associate with the attachment.
            account_id (str, optional): The AWS account ID of the VPC if cross-account. Defaults to None.

        Returns:
            dict: The Transit Gateway VPC attachment details.
        """
        client = self._get_client_for_account(account_id)
        print(f"Attempting to attach VPC '{vpc_id}' to TGW '{tgw_id}'...")
        try:
            response = client.create_transit_gateway_vpc_attachment(
                TransitGatewayId=tgw_id,
                VpcId=vpc_id,
                SubnetIds=subnet_ids,
                Options={'DnsSupport': 'enable', 'Ipv6Support': 'disable'}
            )
            attachment = response['TransitGatewayVpcAttachment']
            print(f"VPC '{vpc_id}' attachment ({attachment['TransitGatewayAttachmentId']}) initiated successfully.")
            return attachment
        except ClientError as e:
            print(f"Error attaching VPC '{vpc_id}' to TGW '{tgw_id}': {e}")
            raise

    def detach_vpc(self, tgw_attachment_id):
        """
        Detaches a VPC from a Transit Gateway.

        Args:
            tgw_attachment_id (str): The ID of the Transit Gateway VPC attachment to detach.

        Returns:
            dict: The Transit Gateway VPC attachment details.
        """
        print(f"Attempting to detach TGW attachment '{tgw_attachment_id}'...")
        try:
            response = self.ec2_client.delete_transit_gateway_vpc_attachment(
                TransitGatewayAttachmentId=tgw_attachment_id
            )
            print(f"TGW attachment '{tgw_attachment_id}' detachment initiated successfully.")
            return response['TransitGatewayVpcAttachment']
        except ClientError as e:
            print(f"Error detaching TGW attachment '{tgw_attachment_id}': {e}")
            raise

    def create_tgw_route_table(self, tgw_id, name, tags=None):
        """
        Creates a new Transit Gateway Route Table.

        Args:
            tgw_id (str): The ID of the Transit Gateway.
            name (str): The name tag for the route table.
            tags (list, optional): A list of dictionaries for tags. Defaults to None.

        Returns:
            dict: The created Transit Gateway Route Table details.
        """
        print(f"Attempting to create TGW Route Table '{name}' for TGW '{tgw_id}'...")
        try:
            response = self.ec2_client.create_transit_gateway_route_table(
                TransitGatewayId=tgw_id,
                TagSpecifications=[{'ResourceType': 'transit-gateway-route-table', 'Tags': tags or []}]
            )
            rtb = response['TransitGatewayRouteTable']
            self.ec2_client.create_tags(Resources=[rtb['TransitGatewayRouteTableId']], Tags=[{'Key': 'Name', 'Value': name}])
            print(f"TGW Route Table '{name}' ({rtb['TransitGatewayRouteTableId']}) created successfully.")
            return rtb
        except ClientError as e:
            print(f"Error creating TGW Route Table '{name}': {e}")
            raise

    def associate_tgw_route_table(self, tgw_attachment_id, tgw_route_table_id):
        """
        Associates a Transit Gateway attachment with a Transit Gateway Route Table.

        Args:
            tgw_attachment_id (str): The ID of the Transit Gateway attachment.
            tgw_route_table_id (str): The ID of the Transit Gateway Route Table.

        Returns:
            dict: The association details.
        """
        print(f"Attempting to associate attachment '{tgw_attachment_id}' with TGW Route Table '{tgw_route_table_id}'...")
        try:
            response = self.ec2_client.associate_transit_gateway_route_table(
                TransitGatewayRouteTableId=tgw_route_table_id,
                TransitGatewayAttachmentId=tgw_attachment_id
            )
            print(f"Association initiated successfully.")
            return response['Association']
        except ClientError as e:
            print(f"Error associating attachment '{tgw_attachment_id}' with TGW Route Table '{tgw_route_table_id}': {e}")
            raise

    def propagate_tgw_route_table(self, tgw_attachment_id, tgw_route_table_id):
        """
        Propagates routes from a Transit Gateway attachment to a Transit Gateway Route Table.

        Args:
            tgw_attachment_id (str): The ID of the Transit Gateway attachment.
            tgw_route_table_id (str): The ID of the Transit Gateway Route Table.

        Returns:
            dict: The propagation details.
        """
        print(f"Attempting to propagate routes from attachment '{tgw_attachment_id}' to TGW Route Table '{tgw_route_table_id}'...")
        try:
            response = self.ec2_client.enable_transit_gateway_route_table_propagation(
                TransitGatewayRouteTableId=tgw_route_table_id,
                TransitGatewayAttachmentId=tgw_attachment_id
            )
            print(f"Propagation initiated successfully.")
            return response['Propagation']
        except ClientError as e:
            print(f"Error propagating routes from attachment '{tgw_attachment_id}' to TGW Route Table '{tgw_route_table_id}': {e}")
            raise

    def create_tgw_static_route(self, tgw_route_table_id, destination_cidr, tgw_attachment_id):
        """
        Creates a static route in a Transit Gateway Route Table.

        Args:
            tgw_route_table_id (str): The ID of the Transit Gateway Route Table.
            destination_cidr (str): The destination CIDR block for the route.
            tgw_attachment_id (str): The ID of the Transit Gateway attachment as the next hop.

        Returns:
            dict: The created route details.
        """
        print(f"Attempting to create static route '{destination_cidr}' in TGW Route Table '{tgw_route_table_id}'...")
        try:
            response = self.ec2_client.create_transit_gateway_route(
                TransitGatewayRouteTableId=tgw_route_table_id,
                DestinationCidrBlock=destination_cidr,
                TransitGatewayAttachmentId=tgw_attachment_id
            )
            print(f"Static route '{destination_cidr}' created successfully.")
            return response['TransitGatewayRoute']
        except ClientError as e:
            print(f"Error creating static route '{destination_cidr}': {e}")
            raise

    def update_vpc_route_tables(self, vpc_id, destination_cidr, tgw_attachment_id, account_id=None):
        """
        Updates VPC route tables to direct traffic through the Transit Gateway attachment.
        This function finds all route tables associated with the VPC and adds/replaces a route.

        Args:
            vpc_id (str): The ID of the VPC.
            destination_cidr (str): The destination CIDR block for the route.
            tgw_attachment_id (str): The ID of the Transit Gateway attachment (next hop).
            account_id (str, optional): The AWS account ID of the VPC if cross-account. Defaults to None.
        """
        client = self._get_client_for_account(account_id)
        print(f"Searching for route tables in VPC '{vpc_id}' to update...")
        try:
            response = client.describe_route_tables(
                Filters=[{'Name': 'vpc-id', 'Values': [vpc_id]}]
            )
            route_tables = response['RouteTables']

            if not route_tables:
                print(f"No route tables found for VPC '{vpc_id}'.")
                return

            for rt in route_tables:
                rt_id = rt['RouteTableId']
                print(f"Updating route table '{rt_id}'...")
                try:
                    # Check if a route to destination_cidr already exists and update it
                    # Otherwise, create a new route
                    client.create_route(
                        RouteTableId=rt_id,
                        DestinationCidrBlock=destination_cidr,
                        TransitGatewayId=tgw_id
                    )
                    print(f"Route to '{destination_cidr}' via TGW '{tgw_attachment_id}' added/updated in '{rt_id}'.")
                except ClientError as e:
                    if e.response['Error']['Code'] == 'RouteAlreadyExists':
                        print(f"Route to '{destination_cidr}' already exists in '{rt_id}'. Attempting to replace...")
                        try:
                            client.replace_route(
                                RouteTableId=rt_id,
                                DestinationCidrBlock=destination_cidr,
                                TransitGatewayId=tgw_id
                            )
                            print(f"Route to '{destination_cidr}' replaced in '{rt_id}'.")
                        except ClientError as replace_e:
                            print(f"Error replacing route in '{rt_id}': {replace_e}")
                    else:
                        print(f"Error adding/updating route in '{rt_id}': {e}")
        except ClientError as e:
            print(f"Error describing route tables for VPC '{vpc_id}': {e}")
            raise

    def list_tgw_attachments(self, tgw_id):
        """
        Lists all attachments for a given Transit Gateway.

        Args:
            tgw_id (str): The ID of the Transit Gateway.

        Returns:
            list: A list of Transit Gateway attachment details.
        """
        print(f"Listing attachments for TGW '{tgw_id}'...")
        try:
            response = self.ec2_client.describe_transit_gateway_attachments(
                Filters=[{'Name': 'transit-gateway-id', 'Values': [tgw_id]}]
            )
            return response['TransitGatewayAttachments']
        except ClientError as e:
            print(f"Error listing TGW attachments for '{tgw_id}': {e}")
            raise

    def list_tgw_route_tables(self, tgw_id):
        """
        Lists all route tables for a given Transit Gateway.

        Args:
            tgw_id (str): The ID of the Transit Gateway.

        Returns:
            list: A list of Transit Gateway route table details.
        """
        print(f"Listing route tables for TGW '{tgw_id}'...")
        try:
            response = self.ec2_client.describe_transit_gateway_route_tables(
                Filters=[{'Name': 'transit-gateway-id', 'Values': [tgw_id]}]
            )
            return response['TransitGatewayRouteTables']
        except ClientError as e:
            print(f"Error listing TGW route tables for '{tgw_id}': {e}")
            raise

def parse_tags(tags_list):
    """
    Parses a list of 'Key=Value' strings into a list of dictionaries for AWS tags.

    Args:
        tags_list (list): A list of strings in 'Key=Value' format.

    Returns:
        list: A list of dictionaries, each with 'Key' and 'Value'.
    """
    parsed_tags = []
    if tags_list:
        for tag_str in tags_list:
            if '=' in tag_str:
                key, value = tag_str.split('=', 1)
                parsed_tags.append({'Key': key, 'Value': value})
            else:
                print(f"Warning: Invalid tag format '{tag_str}'. Expected 'Key=Value'. Skipping.")
    return parsed_tags

def main():
    parser = argparse.ArgumentParser(
        description='Manage AWS Transit Gateway (TGW) resources for multi-VPC and multi-account networking.'
    )
    parser.add_argument('--region', default='us-east-1', help='AWS region (default: us-east-1)')
    parser.add_argument('--profile', help='AWS CLI profile to use')

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # TGW commands
    tgw_parser = subparsers.add_parser('tgw', help='Transit Gateway operations')
    tgw_subparsers = tgw_parser.add_subparsers(dest='tgw_command', help='TGW subcommands')

    # TGW Create
    tgw_create_parser = tgw_subparsers.add_parser('create', help='Create a Transit Gateway')
    tgw_create_parser.add_argument('--name', required=True, help='Name tag for the Transit Gateway')
    tgw_create_parser.add_argument('--description', required=True, help='Description for the Transit Gateway')
    tgw_create_parser.add_argument('--tags', nargs='*', help='Tags in Key=Value format (e.g., Project=TransitLink)')

    # TGW Delete
    tgw_delete_parser = tgw_subparsers.add_parser('delete', help='Delete a Transit Gateway')
    tgw_delete_parser.add_argument('--id', required=True, help='ID of the Transit Gateway to delete')

    # TGW Get
    tgw_get_parser = tgw_subparsers.add_parser('get', help='Get Transit Gateway details')
    tgw_get_parser.add_argument('--name', help='Name tag of the Transit Gateway')
    tgw_get_parser.add_argument('--id', help='ID of the Transit Gateway')

    # VPC Attachment commands
    vpc_parser = subparsers.add_parser('vpc', help='VPC attachment operations')
    vpc_subparsers = vpc_parser.add_subparsers(dest='vpc_command', help='VPC subcommands')

    # VPC Attach
    vpc_attach_parser = vpc_subparsers.add_parser('attach', help='Attach a VPC to a Transit Gateway')
    vpc_attach_parser.add_argument('--tgw-id', required=True, help='ID of the Transit Gateway')
    vpc_attach_parser.add_argument('--vpc-id', required=True, help='ID of the VPC to attach')
    vpc_attach_parser.add_argument('--subnet-ids', nargs='+', required=True, help='List of subnet IDs for the attachment')
    vpc_attach_parser.add_argument('--account-id', help='AWS account ID of the VPC if cross-account')

    # VPC Detach
    vpc_detach_parser = vpc_subparsers.add_parser('detach', help='Detach a VPC from a Transit Gateway')
    vpc_detach_parser.add_argument('--attachment-id', required=True, help='ID of the TGW VPC attachment to detach')

    # TGW Route Table commands
    rtb_parser = subparsers.add_parser('route-table', help='Transit Gateway Route Table operations')
    rtb_subparsers = rtb_parser.add_subparsers(dest='rtb_command', help='Route Table subcommands')

    # RT Create
    rtb_create_parser = rtb_subparsers.add_parser('create', help='Create a TGW Route Table')
    rtb_create_parser.add_argument('--tgw-id', required=True, help='ID of the Transit Gateway')
    rtb_create_parser.add_argument('--name', required=True, help='Name tag for the TGW Route Table')
    rtb_create_parser.add_argument('--tags', nargs='*', help='Tags in Key=Value format')

    # RT Associate
    rtb_associate_parser = rtb_subparsers.add_parser('associate', help='Associate TGW attachment with a TGW Route Table')
    rtb_associate_parser.add_argument('--attachment-id', required=True, help='ID of the TGW attachment')
    rtb_associate_parser.add_argument('--tgw-route-table-id', required=True, help='ID of the TGW Route Table')

    # RT Propagate
    rtb_propagate_parser = rtb_subparsers.add_parser('propagate', help='Propagate routes from TGW attachment to TGW Route Table')
    rtb_propagate_parser.add_argument('--attachment-id', required=True, help='ID of the TGW attachment')
    rtb_propagate_parser.add_argument('--tgw-route-table-id', required=True, help='ID of the TGW Route Table')

    # RT Static
    rtb_static_parser = rtb_subparsers.add_parser('static', help='Create a static route in a TGW Route Table')
    rtb_static_parser.add_argument('--tgw-route-table-id', required=True, help='ID of the TGW Route Table')
    rtb_static_parser.add_argument('--destination-cidr', required=True, help='Destination CIDR block (e.g., 10.0.0.0/16)')
    rtb_static_parser.add_argument('--attachment-id', required=True, help='ID of the TGW attachment (next hop)')

    # VPC Route Update commands
    vpc_rt_update_parser = subparsers.add_parser('vpc-route-update', help='Update VPC route tables to point to TGW')
    vpc_rt_update_parser.add_argument('--vpc-id', required=True, help='ID of the VPC')
    vpc_rt_update_parser.add_argument('--destination-cidr', required=True, help='Destination CIDR block (e.g., 0.0.0.0/0 for default route)')
    vpc_rt_update_parser.add_argument('--tgw-id', required=True, help='ID of the Transit Gateway (next hop)')
    vpc_rt_update_parser.add_argument('--account-id', help='AWS account ID of the VPC if cross-account')

    # List commands
    list_parser = subparsers.add_parser('list', help='List TGW resources')
    list_subparsers = list_parser.add_subparsers(dest='list_command', help='List subcommands')

    # List Attachments
    list_attachments_parser = list_subparsers.add_parser('attachments', help='List TGW attachments')
    list_attachments_parser.add_argument('--tgw-id', required=True, help='ID of the Transit Gateway')

    # List Route Tables
    list_rtbs_parser = list_subparsers.add_parser('route-tables', help='List TGW route tables')
    list_rtbs_parser.add_argument('--tgw-id', required=True, help='ID of the Transit Gateway')

    args = parser.parse_args()

    if not hasattr(args, 'command') or args.command is None:
        parser.print_help()
        sys.exit(1)

    manager = TransitGatewayManager(region=args.region, profile=args.profile)

    try:
        if args.command == 'tgw':
            if args.tgw_command == 'create':
                tags = parse_tags(args.tags)
                manager.create_transit_gateway(name=args.name, description=args.description, tags=tags)
            elif args.tgw_command == 'delete':
                manager.delete_transit_gateway(tgw_id=args.id)
            elif args.tgw_command == 'get':
                tgw = manager.get_transit_gateway(name=args.name, tgw_id=args.id)
                if tgw:
                    print(f"Transit Gateway Details:\n{tgw}")
                else:
                    print("Transit Gateway not found.")

        elif args.command == 'vpc':
            if args.vpc_command == 'attach':
                manager.attach_vpc(tgw_id=args.tgw_id, vpc_id=args.vpc_id, subnet_ids=args.subnet_ids, account_id=args.account_id)
            elif args.vpc_command == 'detach':
                manager.detach_vpc(tgw_attachment_id=args.attachment_id)

        elif args.command == 'route-table':
            if args.rtb_command == 'create':
                tags = parse_tags(args.tags)
                manager.create_tgw_route_table(tgw_id=args.tgw_id, name=args.name, tags=tags)
            elif args.rtb_command == 'associate':
                manager.associate_tgw_route_table(tgw_attachment_id=args.attachment_id, tgw_route_table_id=args.tgw_route_table_id)
            elif args.rtb_command == 'propagate':
                manager.propagate_tgw_route_table(tgw_attachment_id=args.attachment_id, tgw_route_table_id=args.tgw_route_table_id)
            elif args.rtb_command == 'static':
                manager.create_tgw_static_route(tgw_route_table_id=args.tgw_route_table_id, destination_cidr=args.destination_cidr, tgw_attachment_id=args.attachment_id)

        elif args.command == 'vpc-route-update':
            manager.update_vpc_route_tables(vpc_id=args.vpc_id, destination_cidr=args.destination_cidr, tgw_attachment_id=args.tgw_id, account_id=args.account_id)

        elif args.command == 'list':
            if args.list_command == 'attachments':
                attachments = manager.list_tgw_attachments(tgw_id=args.tgw_id)
                print(f"TGW Attachments for '{args.tgw_id}':\n{attachments}")
            elif args.list_command == 'route-tables':
                route_tables = manager.list_tgw_route_tables(tgw_id=args.tgw_id)
                print(f"TGW Route Tables for '{args.tgw_id}':\n{route_tables}")

    except ClientError as e:
        print(f"AWS API Error: {e}")
        sys.exit(1)
    except ValueError as e:
        print(f"Input Error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"An unexpected error occurred: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()

