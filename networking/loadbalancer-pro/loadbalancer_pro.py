import argparse
import boto3
from botocore.exceptions import ClientError
import json
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

def get_boto3_client(service_name, region_name):
    """
    Initializes and returns a boto3 client for the specified service and region.

    Args:
        service_name (str): The name of the AWS service (e.g., 'elbv2', 'iam').
        region_name (str): The AWS region to connect to.

    Returns:
        boto3.client: A boto3 client object.

    Raises:
        ClientError: If there is an issue initializing the client.
    """
    try:
        return boto3.client(service_name, region_name=region_name)
    except ClientError as e:
        logger.error(f"Error initializing boto3 client for {service_name} in {region_name}: {e}")
        raise

def handle_aws_error(e, action="operation"):
    """
    Handles AWS ClientError exceptions and logs a user-friendly message.

    Args:
        e (ClientError): The AWS ClientError exception.
        action (str): A description of the action being performed when the error occurred.
    """
    error_code = e.response.get("Error", {}).get("Code")
    error_message = e.response.get("Error", {}).get("Message")
    logger.error(f"AWS Error during {action}: {error_code} - {error_message}")

class ALBManager:
    """
    Manages AWS Application Load Balancers (ALBs) and their listeners.
    """
    def __init__(self, region_name):
        self.elbv2_client = get_boto3_client('elbv2', region_name)

    def create_alb(self, name, subnets, security_groups, scheme='internet-facing', ip_address_type='ipv4'):
        """
        Creates a new Application Load Balancer.

        Args:
            name (str): The name of the ALB.
            subnets (list): A list of subnet IDs for the ALB.
            security_groups (list): A list of security group IDs for the ALB.
            scheme (str): The load balancer's scheme (e.g., 'internet-facing', 'internal').
            ip_address_type (str): The IP address type (e.g., 'ipv4', 'dualstack').

        Returns:
            dict: Information about the created ALB.
        """
        try:
            response = self.elbv2_client.create_load_balancer(
                Name=name,
                Subnets=subnets,
                SecurityGroups=security_groups,
                Scheme=scheme,
                IpAddressType=ip_address_type,
                Type='application'
            )
            alb = response['LoadBalancers'][0]
            logger.info(f"Successfully created ALB '{alb['LoadBalancerName']}' with ARN: {alb['LoadBalancerArn']}")
            return alb
        except ClientError as e:
            handle_aws_error(e, f"creating ALB '{name}'")
            return None

    def update_alb(self, alb_arn, name=None, security_groups=None, subnets=None):
        """
        Updates an existing Application Load Balancer. Note: Renaming ALB is not directly supported via update.
        Subnets and Security Groups can be modified.

        Args:
            alb_arn (str): The ARN of the ALB to update.
            name (str, optional): New name for the ALB (not directly supported by API for update).
            security_groups (list, optional): New list of security group IDs.
            subnets (list, optional): New list of subnet IDs.

        Returns:
            dict: Information about the updated ALB, or None if update fails.
        """
        try:
            if subnets:
                self.elbv2_client.set_subnets(LoadBalancerArn=alb_arn, Subnets=subnets)
                logger.info(f"Updated subnets for ALB {alb_arn}")
            if security_groups:
                self.elbv2_client.set_security_groups(LoadBalancerArn=alb_arn, SecurityGroups=security_groups)
                logger.info(f"Updated security groups for ALB {alb_arn}")
            logger.info(f"Successfully updated ALB {alb_arn}")
            return self.describe_albs(alb_arns=[alb_arn])
        except ClientError as e:
            handle_aws_error(e, f"updating ALB {alb_arn}")
            return None

    def delete_alb(self, alb_arn):
        """
        Deletes an Application Load Balancer.

        Args:
            alb_arn (str): The ARN of the ALB to delete.

        Returns:
            bool: True if deletion was successful, False otherwise.
        """
        try:
            self.elbv2_client.delete_load_balancer(LoadBalancerArn=alb_arn)
            logger.info(f"Successfully deleted ALB {alb_arn}")
            return True
        except ClientError as e:
            handle_aws_error(e, f"deleting ALB {alb_arn}")
            return False

    def describe_albs(self, names=None, alb_arns=None):
        """
        Describes Application Load Balancers.

        Args:
            names (list, optional): A list of ALB names to describe.
            alb_arns (list, optional): A list of ALB ARNs to describe.

        Returns:
            list: A list of dictionaries, each containing information about an ALB.
        """
        try:
            response = self.elbv2_client.describe_load_balancers(Names=names, LoadBalancerArns=alb_arns)
            return response['LoadBalancers']
        except ClientError as e:
            handle_aws_error(e, "describing ALBs")
            return []

    def create_listener(self, alb_arn, port, protocol, default_actions, ssl_policy=None, certificates=None):
        """
        Creates a listener for an Application Load Balancer.

        Args:
            alb_arn (str): The ARN of the ALB.
            port (int): The port on which the listener listens.
            protocol (str): The protocol for the listener (e.g., 'HTTP', 'HTTPS').
            default_actions (list): A list of default actions for the listener.
            ssl_policy (str, optional): The security policy that is associated with the listener.
            certificates (list, optional): A list of certificates for an HTTPS listener.

        Returns:
            dict: Information about the created listener.
        """
        try:
            params = {
                'LoadBalancerArn': alb_arn,
                'Port': port,
                'Protocol': protocol,
                'DefaultActions': default_actions
            }
            if ssl_policy and protocol == 'HTTPS':
                params['SslPolicy'] = ssl_policy
            if certificates and protocol == 'HTTPS':
                params['Certificates'] = certificates

            response = self.elbv2_client.create_listener(**params)
            listener = response['Listeners'][0]
            logger.info(f"Successfully created listener on port {port} for ALB {alb_arn}")
            return listener
        except ClientError as e:
            handle_aws_error(e, f"creating listener on port {port} for ALB {alb_arn}")
            return None

    def update_listener(self, listener_arn, port=None, protocol=None, default_actions=None, ssl_policy=None, certificates=None):
        """
        Updates a listener for an Application Load Balancer.

        Args:
            listener_arn (str): The ARN of the listener to update.
            port (int, optional): The new port.
            protocol (str, optional): The new protocol.
            default_actions (list, optional): The new default actions.
            ssl_policy (str, optional): The new security policy.
            certificates (list, optional): The new list of certificates.

        Returns:
            dict: Information about the updated listener.
        """
        try:
            params = {'ListenerArn': listener_arn}
            if port: params['Port'] = port
            if protocol: params['Protocol'] = protocol
            if default_actions: params['DefaultActions'] = default_actions
            if ssl_policy and protocol == 'HTTPS': params['SslPolicy'] = ssl_policy
            if certificates and protocol == 'HTTPS': params['Certificates'] = certificates

            response = self.elbv2_client.modify_listener(**params)
            listener = response['Listeners'][0]
            logger.info(f"Successfully updated listener {listener_arn}")
            return listener
        except ClientError as e:
            handle_aws_error(e, f"updating listener {listener_arn}")
            return None

    def delete_listener(self, listener_arn):
        """
        Deletes a listener.

        Args:
            listener_arn (str): The ARN of the listener to delete.

        Returns:
            bool: True if deletion was successful, False otherwise.
        """
        try:
            self.elbv2_client.delete_listener(ListenerArn=listener_arn)
            logger.info(f"Successfully deleted listener {listener_arn}")
            return True
        except ClientError as e:
            handle_aws_error(e, f"deleting listener {listener_arn}")
            return False

    def describe_listeners(self, alb_arn=None, listener_arns=None):
        """
        Describes listeners.

        Args:
            alb_arn (str, optional): The ARN of the ALB to describe listeners for.
            listener_arns (list, optional): A list of listener ARNs to describe.

        Returns:
            list: A list of dictionaries, each containing information about a listener.
        """
        try:
            if alb_arn:
                response = self.elbv2_client.describe_listeners(LoadBalancerArn=alb_arn)
            elif listener_arns:
                response = self.elbv2_client.describe_listeners(ListenerArns=listener_arns)
            else:
                logger.warning("Either alb_arn or listener_arns must be provided to describe listeners.")
                return []
            return response['Listeners']
        except ClientError as e:
            handle_aws_error(e, "describing listeners")
            return []

