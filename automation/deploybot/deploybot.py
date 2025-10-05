
import argparse
import boto3
import json
import logging
import os
import sys
import time
import yaml

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class DeployBot:
    """
    DeployBot is a command-line tool for one-click deployment automation and rollback
    of full-stack applications across multiple AWS services.
    """

    def __init__(self, config_path):
        """
        Initializes DeployBot with the provided configuration.

        Args:
            config_path (str): Path to the YAML configuration file.
        """
        self.config = self._load_config(config_path)
        self.aws_region = self.config.get('aws_region', 'us-east-1')
        boto3.setup_default_session(region_name=self.aws_region)
        self.s3_client = boto3.client('s3')
        self.ec2_client = boto3.client('ec2')
        self.ecs_client = boto3.client('ecs')
        self.lambda_client = boto3.client('lambda')
        self.cloudformation_client = boto3.client('cloudformation')
        logging.info(f"DeployBot initialized for AWS region: {self.aws_region}")

    def _load_config(self, config_path):
        """
        Loads the deployment configuration from a YAML file.

        Args:
            config_path (str): Path to the YAML configuration file.

        Returns:
            dict: Loaded configuration.

        Raises:
            FileNotFoundError: If the configuration file does not exist.
            yaml.YAMLError: If there is an error parsing the YAML file.
        """
        if not os.path.exists(config_path):
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        try:
            with open(config_path, 'r') as f:
                config = yaml.safe_load(f)
            logging.info(f"Configuration loaded from {config_path}")
            return config
        except yaml.YAMLError as e:
            logging.error(f"Error parsing YAML configuration: {e}")
            raise

    def _validate_config(self, required_keys):
        """
        Validates the loaded configuration against a list of required keys.

        Args:
            required_keys (list): A list of keys that must be present in the configuration.

        Returns:
            bool: True if configuration is valid, False otherwise.
        """
        for key in required_keys:
            if key not in self.config:
                logging.error(f"Missing required configuration key: {key}")
                return False
        return True

    def deploy_s3_website(self, app_name):
        """
        Deploys a static website to S3.

        Args:
            app_name (str): The name of the application as defined in the config.

        Returns:
            bool: True if deployment is successful, False otherwise.
        """
        app_config = self.config.get('applications', {}).get(app_name, {})
        s3_config = app_config.get('s3_website', {})

        if not self._validate_config(['bucket_name', 'source_dir'], s3_config):
            logging.error(f"S3 website configuration for {app_name} is incomplete.")
            return False

        bucket_name = s3_config['bucket_name']
        source_dir = s3_config['source_dir']

        if not os.path.isdir(source_dir):
            logging.error(f"Source directory not found: {source_dir}")
            return False

        try:
            logging.info(f"Creating S3 bucket '{bucket_name}' if it does not exist.")
            self.s3_client.create_bucket(Bucket=bucket_name, CreateBucketConfiguration={'LocationConstraint': self.aws_region})
            self.s3_client.put_bucket_website(Bucket=bucket_name, WebsiteConfiguration={'IndexDocument': {'Suffix': 'index.html'}, 'ErrorDocument': {'Key': 'error.html'}})
            logging.info(f"Bucket '{bucket_name}' configured for static website hosting.")

            logging.info(f"Uploading files from '{source_dir}' to S3 bucket '{bucket_name}'.")
            for root, _, files in os.walk(source_dir):
                for file in files:
                    file_path = os.path.join(root, file)
                    s3_key = os.path.relpath(file_path, source_dir)
                    self.s3_client.upload_file(file_path, bucket_name, s3_key, ExtraArgs={'ContentType': self._get_mime_type(file)})
                    logging.info(f"Uploaded {s3_key}")
            logging.info(f"S3 website deployment for '{app_name}' successful.")
            return True
        except Exception as e:
            logging.error(f"Error deploying S3 website for '{app_name}': {e}")
            return False

    def _get_mime_type(self, filename):
        """
        Determines the MIME type based on file extension.
        """
        mime_types = {
            '.html': 'text/html',
            '.css': 'text/css',
            '.js': 'application/javascript',
            '.json': 'application/json',
            '.png': 'image/png',
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.gif': 'image/gif',
            '.svg': 'image/svg+xml',
            '.txt': 'text/plain'
        }
        ext = os.path.splitext(filename)[1].lower()
        return mime_types.get(ext, 'application/octet-stream')

    def deploy_lambda_function(self, app_name):
        """
        Deploys or updates an AWS Lambda function.

        Args:
            app_name (str): The name of the application as defined in the config.

        Returns:
            bool: True if deployment is successful, False otherwise.
        """
        app_config = self.config.get('applications', {}).get(app_name, {})
        lambda_config = app_config.get('lambda_function', {})

        required_keys = ['function_name', 'runtime', 'handler', 'role_arn', 'zip_file_path']
        if not self._validate_config(required_keys, lambda_config):
            logging.error(f"Lambda function configuration for {app_name} is incomplete.")
            return False

        function_name = lambda_config['function_name']
        runtime = lambda_config['runtime']
        handler = lambda_config['handler']
        role_arn = lambda_config['role_arn']
        zip_file_path = lambda_config['zip_file_path']
        description = lambda_config.get('description', f"Lambda function for {app_name}")
        timeout = lambda_config.get('timeout', 30)
        memory = lambda_config.get('memory', 128)

        if not os.path.exists(zip_file_path):
            logging.error(f"Lambda deployment package not found: {zip_file_path}")
            return False

        try:
            with open(zip_file_path, 'rb') as f:
                zip_content = f.read()

            try:
                # Try to update the function first
                self.lambda_client.update_function_code(
                    FunctionName=function_name,
                    ZipFile=zip_content
                )
                logging.info(f"Lambda function '{function_name}' code updated.")
                # Optionally update configuration if needed
                self.lambda_client.update_function_configuration(
                    FunctionName=function_name,
                    Runtime=runtime,
                    Role=role_arn,
                    Handler=handler,
                    Description=description,
                    Timeout=timeout,
                    MemorySize=memory
                )
                logging.info(f"Lambda function '{function_name}' configuration updated.")
            except self.lambda_client.exceptions.ResourceNotFoundException:
                # If function does not exist, create it
                self.lambda_client.create_function(
                    FunctionName=function_name,
                    Runtime=runtime,
                    Role=role_arn,
                    Handler=handler,
                    Code={'ZipFile': zip_content},
                    Description=description,
                    Timeout=timeout,
                    MemorySize=memory
                )
                logging.info(f"Lambda function '{function_name}' created.")

            logging.info(f"Lambda function deployment for '{app_name}' successful.")
            return True
        except Exception as e:
            logging.error(f"Error deploying Lambda function for '{app_name}': {e}")
            return False

    def deploy_cloudformation_stack(self, app_name):
        """
        Deploys or updates an AWS CloudFormation stack.

        Args:
            app_name (str): The name of the application as defined in the config.

        Returns:
            bool: True if deployment is successful, False otherwise.
        """
        app_config = self.config.get('applications', {}).get(app_name, {})
        cf_config = app_config.get('cloudformation_stack', {})

        required_keys = ['stack_name', 'template_path']
        if not self._validate_config(required_keys, cf_config):
            logging.error(f"CloudFormation stack configuration for {app_name} is incomplete.")
            return False

        stack_name = cf_config['stack_name']
        template_path = cf_config['template_path']
        parameters = cf_config.get('parameters', [])
        capabilities = cf_config.get('capabilities', ['CAPABILITY_IAM'])

        if not os.path.exists(template_path):
            logging.error(f"CloudFormation template not found: {template_path}")
            return False

        try:
            with open(template_path, 'r') as f:
                template_body = f.read()

            # Convert parameters to CloudFormation format
            cf_parameters = [{'ParameterKey': k, 'ParameterValue': v} for param in parameters for k, v in param.items()]

            # Check if stack exists
            stack_exists = False
            try:
                self.cloudformation_client.describe_stacks(StackName=stack_name)
                stack_exists = True
            except self.cloudformation_client.exceptions.ClientError as e:
                if 'Stack with id {} does not exist'.format(stack_name) in str(e):
                    stack_exists = False
                else:
                    raise

            if stack_exists:
                logging.info(f"Updating CloudFormation stack '{stack_name}'.")
                self.cloudformation_client.update_stack(
                    StackName=stack_name,
                    TemplateBody=template_body,
                    Parameters=cf_parameters,
                    Capabilities=capabilities
                )
                waiter = self.cloudformation_client.get_waiter('stack_update_complete')
                logging.info(f"Waiting for stack '{stack_name}' to update...")
                waiter.wait(StackName=stack_name)
                logging.info(f"CloudFormation stack '{stack_name}' updated successfully.")
            else:
                logging.info(f"Creating CloudFormation stack '{stack_name}'.")
                self.cloudformation_client.create_stack(
                    StackName=stack_name,
                    TemplateBody=template_body,
                    Parameters=cf_parameters,
                    Capabilities=capabilities
                )
                waiter = self.cloudformation_client.get_waiter('stack_create_complete')
                logging.info(f"Waiting for stack '{stack_name}' to create...")
                waiter.wait(StackName=stack_name)
                logging.info(f"CloudFormation stack '{stack_name}' created successfully.")

            logging.info(f"CloudFormation stack deployment for '{app_name}' successful.")
            return True
        except Exception as e:
            logging.error(f"Error deploying CloudFormation stack for '{app_name}': {e}")
            return False

    def deploy_application(self, app_name):
        """
        Deploys a full-stack application based on its configuration.

        Args:
            app_name (str): The name of the application to deploy.

        Returns:
            bool: True if all components are deployed successfully, False otherwise.
        """
        logging.info(f"Initiating deployment for application: {app_name}")
        app_config = self.config.get('applications', {}).get(app_name)

        if not app_config:
            logging.error(f"Application '{app_name}' not found in configuration.")
            return False

        success = True
        if 's3_website' in app_config:
            logging.info(f"Deploying S3 website for {app_name}...")
            if not self.deploy_s3_website(app_name):
                success = False
        if 'lambda_function' in app_config:
            logging.info(f"Deploying Lambda function for {app_name}...")
            if not self.deploy_lambda_function(app_name):
                success = False
        if 'cloudformation_stack' in app_config:
            logging.info(f"Deploying CloudFormation stack for {app_name}...")
            if not self.deploy_cloudformation_stack(app_name):
                success = False

        if success:
            logging.info(f"Deployment for application '{app_name}' completed successfully.")
        else:
            logging.error(f"Deployment for application '{app_name}' failed.")
        return success

    def rollback_cloudformation_stack(self, app_name):
        """
        Rolls back an AWS CloudFormation stack to its previous state.

        Args:
            app_name (str): The name of the application as defined in the config.

        Returns:
            bool: True if rollback is successful, False otherwise.
        """
        app_config = self.config.get('applications', {}).get(app_name, {})
        cf_config = app_config.get('cloudformation_stack', {})

        if 'stack_name' not in cf_config:
            logging.error(f"CloudFormation stack name not found for rollback of {app_name}.")
            return False

        stack_name = cf_config['stack_name']

        try:
            logging.info(f"Initiating rollback for CloudFormation stack '{stack_name}'.")
            self.cloudformation_client.rollback_stack(StackName=stack_name)
            waiter = self.cloudformation_client.get_waiter('stack_rollback_complete')
            logging.info(f"Waiting for stack '{stack_name}' to rollback...")
            waiter.wait(StackName=stack_name)
            logging.info(f"CloudFormation stack '{stack_name}' rolled back successfully.")
            return True
        except self.cloudformation_client.exceptions.ClientError as e:
            if 'No updates are to be performed' in str(e):
                logging.warning(f"No updates to rollback for stack '{stack_name}'.")
                return True
            else:
                logging.error(f"Error rolling back CloudFormation stack '{stack_name}': {e}")
                return False
        except Exception as e:
            logging.error(f"Error rolling back CloudFormation stack '{stack_name}': {e}")
            return False

    def rollback_application(self, app_name):
        """
        Initiates rollback for a full-stack application.

        Args:
            app_name (str): The name of the application to rollback.

        Returns:
            bool: True if rollback is successful, False otherwise.
        """
        logging.info(f"Initiating rollback for application: {app_name}")
        app_config = self.config.get('applications', {}).get(app_name)

        if not app_config:
            logging.error(f"Application '{app_name}' not found in configuration.")
            return False

        success = True
        # Rollback order might be important, e.g., CloudFormation first to revert infrastructure changes
        if 'cloudformation_stack' in app_config:
            logging.info(f"Rolling back CloudFormation stack for {app_name}...")
            if not self.rollback_cloudformation_stack(app_name):
                success = False
        # Add rollback logic for other services if applicable (e.g., Lambda versioning, S3 versioning)
        # For S3 website, rollback would typically involve re-uploading a previous version or using S3 versioning.
        # For Lambda, it would involve updating the function to a previous version.
        # These are more complex and depend on specific versioning strategies.

        if success:
            logging.info(f"Rollback for application '{app_name}' completed successfully.")
        else:
            logging.error(f"Rollback for application '{app_name}' failed.")
        return success

    def get_deployment_status(self, app_name):
        """
        Retrieves the deployment status for a given application.

        Args:
            app_name (str): The name of the application.

        Returns:
            dict: A dictionary containing the status of different components.
        """
        logging.info(f"Getting deployment status for application: {app_name}")
        app_config = self.config.get('applications', {}).get(app_name)

        if not app_config:
            logging.error(f"Application '{app_name}' not found in configuration.")
            return {}

        status = {'application': app_name, 'components': {}}

        if 's3_website' in app_config:
            bucket_name = app_config['s3_website'].get('bucket_name')
            if bucket_name:
                try:
                    self.s3_client.get_bucket_website(Bucket=bucket_name)
                    status['components']['s3_website'] = 'Deployed'
                except Exception:
                    status['components']['s3_website'] = 'Not Deployed or Error'

        if 'lambda_function' in app_config:
            function_name = app_config['lambda_function'].get('function_name')
            if function_name:
                try:
                    response = self.lambda_client.get_function(FunctionName=function_name)
                    status['components']['lambda_function'] = response['Configuration']['State']
                except Exception:
                    status['components']['lambda_function'] = 'Not Deployed or Error'

        if 'cloudformation_stack' in app_config:
            stack_name = app_config['cloudformation_stack'].get('stack_name')
            if stack_name:
                try:
                    response = self.cloudformation_client.describe_stacks(StackName=stack_name)
                    stack_status = response['Stacks'][0]['StackStatus']
                    status['components']['cloudformation_stack'] = stack_status
                except Exception:
                    status['components']['cloudformation_stack'] = 'Not Deployed or Error'

        logging.info(f"Status for '{app_name}': {json.dumps(status['components'], indent=2)}")
        return status

