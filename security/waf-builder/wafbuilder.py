
import argparse
import json
import sys
import logging

import boto3
from botocore.exceptions import ClientError

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')
logger = logging.getLogger(__name__)

class WAFBuilderError(Exception):
    """Custom exception for WAFBuilder errors."""
    pass

class WAFManager:
    """Manages AWS WAF Web ACLs, Rule Groups, and IP Sets."""

    def __init__(self, region, profile=None, scope='REGIONAL'):
        """
        Initializes the WAFManager with AWS region, profile, and scope.

        Args:
            region (str): The AWS region to operate in (e.g., 'us-east-1').
            profile (str, optional): The AWS CLI profile to use. Defaults to None.
            scope (str, optional): The scope of the Web ACL. Must be 'CLOUDFRONT' or 'REGIONAL'.
                                   Defaults to 'REGIONAL'.

        Raises:
            WAFBuilderError: If an invalid scope is provided.
        """
        if scope not in ['CLOUDFRONT', 'REGIONAL']:
            raise WAFBuilderError("Invalid scope. Must be 'CLOUDFRONT' or 'REGIONAL'.")

        self.scope = scope
        self.session = boto3.Session(profile_name=profile, region_name=region)
        self.wafv2_client = self.session.client('wafv2')
        logger.info(f"WAFManager initialized for region '{region}' with scope '{scope}'.")

    def _get_web_acl_arn(self, name):
        """
        Retrieves the ARN of a Web ACL by its name and scope.

        Args:
            name (str): The name of the Web ACL.

        Returns:
            str: The ARN of the Web ACL if found, otherwise None.
        """
        try:
            response = self.wafv2_client.list_web_acls(Scope=self.scope, Limit=100)
            for web_acl in response.get('WebACLs', []):
                if web_acl['Name'] == name:
                    return web_acl['ARN']
            return None
        except ClientError as e:
            logger.error(f"Error listing Web ACLs: {e}")
            raise WAFBuilderError(f"Could not retrieve ARN for Web ACL '{name}'.") from e

    def _get_web_acl_id_and_lock_token(self, name):
        """
        Retrieves the ID and LockToken of a Web ACL by its name and scope.

        Args:
            name (str): The name of the Web ACL.

        Returns:
            tuple: A tuple containing (WebACLId, LockToken) if found, otherwise (None, None).
        """
        arn = self._get_web_acl_arn(name)
        if not arn:
            return None, None
        try:
            response = self.wafv2_client.get_web_acl(Name=name, Scope=self.scope, Id=arn.split('/')[-1])
            web_acl = response.get('WebACL')
            lock_token = response.get('LockToken')
            return web_acl['Id'], lock_token
        except ClientError as e:
            logger.error(f"Error getting Web ACL '{name}': {e}")
            raise WAFBuilderError(f"Could not retrieve ID and LockToken for Web ACL '{name}'.") from e

    def _build_rules(self, rules_config):
        """
        Parses rule definitions from a dictionary and constructs Boto3-compatible rule objects.

        Args:
            rules_config (list): A list of dictionaries, each defining a WAF rule.

        Returns:
            list: A list of Boto3-compatible WAF rule dictionaries.
        """
        rules = []
        for rule_def in rules_config:
            # Basic validation for required fields
            if not all(k in rule_def for k in ['Name', 'Priority', 'Action', 'Statement']):
                raise WAFBuilderError(f"Rule definition missing required fields: {rule_def}")

            action_type = rule_def['Action'].upper()
            if action_type not in ['ALLOW', 'BLOCK', 'COUNT']:
                raise WAFBuilderError(f"Invalid action type '{action_type}' for rule '{rule_def['Name']}'.")

            rule = {
                'Name': rule_def['Name'],
                'Priority': rule_def['Priority'],
                'Statement': rule_def['Statement'],
                'Action': {action_type: {}},
                'VisibilityConfig': {
                    'SampledRequestsEnabled': rule_def.get('SampledRequestsEnabled', True),
                    'CloudWatchMetricsEnabled': rule_def.get('CloudWatchMetricsEnabled', True),
                    'MetricName': rule_def.get('MetricName', rule_def['Name'].replace(' ', '_') + 'Metric')
                }
            }
            rules.append(rule)
        return rules

    def deploy_web_acl(self, name, description, default_action, rules_config, tags=None):
        """
        Deploys a new AWS WAF Web ACL.

        Args:
            name (str): The name of the Web ACL.
            description (str): A description for the Web ACL.
            default_action (str): The default action for the Web ACL ('ALLOW' or 'BLOCK').
            rules_config (list): A list of dictionaries defining the WAF rules.
            tags (list, optional): A list of dictionaries for resource tags. Defaults to None.

        Returns:
            dict: The response from the create_web_acl API call.

        Raises:
            WAFBuilderError: If the Web ACL already exists or deployment fails.
        """
        if self._get_web_acl_arn(name):
            raise WAFBuilderError(f"Web ACL '{name}' already exists. Use 'update' command instead.")

        logger.info(f"Deploying Web ACL '{name}'...")
        rules = self._build_rules(rules_config)
        default_action_dict = {default_action.upper(): {}}

        try:
            response = self.wafv2_client.create_web_acl(
                Name=name,
                Scope=self.scope,
                DefaultAction=default_action_dict,
                Description=description,
                Rules=rules,
                VisibilityConfig={
                    'SampledRequestsEnabled': True,
                    'CloudWatchMetricsEnabled': True,
                    'MetricName': name.replace(' ', '_') + 'Metric'
                },
                Tags=tags if tags else []
            )
            logger.info(f"Successfully deployed Web ACL '{name}'. ARN: {response['Summary']['ARN']}")
            return response
        except ClientError as e:
            logger.error(f"Error deploying Web ACL '{name}': {e}")
            raise WAFBuilderError(f"Failed to deploy Web ACL '{name}'.") from e

    def update_web_acl(self, name, description, default_action, rules_config, tags=None):
        """
        Updates an existing AWS WAF Web ACL.

        Args:
            name (str): The name of the Web ACL.
            description (str): A description for the Web ACL.
            default_action (str): The default action for the Web ACL ('ALLOW' or 'BLOCK').
            rules_config (list): A list of dictionaries defining the WAF rules.
            tags (list, optional): A list of dictionaries for resource tags. Defaults to None.

        Returns:
            dict: The response from the update_web_acl API call.

        Raises:
            WAFBuilderError: If the Web ACL does not exist or update fails.
        """
        web_acl_id, lock_token = self._get_web_acl_id_and_lock_token(name)
        if not web_acl_id or not lock_token:
            raise WAFBuilderError(f"Web ACL '{name}' not found. Use 'deploy' command instead.")

        logger.info(f"Updating Web ACL '{name}'...")
        rules = self._build_rules(rules_config)
        default_action_dict = {default_action.upper(): {}}

        try:
            response = self.wafv2_client.update_web_acl(
                Name=name,
                Scope=self.scope,
                Id=web_acl_id,
                LockToken=lock_token,
                DefaultAction=default_action_dict,
                Description=description,
                Rules=rules,
                VisibilityConfig={
                    'SampledRequestsEnabled': True,
                    'CloudWatchMetricsEnabled': True,
                    'MetricName': name.replace(' ', '_') + 'Metric'
                },
                Tags=tags if tags else []
            )
            logger.info(f"Successfully updated Web ACL '{name}'.")
            return response
        except ClientError as e:
            logger.error(f"Error updating Web ACL '{name}': {e}")
            raise WAFBuilderError(f"Failed to update Web ACL '{name}'.") from e

    def delete_web_acl(self, name):
        """
        Deletes an AWS WAF Web ACL.

        Args:
            name (str): The name of the Web ACL to delete.

        Returns:
            dict: The response from the delete_web_acl API call.

        Raises:
            WAFBuilderError: If the Web ACL does not exist or deletion fails.
        """
        web_acl_id, lock_token = self._get_web_acl_id_and_lock_token(name)
        if not web_acl_id or not lock_token:
            raise WAFBuilderError(f"Web ACL '{name}' not found.")

        logger.info(f"Deleting Web ACL '{name}'...")
        try:
            response = self.wafv2_client.delete_web_acl(
                Name=name,
                Scope=self.scope,
                Id=web_acl_id,
                LockToken=lock_token
            )
            logger.info(f"Successfully deleted Web ACL '{name}'.")
            return response
        except ClientError as e:
            logger.error(f"Error deleting Web ACL '{name}': {e}")
            raise WAFBuilderError(f"Failed to delete Web ACL '{name}'.") from e

    def list_web_acls(self, limit=100):
        """
        Lists existing AWS WAF Web ACLs.

        Args:
            limit (int, optional): The maximum number of Web ACLs to return. Defaults to 100.

        Returns:
            list: A list of dictionaries, each representing a Web ACL summary.

        Raises:
            WAFBuilderError: If listing Web ACLs fails.
        """
        logger.info(f"Listing Web ACLs with scope '{self.scope}'...")
        try:
            response = self.wafv2_client.list_web_acls(Scope=self.scope, Limit=limit)
            web_acls = response.get('WebACLs', [])
            for acl in web_acls:
                logger.info(f"  Name: {acl['Name']}, ARN: {acl['ARN']}")
            return web_acls
        except ClientError as e:
            logger.error(f"Error listing Web ACLs: {e}")
            raise WAFBuilderError("Failed to list Web ACLs.") from e

