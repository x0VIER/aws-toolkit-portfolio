
import argparse
import boto3
import json
import sys

class CDNManager:
    """
    A comprehensive tool for managing AWS CloudFront distributions.

    This class provides functionalities to list, get information about, create cache invalidations,
    and update origins for CloudFront distributions.
    """

    def __init__(self, profile_name=None, region_name=None):
        """
        Initializes the CDNManager with a boto3 CloudFront client.

        Args:
            profile_name (str, optional): The name of the AWS profile to use. Defaults to None.
            region_name (str, optional): The AWS region to use. Defaults to None.
        """
        try:
            self.session = boto3.Session(profile_name=profile_name, region_name=region_name)
            self.cloudfront_client = self.session.client('cloudfront')
            print(f"Successfully initialized CloudFront client for profile: {profile_name or 'default'}, region: {region_name or 'default'}")
        except Exception as e:
            print(f"Error initializing AWS session or CloudFront client: {e}", file=sys.stderr)
            sys.exit(1)

    def _get_distribution_config(self, distribution_id):
        """
        Helper method to get the configuration and ETag of a distribution.
        """
        try:
            response = self.cloudfront_client.get_distribution_config(Id=distribution_id)
            return response['DistributionConfig'], response['ETag']
        except self.cloudfront_client.exceptions.NoSuchDistribution as e:
            print(f"Error: Distribution with ID '{distribution_id}' not found.", file=sys.stderr)
            return None, None
        except Exception as e:
            print(f"Error getting distribution config for '{distribution_id}': {e}", file=sys.stderr)
            return None, None

    def list_distributions(self):
        """
        Lists all CloudFront distributions in the account.

        Returns:
            list: A list of dictionaries, each representing a CloudFront distribution.
        """
        print("Listing CloudFront distributions...")
        distributions = []
        paginator = self.cloudfront_client.get_paginator('list_distributions')
        try:
            for page in paginator.paginate():
                if 'Items' in page['DistributionList']:
                    for dist in page['DistributionList']['Items']:
                        distributions.append({
                            'Id': dist['Id'],
                            'DomainName': dist['DomainName'],
                            'Status': dist['Status'],
                            'Enabled': dist['Enabled'],
                            'Comment': dist.get('Comment', 'N/A'),
                            'Origins': [o['Id'] for o in dist['Origins']['Items']] if 'Origins' in dist and 'Items' in dist['Origins'] else []
                        })
            if not distributions:
                print("No CloudFront distributions found.")
            return distributions
        except Exception as e:
            print(f"Error listing distributions: {e}", file=sys.stderr)
            return []

    def get_distribution_info(self, distribution_id):
        """
        Retrieves detailed information for a specific CloudFront distribution.

        Args:
            distribution_id (str): The ID of the CloudFront distribution.

        Returns:
            dict: A dictionary containing detailed distribution information, or None if not found.
        """
        print(f"Getting detailed information for distribution ID: {distribution_id}...")
        try:
            response = self.cloudfront_client.get_distribution(Id=distribution_id)
            return response['Distribution']
        except self.cloudfront_client.exceptions.NoSuchDistribution:
            print(f"Error: Distribution with ID '{distribution_id}' not found.", file=sys.stderr)
            return None
        except Exception as e:
            print(f"Error getting distribution info for '{distribution_id}': {e}", file=sys.stderr)
            return None

    def create_invalidation(self, distribution_id, paths):
        """
        Creates a cache invalidation for specified paths in a CloudFront distribution.

        Args:
            distribution_id (str): The ID of the CloudFront distribution.
            paths (list): A list of paths to invalidate (e.g., ['/index.html', '/images/*']).

        Returns:
            dict: The invalidation response, or None on failure.
        """
        print(f"Creating invalidation for distribution ID '{distribution_id}' for paths: {', '.join(paths)}...")
        try:
            response = self.cloudfront_client.create_invalidation(
                DistributionId=distribution_id,
                InvalidationBatch={
                    'Paths': {
                        'Quantity': len(paths),
                        'Items': paths
                    },
                    'CallerReference': str(hash(f"{distribution_id}-{'-'.join(paths)}-{sys.maxsize}")) # Unique reference
                }
            )
            print(f"Invalidation request submitted successfully. Invalidation ID: {response['Invalidation']['Id']}")
            return response['Invalidation']
        except self.cloudfront_client.exceptions.NoSuchDistribution:
            print(f"Error: Distribution with ID '{distribution_id}' not found.", file=sys.stderr)
            return None
        except Exception as e:
            print(f"Error creating invalidation for '{distribution_id}': {e}", file=sys.stderr)
            return None

    def update_origin(self, distribution_id, current_origin_id, new_origin_domain_name, new_origin_path=None):
        """
        Updates the domain name and optionally the origin path for a specific origin in a CloudFront distribution.

        Args:
            distribution_id (str): The ID of the CloudFront distribution.
            current_origin_id (str): The ID of the origin to update.
            new_origin_domain_name (str): The new domain name for the origin.
            new_origin_path (str, optional): The new origin path. Defaults to None.

        Returns:
            dict: The updated distribution information, or None on failure.
        """
        print(f"Updating origin '{current_origin_id}' for distribution ID '{distribution_id}'...")
        config, etag = self._get_distribution_config(distribution_id)
        if not config or not etag:
            return None

        updated = False
        for origin in config['Origins']['Items']:
            if origin['Id'] == current_origin_id:
                if origin['DomainName'] != new_origin_domain_name:
                    origin['DomainName'] = new_origin_domain_name
                    updated = True
                if new_origin_path is not None and origin.get('OriginPath') != new_origin_path:
                    origin['OriginPath'] = new_origin_path
                    updated = True
                break
        else:
            print(f"Error: Origin with ID '{current_origin_id}' not found in distribution '{distribution_id}'.", file=sys.stderr)
            return None

        if not updated:
            print(f"No changes detected for origin '{current_origin_id}'. Skipping update.")
            return self.get_distribution_info(distribution_id)

        try:
            response = self.cloudfront_client.update_distribution(
                DistributionConfig=config,
                Id=distribution_id,
                IfMatch=etag
            )
            print(f"Origin '{current_origin_id}' updated successfully for distribution '{distribution_id}'.")
            return response['Distribution']
        except self.cloudfront_client.exceptions.NoSuchDistribution:
            print(f"Error: Distribution with ID '{distribution_id}' not found.", file=sys.stderr)
            return None
        except self.cloudfront_client.exceptions.DistributionAlreadyExists:
            print(f"Error: A distribution with the same configuration already exists.", file=sys.stderr)
            return None
        except Exception as e:
            print(f"Error updating origin for '{distribution_id}': {e}", file=sys.stderr)
            return None

    def enable_distribution(self, distribution_id):
        """
        Enables a CloudFront distribution.

        Args:
            distribution_id (str): The ID of the CloudFront distribution.

        Returns:
            dict: The updated distribution information, or None on failure.
        """
        print(f"Enabling distribution ID '{distribution_id}'...")
        config, etag = self._get_distribution_config(distribution_id)
        if not config or not etag:
            return None

        if config['Enabled']:
            print(f"Distribution '{distribution_id}' is already enabled.")
            return self.get_distribution_info(distribution_id)

        config['Enabled'] = True
        try:
            response = self.cloudfront_client.update_distribution(
                DistributionConfig=config,
                Id=distribution_id,
                IfMatch=etag
            )
            print(f"Distribution '{distribution_id}' enabled successfully.")
            return response['Distribution']
        except self.cloudfront_client.exceptions.NoSuchDistribution:
            print(f"Error: Distribution with ID '{distribution_id}' not found.", file=sys.stderr)
            return None
        except Exception as e:
            print(f"Error enabling distribution '{distribution_id}': {e}", file=sys.stderr)
            return None

    def disable_distribution(self, distribution_id):
        """
        Disables a CloudFront distribution.

        Args:
            distribution_id (str): The ID of the CloudFront distribution.

        Returns:
            dict: The updated distribution information, or None on failure.
        """
        print(f"Disabling distribution ID '{distribution_id}'...")
        config, etag = self._get_distribution_config(distribution_id)
        if not config or not etag:
            return None

        if not config['Enabled']:
            print(f"Distribution '{distribution_id}' is already disabled.")
            return self.get_distribution_info(distribution_id)

        config['Enabled'] = False
        try:
            response = self.cloudfront_client.update_distribution(
                DistributionConfig=config,
                Id=distribution_id,
                IfMatch=etag
            )
            print(f"Distribution '{distribution_id}' disabled successfully.")
            return response['Distribution']
        except self.cloudfront_client.exceptions.NoSuchDistribution:
            print(f"Error: Distribution with ID '{distribution_id}' not found.", file=sys.stderr)
            return None
        except Exception as e:
            print(f"Error disabling distribution '{distribution_id}': {e}", file=sys.stderr)
            return None