def main():
    """
    Main entry point for the DeployBot CLI tool.
    """
    parser = argparse.ArgumentParser(
        description='DeployBot: One-click deployment and rollback automation for full-stack applications on AWS.'
    )
    parser.add_argument(
        '--config', '-c', 
        type=str, 
        default='config.yaml', 
        help='Path to the deployment configuration YAML file (default: config.yaml)'
    )

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Deploy command
    deploy_parser = subparsers.add_parser('deploy', help='Deploy an application.')
    deploy_parser.add_argument(
        'app_name', 
        type=str, 
        help='Name of the application to deploy as defined in the config file.'
    )

    # Rollback command
    rollback_parser = subparsers.add_parser('rollback', help='Rollback an application.')
    rollback_parser.add_argument(
        'app_name', 
        type=str, 
        help='Name of the application to rollback as defined in the config file.'
    )

    # Status command
    status_parser = subparsers.add_parser('status', help='Get deployment status of an application.')
    status_parser.add_argument(
        'app_name', 
        type=str, 
        help='Name of the application to get status for as defined in the config file.'
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    try:
        deploy_bot = DeployBot(args.config)

        if args.command == 'deploy':
            deploy_bot.deploy_application(args.app_name)
        elif args.command == 'rollback':
            deploy_bot.rollback_application(args.app_name)
        elif args.command == 'status':
            deploy_bot.get_deployment_status(args.app_name)

    except FileNotFoundError as e:
        logging.error(f"Configuration error: {e}")
        sys.exit(1)
    except yaml.YAMLError as e:
        logging.error(f"Configuration parsing error: {e}")
        sys.exit(1)
    except Exception as e:
        logging.error(f"An unexpected error occurred: {e}")
        sys.exit(1)

if __name__ == '__main__':
    main()