class TargetGroupManager:
    """
    Manages AWS Target Groups and their registered targets.
    """
    def __init__(self, region_name):
        self.elbv2_client = get_boto3_client('elbv2', region_name)

    def create_target_group(self, name, protocol, port, vpc_id, health_check_protocol='HTTP', health_check_port='traffic-port', health_check_path='/', health_check_interval_seconds=30, health_check_timeout_seconds=5, healthy_threshold_count=5, unhealthy_threshold_count=2, matcher_http_code='200'):
        """
        Creates a new Target Group.

        Args:
            name (str): The name of the target group.
            protocol (str): The protocol to use for routing traffic to the targets.
            port (int): The port on which the targets receive traffic.
            vpc_id (str): The ID of the VPC.
            health_check_protocol (str, optional): The protocol the load balancer uses when performing health checks.
            health_check_port (str, optional): The port the load balancer uses when performing health checks.
            health_check_path (str, optional): The ping path that is used when performing health checks.
            health_check_interval_seconds (int, optional): The approximate amount of time, in seconds, between health checks.
            health_check_timeout_seconds (int, optional): The amount of time, in seconds, during which no response means a failed health check.
            healthy_threshold_count (int, optional): The number of consecutive health checks successes required before considering an unhealthy target healthy.
            unhealthy_threshold_count (int, optional): The number of consecutive health check failures required before considering a target unhealthy.
            matcher_http_code (str, optional): The HTTP codes to use when checking for a successful response from a target.

        Returns:
            dict: Information about the created Target Group.
        """
        try:
            response = self.elbv2_client.create_target_group(
                Name=name,
                Protocol=protocol,
                Port=port,
                VpcId=vpc_id,
                HealthCheckProtocol=health_check_protocol,
                HealthCheckPort=health_check_port,
                HealthCheckPath=health_check_path,
                HealthCheckIntervalSeconds=health_check_interval_seconds,
                HealthCheckTimeoutSeconds=health_check_timeout_seconds,
                HealthyThresholdCount=healthy_threshold_count,
                UnhealthyThresholdCount=unhealthy_threshold_count,
                Matcher={'HttpCode': matcher_http_code}
            )
            tg = response['TargetGroups'][0]
            logger.info(f"Successfully created Target Group '{tg['TargetGroupName']}' with ARN: {tg['TargetGroupArn']}")
            return tg
        except ClientError as e:
            handle_aws_error(e, f"creating Target Group '{name}'")
            return None

    def update_target_group(self, target_group_arn, health_check_protocol=None, health_check_port=None, health_check_path=None, health_check_interval_seconds=None, health_check_timeout_seconds=None, healthy_threshold_count=None, unhealthy_threshold_count=None, matcher_http_code=None):
        """
        Updates an existing Target Group's health check settings.

        Args:
            target_group_arn (str): The ARN of the target group to update.
            health_check_protocol (str, optional): The new health check protocol.
            health_check_port (str, optional): The new health check port.
            health_check_path (str, optional): The new health check path.
            health_check_interval_seconds (int, optional): The new health check interval.
            health_check_timeout_seconds (int, optional): The new health check timeout.
            healthy_threshold_count (int, optional): The new healthy threshold count.
            unhealthy_threshold_count (int, optional): The new unhealthy threshold count.
            matcher_http_code (str, optional): The new HTTP codes for successful responses.

        Returns:
            dict: Information about the updated Target Group.
        """
        try:
            params = {'TargetGroupArn': target_group_arn}
            if health_check_protocol: params['HealthCheckProtocol'] = health_check_protocol
            if health_check_port: params['HealthCheckPort'] = health_check_port
            if health_check_path: params['HealthCheckPath'] = health_check_path
            if health_check_interval_seconds: params['HealthCheckIntervalSeconds'] = health_check_interval_seconds
            if health_check_timeout_seconds: params['HealthCheckTimeoutSeconds'] = health_check_timeout_seconds
            if healthy_threshold_count: params['HealthyThresholdCount'] = healthy_threshold_count
            if unhealthy_threshold_count: params['UnhealthyThresholdCount'] = unhealthy_threshold_count
            if matcher_http_code: params['Matcher'] = {'HttpCode': matcher_http_code}

            response = self.elbv2_client.modify_target_group(**params)
            tg = response['TargetGroups'][0]
            logger.info(f"Successfully updated Target Group {target_group_arn}")
            return tg
        except ClientError as e:
            handle_aws_error(e, f"updating Target Group {target_group_arn}")
            return None

    def delete_target_group(self, target_group_arn):
        """
        Deletes a Target Group.

        Args:
            target_group_arn (str): The ARN of the target group to delete.

        Returns:
            bool: True if deletion was successful, False otherwise.
        """
        try:
            self.elbv2_client.delete_target_group(TargetGroupArn=target_group_arn)
            logger.info(f"Successfully deleted Target Group {target_group_arn}")
            return True
        except ClientError as e:
            handle_aws_error(e, f"deleting Target Group {target_group_arn}")
            return False

    def describe_target_groups(self, names=None, target_group_arns=None, alb_arn=None):
        """
        Describes Target Groups.

        Args:
            names (list, optional): A list of Target Group names to describe.
            target_group_arns (list, optional): A list of Target Group ARNs to describe.
            alb_arn (str, optional): The ARN of the ALB to describe target groups for.

        Returns:
            list: A list of dictionaries, each containing information about a Target Group.
        """
        try:
            if alb_arn:
                response = self.elbv2_client.describe_target_groups(LoadBalancerArn=alb_arn)
            elif names or target_group_arns:
                response = self.elbv2_client.describe_target_groups(Names=names, TargetGroupArns=target_group_arns)
            else:
                response = self.elbv2_client.describe_target_groups()
            return response['TargetGroups']
        except ClientError as e:
            handle_aws_error(e, "describing Target Groups")
            return []

    def register_targets(self, target_group_arn, targets):
        """
        Registers targets with a Target Group.

        Args:
            target_group_arn (str): The ARN of the target group.
            targets (list): A list of dictionaries, each with 'Id' (instance ID or IP address) and optionally 'Port'.
                            Example: [{'Id': 'i-1234567890abcdef0', 'Port': 80}]

        Returns:
            bool: True if registration was successful, False otherwise.
        """
        try:
            self.elbv2_client.register_targets(TargetGroupArn=target_group_arn, Targets=targets)
            logger.info(f"Successfully registered targets for Target Group {target_group_arn}")
            return True
        except ClientError as e:
            handle_aws_error(e, f"registering targets for Target Group {target_group_arn}")
            return False

    def deregister_targets(self, target_group_arn, targets):
        """
        Deregisters targets from a Target Group.

        Args:
            target_group_arn (str): The ARN of the target group.
            targets (list): A list of dictionaries, each with 'Id' (instance ID or IP address) and optionally 'Port'.
                            Example: [{'Id': 'i-1234567890abcdef0', 'Port': 80}]

        Returns:
            bool: True if deregistration was successful, False otherwise.
        """
        try:
            self.elbv2_client.deregister_targets(TargetGroupArn=target_group_arn, Targets=targets)
            logger.info(f"Successfully deregistered targets from Target Group {target_group_arn}")
            return True
        except ClientError as e:
            handle_aws_error(e, f"deregistering targets from Target Group {target_group_arn}")
            return False