def load_config_file(file_path):
    """
    Loads configuration from a JSON file.

    Args:
        file_path (str): The path to the configuration file.

    Returns:
        dict or list: The loaded configuration.

    Raises:
        WAFBuilderError: If the file cannot be loaded or parsed.
    """
    try:
        with open(file_path, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        raise WAFBuilderError(f"Configuration file not found: {file_path}")
    except json.JSONDecodeError as e:
        raise WAFBuilderError(f"Error decoding JSON from {file_path}: {e}")
    except Exception as e:
        raise WAFBuilderError(f"An unexpected error occurred while loading {file_path}: {e}")

def parse_tags(tags_input):
    """
    Parses tags from a JSON string or a file path.

    Args:
        tags_input (str): A JSON string representing tags or a path to a JSON file.

    Returns:
        list: A list of dictionaries, each with 'Key' and 'Value' for tags.

    Raises:
        WAFBuilderError: If tags cannot be parsed.
    """
    if not tags_input:
        return []
    try:
        if tags_input.startswith('{') or tags_input.startswith('['):
            tags_data = json.loads(tags_input)
        else:
            tags_data = load_config_file(tags_input)

        if not isinstance(tags_data, list):
            raise WAFBuilderError("Tags must be a list of dictionaries.")

        for tag in tags_data:
            if not isinstance(tag, dict) or 'Key' not in tag or 'Value' not in tag:
                raise WAFBuilderError("Each tag must be a dictionary with 'Key' and 'Value'.")
        return tags_data
    except (json.JSONDecodeError, WAFBuilderError) as e:
        raise WAFBuilderError(f"Invalid tags format: {e}")
    except Exception as e:
        raise WAFBuilderError(f"An unexpected error occurred while parsing tags: {e}")

def main():
    """
    Main function to parse arguments and execute WAF operations.
    """
    parser = argparse.ArgumentParser(
        description="AWS WAFv2 Web ACL deployment and management tool."
    )

    parser.add_argument('--region', required=True, help='AWS region (e.g., us-east-1).')
    parser.add_argument('--profile', help='AWS CLI profile to use.')
    parser.add_argument('--scope', default='REGIONAL', choices=['CLOUDFRONT', 'REGIONAL'],
                        help='Scope of the Web ACL (CLOUDFRONT or REGIONAL). Defaults to REGIONAL.')

    subparsers = parser.add_subparsers(dest='command', required=True, help='Available commands')

    # Deploy command
    deploy_parser = subparsers.add_parser('deploy', help='Deploy a new WAF Web ACL.')
    deploy_parser.add_argument('--name', required=True, help='Name of the Web ACL.')
    deploy_parser.add_argument('--description', required=True, help='Description for the Web ACL.')
    deploy_parser.add_argument('--default-action', required=True, choices=['ALLOW', 'BLOCK'],
                               help='Default action for the Web ACL (ALLOW or BLOCK).')
    deploy_parser.add_argument('--rules-file', required=True,
                               help='Path to a JSON file containing WAF rules definitions.')
    deploy_parser.add_argument('--tags', help='JSON string or path to a JSON file for resource tags.')

    # Update command
    update_parser = subparsers.add_parser('update', help='Update an existing WAF Web ACL.')
    update_parser.add_argument('--name', required=True, help='Name of the Web ACL to update.')
    update_parser.add_argument('--description', required=True, help='Description for the Web ACL.')
    update_parser.add_argument('--default-action', required=True, choices=['ALLOW', 'BLOCK'],
                               help='Default action for the Web ACL (ALLOW or BLOCK).')
    update_parser.add_argument('--rules-file', required=True,
                               help='Path to a JSON file containing WAF rules definitions.')
    update_parser.add_argument('--tags', help='JSON string or path to a JSON file for resource tags.')

    # Delete command
    delete_parser = subparsers.add_parser('delete', help='Delete a WAF Web ACL.')
    delete_parser.add_argument('--name', required=True, help='Name of the Web ACL to delete.')

    # List command
    list_parser = subparsers.add_parser('list', help='List existing WAF Web ACLs.')
    list_parser.add_argument('--limit', type=int, default=100,
                             help='Maximum number of Web ACLs to return. Defaults to 100.')

    args = parser.parse_args()

    try:
        waf_manager = WAFManager(args.region, args.profile, args.scope)

        if args.command == 'deploy':
            rules_config = load_config_file(args.rules_file)
            tags = parse_tags(args.tags)
            waf_manager.deploy_web_acl(args.name, args.description, args.default_action, rules_config, tags)
        elif args.command == 'update':
            rules_config = load_config_file(args.rules_file)
            tags = parse_tags(args.tags)
            waf_manager.update_web_acl(args.name, args.description, args.default_action, rules_config, tags)
        elif args.command == 'delete':
            waf_manager.delete_web_acl(args.name)
        elif args.command == 'list':
            waf_manager.list_web_acls(args.limit)

    except WAFBuilderError as e:
        logger.error(f"WAFBuilder Error: {e}")
        sys.exit(1)
    except ClientError as e:
        logger.error(f"AWS Client Error: {e}")
        sys.exit(1)
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()