def main():
    parser = argparse.ArgumentParser(
        description="AWS CloudFront Distribution Management Tool."
    )
    parser.add_argument('--profile', type=str, help='The AWS profile to use.')
    parser.add_argument('--region', type=str, help='The AWS region to use.')

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # List distributions command
    list_parser = subparsers.add_parser('list', help='List all CloudFront distributions.')

    # Get distribution info command
    get_parser = subparsers.add_parser('get', help='Get detailed information for a specific distribution.')
    get_parser.add_argument('--id', required=True, help='The ID of the CloudFront distribution.')

    # Invalidate cache command
    invalidate_parser = subparsers.add_parser('invalidate', help='Create a cache invalidation for a distribution.')
    invalidate_parser.add_argument('--id', required=True, help='The ID of the CloudFront distribution.')
    invalidate_parser.add_argument('--paths', nargs='+', required=True, help='List of paths to invalidate (e.g., /index.html /images/*).')

    # Update origin command
    update_origin_parser = subparsers.add_parser('update-origin', help='Update an origin\'s domain name and/or path in a distribution.')
    update_origin_parser.add_argument('--id', required=True, help='The ID of the CloudFront distribution.')
    update_origin_parser.add_argument('--origin-id', required=True, help='The ID of the origin to update.')
    update_origin_parser.add_argument('--new-domain', required=True, help='The new domain name for the origin.')
    update_origin_parser.add_argument('--new-path', help='The new origin path (optional).')

    # Enable distribution command
    enable_parser = subparsers.add_parser('enable', help='Enable a CloudFront distribution.')
    enable_parser.add_argument('--id', required=True, help='The ID of the CloudFront distribution.')

    # Disable distribution command
    disable_parser = subparsers.add_parser('disable', help='Disable a CloudFront distribution.')
    disable_parser.add_argument('--id', required=True, help='The ID of the CloudFront distribution.')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    manager = CDNManager(profile_name=args.profile, region_name=args.region)

    if args.command == 'list':
        distributions = manager.list_distributions()
        if distributions:
            print(json.dumps(distributions, indent=2))
    elif args.command == 'get':
        distribution = manager.get_distribution_info(args.id)
        if distribution:
            print(json.dumps(distribution, indent=2))
    elif args.command == 'invalidate':
        invalidation = manager.create_invalidation(args.id, args.paths)
        if invalidation:
            print(json.dumps(invalidation, indent=2))
    elif args.command == 'update-origin':
        distribution = manager.update_origin(args.id, args.origin_id, args.new_domain, args.new_path)
        if distribution:
            print(json.dumps(distribution, indent=2))
    elif args.command == 'enable':
        distribution = manager.enable_distribution(args.id)
        if distribution:
            print(json.dumps(distribution, indent=2))
    elif args.command == 'disable':
        distribution = manager.disable_distribution(args.id)
        if distribution:
            print(json.dumps(distribution, indent=2))

if __name__ == '__main__':
    main()