class SSLManager:
    """
    Manages SSL/TLS certificates in AWS IAM (for ALBs).
    Note: For ACM certificates, use ACM API directly. This class focuses on IAM uploaded certs.
    """
    def __init__(self, region_name):
        self.iam_client = get_boto3_client('iam', region_name)

    def upload_server_certificate(self, certificate_body, private_key, certificate_chain=None, name=None):
        """
        Uploads a server certificate to IAM.

        Args:
            certificate_body (str): The contents of the public key certificate.
            private_key (str): The contents of the private key.
            certificate_chain (str, optional): The contents of the certificate chain.
            name (str, optional): The friendly name that you assign to the server certificate.

        Returns:
            dict: Information about the uploaded certificate.
        """
        try:
            params = {
                'CertificateBody': certificate_body,
                'PrivateKey': private_key
            }
            if certificate_chain: params['CertificateChain'] = certificate_chain
            if name: params['ServerCertificateName'] = name

            response = self.iam_client.upload_server_certificate(**params)
            cert_info = response['ServerCertificateMetadata']
            logger.info(f"Successfully uploaded server certificate '{cert_info['ServerCertificateName']}' with ARN: {cert_info['Arn']}")
            return cert_info
        except ClientError as e:
            handle_aws_error(e, f"uploading server certificate '{name}'")
            return None

    def list_server_certificates(self, path_prefix='/'):
        """
        Lists the server certificates that have been uploaded to IAM.

        Args:
            path_prefix (str, optional): The path prefix for filtering the results.

        Returns:
            list: A list of dictionaries, each containing metadata about a server certificate.
        """
        try:
            response = self.iam_client.list_server_certificates(PathPrefix=path_prefix)
            return response['ServerCertificateMetadataList']
        except ClientError as e:
            handle_aws_error(e, "listing server certificates")
            return []

    def delete_server_certificate(self, certificate_name):
        """
        Deletes the specified server certificate.

        Args:
            certificate_name (str): The name of the server certificate to delete.

        Returns:
            bool: True if deletion was successful, False otherwise.
        """
        try:
            self.iam_client.delete_server_certificate(ServerCertificateName=certificate_name)
            logger.info(f"Successfully deleted server certificate '{certificate_name}'")
            return True
        except ClientError as e:
            handle_aws_error(e, f"deleting server certificate '{certificate_name}'")
            return False

