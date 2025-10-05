
import argparse
import boto3
import networkx as nx
from pyvis.network import Network
import os

class VPCVisualizer:
    """
    A tool to generate interactive visual maps of AWS VPC architecture.

    This class connects to AWS using boto3, retrieves VPC components like
    subnets, route tables, gateways, and peering connections, and then
    uses NetworkX and Pyvis to create an interactive HTML visualization.
    """

    def __init__(self, region_name=None, profile_name=None):
        """
        Initializes the VPCVisualizer with AWS credentials.

        Args:
            region_name (str, optional): The AWS region to connect to.
                                         If None, uses default from environment/config.
            profile_name (str, optional): The AWS shared credentials file profile
                                          to use. If None, uses default.
        """
        self.session = boto3.Session(region_name=region_name, profile_name=profile_name)
        self.ec2_client = self.session.client('ec2')
        self.graph = nx.DiGraph()
        self.net = Network(height="750px", width="100%", bgcolor="#222222", font_color="#ffffff",
                           notebook=True, cdn_resources='remote')
        self.net.set_options("""
        var options = {
          "physics": {
            "forceAtlas2Based": {
              "gravitationalConstant": -50,
              "centralGravity": 0.01,
              "springLength": 100,
              "springConstant": 0.08
            },
            "minVelocity": 0.75,
            "solver": "forceAtlas2Based"
          }
        }
        """)

    def _add_node(self, node_id, label, node_type, color='#1abc9c', shape='box', title=''):
        """
        Adds a node to the graph and the Pyvis network.

        Args:
            node_id (str): Unique identifier for the node.
            label (str): Text label for the node.
            node_type (str): Categorical type of the node (e.g., 'VPC', 'Subnet').
            color (str): Hex color code for the node.
            shape (str): Shape of the node (e.g., 'box', 'ellipse').
            title (str): HTML title attribute for hover information.
        """
        self.graph.add_node(node_id, label=label, type=node_type, color=color, shape=shape, title=title)
        self.net.add_node(node_id, label=label, color=color, shape=shape, title=title)

    def _add_edge(self, source, target, label='', color='#888888', arrows='to'):
        """
        Adds an edge to the graph and the Pyvis network.

        Args:
            source (str): Source node ID.
            target (str): Target node ID.
            label (str): Label for the edge.
            color (str): Hex color code for the edge.
            arrows (str): Arrow direction (e.g., 'to', 'from', 'to;from').
        """
        self.graph.add_edge(source, target, label=label, color=color, arrows=arrows)
        self.net.add_edge(source, target, label=label, color=color, arrows=arrows)

    def _get_vpc_details(self, vpc_id):
        """
        Retrieves detailed information for a given VPC.

        Args:
            vpc_id (str): The ID of the VPC.

        Returns:
            dict: A dictionary containing VPC details, or None if not found.
        """
        try:
            response = self.ec2_client.describe_vpcs(VpcIds=[vpc_id])
            if response['Vpcs']:
                return response['Vpcs'][0]
            return None
        except Exception as e:
            print(f"Error describing VPC {vpc_id}: {e}")
            return None

    def _get_tag_value(self, tags, key, default='N/A'):
        """
        Helper to extract a tag value from a list of tags.
        """
        if tags:
            for tag in tags:
                if tag['Key'] == key:
                    return tag['Value']
        return default

    def visualize_vpc(self, vpc_id):
        """
        Generates an interactive visualization for a specified VPC.

        Args:
            vpc_id (str): The ID of the VPC to visualize.
        """
        print(f"Fetching details for VPC: {vpc_id}...")
        vpc = self._get_vpc_details(vpc_id)
        if not vpc:
            print(f"VPC {vpc_id} not found or inaccessible.")
            return

        vpc_name = self._get_tag_value(vpc.get('Tags'), 'Name', vpc_id)
        vpc_cidr = vpc.get('CidrBlock', 'N/A')
        vpc_title = f"<b>VPC:</b> {vpc_name}<br><b>ID:</b> {vpc_id}<br><b>CIDR:</b> {vpc_cidr}"
        self._add_node(vpc_id, vpc_name, 'VPC', color='#3498db', shape='database', title=vpc_title)

        # Subnets
        print("Fetching subnets...")
        try:
            subnets_response = self.ec2_client.describe_subnets(Filters=[{'Name': 'vpc-id', 'Values': [vpc_id]}])
            for subnet in subnets_response['Subnets']:
                subnet_id = subnet['SubnetId']
                subnet_name = self._get_tag_value(subnet.get('Tags'), 'Name', subnet_id)
                subnet_cidr = subnet['CidrBlock']
                az = subnet['AvailabilityZone']
                subnet_title = f"<b>Subnet:</b> {subnet_name}<br><b>ID:</b> {subnet_id}<br><b>CIDR:</b> {subnet_cidr}<br><b>AZ:</b> {az}"
                self._add_node(subnet_id, subnet_name, 'Subnet', color='#2ecc71', shape='box', title=subnet_title)
                self._add_edge(vpc_id, subnet_id, label='contains', color='#555555')
        except Exception as e:
            print(f"Error fetching subnets: {e}")

        # Internet Gateways
        print("Fetching Internet Gateways...")
        try:
            igws_response = self.ec2_client.describe_internet_gateways(Filters=[{'Name': 'attachment.vpc-id', 'Values': [vpc_id]}])
            for igw in igws_response['InternetGateways']:
                igw_id = igw['InternetGatewayId']
                igw_name = self._get_tag_value(igw.get('Tags'), 'Name', igw_id)
                igw_title = f"<b>Internet Gateway:</b> {igw_name}<br><b>ID:</b> {igw_id}"
                self._add_node(igw_id, igw_name, 'IGW', color='#f1c40f', shape='triangle', title=igw_title)
                self._add_edge(vpc_id, igw_id, label='attached to', color='#555555')
        except Exception as e:
            print(f"Error fetching Internet Gateways: {e}")

        # NAT Gateways
        print("Fetching NAT Gateways...")
        try:
            nat_response = self.ec2_client.describe_nat_gateways(Filters=[{'Name': 'vpc-id', 'Values': [vpc_id]}])
            for nat in nat_response['NatGateways']:
                nat_id = nat['NatGatewayId']
                nat_name = self._get_tag_value(nat.get('Tags'), 'Name', nat_id)
                nat_state = nat['State']
                nat_subnet_id = nat['SubnetId']
                nat_title = f"<b>NAT Gateway:</b> {nat_name}<br><b>ID:</b> {nat_id}<br><b>State:</b> {nat_state}"
                self._add_node(nat_id, nat_name, 'NAT Gateway', color='#e67e22', shape='diamond', title=nat_title)
                self._add_edge(nat_subnet_id, nat_id, label='resides in', color='#555555')
                self._add_edge(nat_id, vpc_id, label='routes to', color='#555555', arrows='from') # NAT routes traffic from subnet to outside VPC
        except Exception as e:
            print(f"Error fetching NAT Gateways: {e}")

        # VPC Peering Connections
        print("Fetching VPC Peering Connections...")
        try:
            peering_response = self.ec2_client.describe_vpc_peering_connections(Filters=[
                {'Name': 'requester-vpc-info.vpc-id', 'Values': [vpc_id]},
                {'Name': 'accepter-vpc-info.vpc-id', 'Values': [vpc_id]}
            ])
            for peering in peering_response['VpcPeeringConnections']:
                peering_id = peering['VpcPeeringConnectionId']
                status = peering['Status']['Code']
                if status == 'active':
                    requester_vpc_id = peering['RequesterVpcInfo']['VpcId']
                    accepter_vpc_id = peering['AccepterVpcInfo']['VpcId']
                    
                    # Ensure both VPCs are added as nodes if they are not the current VPC
                    if requester_vpc_id != vpc_id and not self.graph.has_node(requester_vpc_id):
                        req_vpc_details = self._get_vpc_details(requester_vpc_id)
                        if req_vpc_details:
                            req_vpc_name = self._get_tag_value(req_vpc_details.get('Tags'), 'Name', requester_vpc_id)
                            req_vpc_cidr = req_vpc_details.get('CidrBlock', 'N/A')
                            req_vpc_title = f"<b>VPC:</b> {req_vpc_name}<br><b>ID:</b> {requester_vpc_id}<br><b>CIDR:</b> {req_vpc_cidr}"
                            self._add_node(requester_vpc_id, req_vpc_name, 'VPC', color='#3498db', shape='database', title=req_vpc_title)

                    if accepter_vpc_id != vpc_id and not self.graph.has_node(accepter_vpc_id):
                        acc_vpc_details = self._get_vpc_details(accepter_vpc_id)
                        if acc_vpc_details:
                            acc_vpc_name = self._get_tag_value(acc_vpc_details.get('Tags'), 'Name', accepter_vpc_id)
                            acc_vpc_cidr = acc_vpc_details.get('CidrBlock', 'N/A')
                            acc_vpc_title = f"<b>VPC:</b> {acc_vpc_name}<br><b>ID:</b> {accepter_vpc_id}<br><b>CIDR:</b> {acc_vpc_cidr}"
                            self._add_node(accepter_vpc_id, acc_vpc_name, 'VPC', color='#3498db', shape='database', title=acc_vpc_title)

                    peering_title = f"<b>Peering:</b> {peering_id}<br><b>Status:</b> {status}"
                    self._add_node(peering_id, 'Peering', 'Peering', color='#9b59b6', shape='dot', title=peering_title)
                    self._add_edge(requester_vpc_id, peering_id, label='peers with', color='#9b59b6')
                    self._add_edge(peering_id, accepter_vpc_id, label='peers with', color='#9b59b6')
        except Exception as e:
            print(f"Error fetching VPC Peering Connections: {e}")

        # Route Tables
        print("Fetching Route Tables...")
        try:
            rts_response = self.ec2_client.describe_route_tables(Filters=[{'Name': 'vpc-id', 'Values': [vpc_id]}])
            for rt in rts_response['RouteTables']:
                rt_id = rt['RouteTableId']
                rt_name = self._get_tag_value(rt.get('Tags'), 'Name', rt_id)
                rt_title = f"<b>Route Table:</b> {rt_name}<br><b>ID:</b> {rt_id}"
                self._add_node(rt_id, rt_name, 'Route Table', color='#34495e', shape='text', title=rt_title)
                self._add_edge(vpc_id, rt_id, label='has', color='#555555')

                for association in rt.get('Associations', []):
                    if 'SubnetId' in association and association['SubnetId']:
                        subnet_id = association['SubnetId']
                        self._add_edge(rt_id, subnet_id, label='associates with', color='#555555')
                    elif association.get('Main'):
                        # Main route table associated with the VPC implicitly
                        self._add_edge(rt_id, vpc_id, label='main for', color='#555555', arrows='to;from')

                for route in rt.get('Routes', []):
                    destination_cidr = route.get('DestinationCidrBlock', route.get('DestinationPrefixListId', ''))
                    target = 'local' # Default for local routes
                    if 'GatewayId' in route and route['GatewayId']:
                        target = route['GatewayId']
                    elif 'NatGatewayId' in route and route['NatGatewayId']:
                        target = route['NatGatewayId']
                    elif 'VpcPeeringConnectionId' in route and route['VpcPeeringConnectionId']:
                        target = route['VpcPeeringConnectionId']
                    elif 'InstanceId' in route and route['InstanceId']:
                        target = route['InstanceId'] # Could be a transit gateway or other instance

                    if target != 'local' and self.graph.has_node(target):
                        route_label = f"Route: {destination_cidr}"
                        self._add_edge(rt_id, target, label=route_label, color='#e74c3c', arrows='to')
        except Exception as e:
            print(f"Error fetching Route Tables: {e}")

        # Security Groups (simplified - only showing association with VPC)
        print("Fetching Security Groups...")
        try:
            sgs_response = self.ec2_client.describe_security_groups(Filters=[{'Name': 'vpc-id', 'Values': [vpc_id]}])
            for sg in sgs_response['SecurityGroups']:
                sg_id = sg['GroupId']
                sg_name = self._get_tag_value(sg.get('Tags'), 'Name', sg_id)
                sg_title = f"<b>Security Group:</b> {sg_name}<br><b>ID:</b> {sg_id}"
                self._add_node(sg_id, sg_name, 'Security Group', color='#f39c12', shape='ellipse', title=sg_title)
                self._add_edge(vpc_id, sg_id, label='has', color='#555555')
        except Exception as e:
            print(f"Error fetching Security Groups: {e}")

    def save_visualization(self, filename="vpc_architecture.html"):
        """
        Saves the generated interactive network visualization to an HTML file.

        Args:
            filename (str): The name of the HTML file to save the visualization.
        """
        try:
            self.net.save_graph(filename)
            print(f"Interactive VPC visualization saved to {filename}")
        except Exception as e:
            print(f"Error saving visualization to {filename}: {e}")

def main():
    """
    Main function to parse arguments and run the VPC Visualizer.
    """
    parser = argparse.ArgumentParser(
        description="Generate an interactive visual map of AWS VPC architecture."
    )
    parser.add_argument(
        '--vpc-id', 
        required=True, 
        help='The ID of the VPC to visualize (e.g., vpc-0abcdef1234567890)'
    )
    parser.add_argument(
        '--region', 
        help='The AWS region (e.g., us-east-1). Defaults to environment/config.'
    )
    parser.add_argument(
        '--profile', 
        help='The AWS credentials profile to use. Defaults to default profile.'
    )
    parser.add_argument(
        '--output', 
        default='vpc_architecture.html', 
        help='Output filename for the HTML visualization. Defaults to vpc_architecture.html.'
    )

    args = parser.parse_args()

    visualizer = VPCVisualizer(region_name=args.region, profile_name=args.profile)
    visualizer.visualize_vpc(args.vpc_id)
    visualizer.save_visualization(args.output)

if __name__ == "__main__":
    main()