def main():
    """
    Main function to parse arguments and execute ALB, Target Group, and SSL management commands.
    """
    parser = argparse.ArgumentParser(description='LoadBalancer Pro - Dynamic Application Load Balancer configuration manager.')
    parser.add_argument('--region', default='us-east-1', help='AWS region (default: us-east-1)')

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # ALB Subparser
    alb_parser = subparsers.add_parser('alb', help='Manage Application Load Balancers')
    alb_subparsers = alb_parser.add_subparsers(dest='alb_action', help='ALB actions')

    # ALB Create
    alb_create_parser = alb_subparsers.add_parser('create', help='Create an ALB')
    alb_create_parser.add_argument('--name', required=True, help='Name of the ALB')
    alb_create_parser.add_argument('--subnets', required=True, nargs='+', help='List of subnet IDs')
    alb_create_parser.add_argument('--security-groups', required=True, nargs='+', help='List of security group IDs')
    alb_create_parser.add_argument('--scheme', default='internet-facing', choices=['internet-facing', 'internal'], help='Scheme of the ALB')
    alb_create_parser.add_argument('--ip-address-type', default='ipv4', choices=['ipv4', 'dualstack'], help='IP address type')

    # ALB Update
    alb_update_parser = alb_subparsers.add_parser('update', help='Update an ALB')
    alb_update_parser.add_argument('--alb-arn', required=True, help='ARN of the ALB to update')
    alb_update_parser.add_argument('--subnets', nargs='+', help='New list of subnet IDs')
    alb_update_parser.add_argument('--security-groups', nargs='+', help='New list of security group IDs')

    # ALB Delete
    alb_delete_parser = alb_subparsers.add_parser('delete', help='Delete an ALB')
    alb_delete_parser.add_argument('--alb-arn', required=True, help='ARN of the ALB to delete')

    # ALB Describe
    alb_describe_parser = alb_subparsers.add_parser('describe', help='Describe ALBs')
    alb_describe_parser.add_argument('--names', nargs='+', help='List of ALB names')
    alb_describe_parser.add_argument('--alb-arns', nargs='+', help='List of ALB ARNs')

    # Listener Subparser
    listener_parser = subparsers.add_parser('listener', help='Manage ALB Listeners')
    listener_subparsers = listener_parser.add_subparsers(dest='listener_action', help='Listener actions')

    # Listener Create
    listener_create_parser = listener_subparsers.add_parser('create', help='Create a listener')
    listener_create_parser.add_argument('--alb-arn', required=True, help='ARN of the ALB')
    listener_create_parser.add_argument('--port', type=int, required=True, help='Port for the listener')
    listener_create_parser.add_argument('--protocol', required=True, choices=['HTTP', 'HTTPS', 'TCP', 'TLS', 'UDP', 'TCP_UDP', 'GENEVE'], help='Protocol for the listener')
    listener_create_parser.add_argument('--default-actions', required=True, type=json.loads, help='JSON string of default actions. E.g., "[{\"Type\": \"forward\", \"TargetGroupArn\": \"arn:aws:elasticloadbalancing:...'\}]"')
    listener_create_parser.add_argument('--ssl-policy', help='SSL policy for HTTPS listeners')
    listener_create_parser.add_argument('--certificates', type=json.loads, help='JSON string of certificates for HTTPS listeners. E.g., "[{\"CertificateArn\": \"arn:aws:iam::...\", \"IsDefault\": true}]"')

    # Listener Update
    listener_update_parser = listener_subparsers.add_parser('update', help='Update a listener')
    listener_update_parser.add_argument('--listener-arn', required=True, help='ARN of the listener to update')
    listener_update_parser.add_argument('--port', type=int, help='New port for the listener')
    listener_update_parser.add_argument('--protocol', choices=['HTTP', 'HTTPS', 'TCP', 'TLS', 'UDP', 'TCP_UDP', 'GENEVE'], help='New protocol for the listener')
    listener_update_parser.add_argument('--default-actions', type=json.loads, help='JSON string of new default actions')
    listener_update_parser.add_argument('--ssl-policy', help='New SSL policy for HTTPS listeners')
    listener_update_parser.add_argument('--certificates', type=json.loads, help='JSON string of new certificates for HTTPS listeners')

    # Listener Delete
    listener_delete_parser = listener_subparsers.add_parser('delete', help='Delete a listener')
    listener_delete_parser.add_argument('--listener-arn', required=True, help='ARN of the listener to delete')

    # Listener Describe
    listener_describe_parser = listener_subparsers.add_parser('describe', help='Describe listeners')
    listener_describe_parser.add_argument('--alb-arn', help='ARN of the ALB to describe listeners for')
    listener_describe_parser.add_argument('--listener-arns', nargs='+', help='List of listener ARNs')

    # Target Group Subparser
    tg_parser = subparsers.add_parser('target-group', help='Manage Target Groups')
    tg_subparsers = tg_parser.add_subparsers(dest='tg_action', help='Target Group actions')

    # TG Create
    tg_create_parser = tg_subparsers.add_parser('create', help='Create a Target Group')
    tg_create_parser.add_argument('--name', required=True, help='Name of the Target Group')
    tg_create_parser.add_argument('--protocol', required=True, choices=['HTTP', 'HTTPS', 'TCP', 'TLS', 'UDP', 'TCP_UDP', 'GENEVE'], help='Protocol for the Target Group')
    tg_create_parser.add_argument('--port', type=int, required=True, help='Port for the Target Group')
    tg_create_parser.add_argument('--vpc-id', required=True, help='VPC ID for the Target Group')
    tg_create_parser.add_argument('--health-check-protocol', default='HTTP', choices=['HTTP', 'HTTPS', 'TCP', 'TLS', 'UDP', 'TCP_UDP', 'GENEVE'], help='Health check protocol')
    tg_create_parser.add_argument('--health-check-port', default='traffic-port', help='Health check port')
    tg_create_parser.add_argument('--health-check-path', default='/', help='Health check path')
    tg_create_parser.add_argument('--health-check-interval', type=int, default=30, help='Health check interval in seconds')
    tg_create_parser.add_argument('--health-check-timeout', type=int, default=5, help='Health check timeout in seconds')
    tg_create_parser.add_argument('--healthy-threshold', type=int, default=5, help='Healthy threshold count')
    tg_create_parser.add_argument('--unhealthy-threshold', type=int, default=2, help='Unhealthy threshold count')
    tg_create_parser.add_argument('--matcher-http-code', default='200', help='HTTP codes for successful responses')

    # TG Update
    tg_update_parser = tg_subparsers.add_parser('update', help='Update a Target Group')
    tg_update_parser.add_argument('--target-group-arn', required=True, help='ARN of the Target Group to update')
    tg_update_parser.add_argument('--health-check-protocol', choices=['HTTP', 'HTTPS', 'TCP', 'TLS', 'UDP', 'TCP_UDP', 'GENEVE'], help='New health check protocol')
    tg_update_parser.add_argument('--health-check-port', help='New health check port')
    tg_update_parser.add_argument('--health-check-path', help='New health check path')
    tg_update_parser.add_argument('--health-check-interval', type=int, help='New health check interval in seconds')
    tg_update_parser.add_argument('--health-check-timeout', type=int, help='New health check timeout in seconds')
    tg_update_parser.add_argument('--healthy-threshold', type=int, help='New healthy threshold count')
    tg_update_parser.add_argument('--unhealthy-threshold', type=int, help='New unhealthy threshold count')
    tg_update_parser.add_argument('--matcher-http-code', help='New HTTP codes for successful responses')

    # TG Delete
    tg_delete_parser = tg_subparsers.add_parser('delete', help='Delete a Target Group')
    tg_delete_parser.add_argument('--target-group-arn', required=True, help='ARN of the Target Group to delete')

    # TG Describe
    tg_describe_parser = tg_subparsers.add_parser('describe', help='Describe Target Groups')
    tg_describe_parser.add_argument('--names', nargs='+', help='List of Target Group names')
    tg_describe_parser.add_argument('--target-group-arns', nargs='+', help='List of Target Group ARNs')
    tg_describe_parser.add_argument('--alb-arn', help='ARN of the ALB to describe target groups for')

    # TG Register Targets
    tg_register_parser = tg_subparsers.add_parser('register-targets', help='Register targets to a Target Group')
    tg_register_parser.add_argument('--target-group-arn', required=True, help='ARN of the Target Group')
    tg_register_parser.add_argument('--targets', required=True, type=json.loads, help='JSON string of targets. E.g., "[{\"Id\": \"i-123\", \"Port\": 80}]"')

    # TG Deregister Targets
    tg_deregister_parser = tg_subparsers.add_parser('deregister-targets', help='Deregister targets from a Target Group')
    tg_deregister_parser.add_argument('--target-group-arn', required=True, help='ARN of the Target Group')
    tg_deregister_parser.add_argument('--targets', required=True, type=json.loads, help='JSON string of targets. E.g., "[{\"Id\": \"i-123\", \"Port\": 80}]"')

    # SSL Subparser
    ssl_parser = subparsers.add_parser('ssl', help='Manage SSL/TLS Certificates (IAM)')
    ssl_subparsers = ssl_parser.add_subparsers(dest='ssl_action', help='SSL actions')

    # SSL Upload
    ssl_upload_parser = ssl_subparsers.add_parser('upload', help='Upload a server certificate to IAM')
    ssl_upload_parser.add_argument('--certificate-body', required=True, help='Path to the public key certificate file')
    ssl_upload_parser.add_argument('--private-key', required=True, help='Path to the private key file')
    ssl_upload_parser.add_argument('--certificate-chain', help='Path to the certificate chain file')
    ssl_upload_parser.add_argument('--name', help='Friendly name for the certificate')

    # SSL List
    ssl_list_parser = ssl_subparsers.add_parser('list', help='List server certificates in IAM')
    ssl_list_parser.add_argument('--path-prefix', default='/', help='Path prefix for filtering results')

    # SSL Delete
    ssl_delete_parser = ssl_subparsers.add_parser('delete', help='Delete a server certificate from IAM')
    ssl_delete_parser.add_argument('--name', required=True, help='Name of the certificate to delete')

    args = parser.parse_args()

    if not hasattr(args, 'command') or args.command is None:
        parser.print_help()
        return

    region = args.region

    if args.command == 'alb':
        alb_manager = ALBManager(region)
        if args.alb_action == 'create':
            alb = alb_manager.create_alb(args.name, args.subnets, args.security_groups, args.scheme, args.ip_address_type)
            if alb: print(json.dumps(alb, indent=2))
        elif args.alb_action == 'update':
            alb = alb_manager.update_alb(args.alb_arn, subnets=args.subnets, security_groups=args.security_groups)
            if alb: print(json.dumps(alb, indent=2))
        elif args.alb_action == 'delete':
            alb_manager.delete_alb(args.alb_arn)
        elif args.alb_action == 'describe':
            albs = alb_manager.describe_albs(names=args.names, alb_arns=args.alb_arns)
            print(json.dumps(albs, indent=2))

    elif args.command == 'listener':
        alb_manager = ALBManager(region)
        if args.listener_action == 'create':
            listener = alb_manager.create_listener(args.alb_arn, args.port, args.protocol, args.default_actions, args.ssl_policy, args.certificates)
            if listener: print(json.dumps(listener, indent=2))
        elif args.listener_action == 'update':
            listener = alb_manager.update_listener(args.listener_arn, port=args.port, protocol=args.protocol, default_actions=args.default_actions, ssl_policy=args.ssl_policy, certificates=args.certificates)
            if listener: print(json.dumps(listener, indent=2))
        elif args.listener_action == 'delete':
            alb_manager.delete_listener(args.listener_arn)
        elif args.listener_action == 'describe':
            listeners = alb_manager.describe_listeners(alb_arn=args.alb_arn, listener_arns=args.listener_arns)
            print(json.dumps(listeners, indent=2))

    elif args.command == 'target-group':
        tg_manager = TargetGroupManager(region)
        if args.tg_action == 'create':
            tg = tg_manager.create_target_group(args.name, args.protocol, args.port, args.vpc_id, args.health_check_protocol, args.health_check_port, args.health_check_path, args.health_check_interval, args.health_check_timeout, args.healthy_threshold, args.unhealthy_threshold, args.matcher_http_code)
            if tg: print(json.dumps(tg, indent=2))
        elif args.tg_action == 'update':
            tg = tg_manager.update_target_group(args.target_group_arn, health_check_protocol=args.health_check_protocol, health_check_port=args.health_check_port, health_check_path=args.health_check_path, health_check_interval_seconds=args.health_check_interval, health_check_timeout_seconds=args.health_check_timeout, healthy_threshold_count=args.healthy_threshold, unhealthy_threshold_count=args.unhealthy_threshold, matcher_http_code=args.matcher_http_code)
            if tg: print(json.dumps(tg, indent=2))
        elif args.tg_action == 'delete':
            tg_manager.delete_target_group(args.target_group_arn)
        elif args.tg_action == 'describe':
            tgs = tg_manager.describe_target_groups(names=args.names, target_group_arns=args.target_group_arns, alb_arn=args.alb_arn)
            print(json.dumps(tgs, indent=2))
        elif args.tg_action == 'register-targets':
            tg_manager.register_targets(args.target_group_arn, args.targets)
        elif args.tg_action == 'deregister-targets':
            tg_manager.deregister_targets(args.target_group_arn, args.targets)

    elif args.command == 'ssl':
        ssl_manager = SSLManager(region)
        if args.ssl_action == 'upload':
            try:
                with open(args.certificate_body, 'r') as f: cert_body = f.read()
                with open(args.private_key, 'r') as f: priv_key = f.read()
                cert_chain = None
                if args.certificate_chain:
                    with open(args.certificate_chain, 'r') as f: cert_chain = f.read()
                cert = ssl_manager.upload_server_certificate(cert_body, priv_key, cert_chain, args.name)
                if cert: print(json.dumps(cert, indent=2))
            except FileNotFoundError as e:
                logger.error(f"File not found: {e}")
            except Exception as e:
                logger.error(f"Error reading certificate files: {e}")
        elif args.ssl_action == 'list':
            certs = ssl_manager.list_server_certificates(args.path_prefix)
            print(json.dumps(certs, indent=2))
        elif args.ssl_action == 'delete':
            ssl_manager.delete_server_certificate(args.name)

if __name__ == '__main__':
    main()
