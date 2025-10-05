#!/usr/bin/env python3

import argparse
import os
import sys
import json
import subprocess
from pathlib import Path

try:
    import boto3
    from botocore.exceptions import ClientError
except ImportError:
    print("Error: boto3 library not found. Please install it using 'pip install boto3'")
    sys.exit(1)

class BlueprintLibrary:
    """
    A command-line tool for managing and deploying AWS CloudFormation and Terraform blueprints.

    This tool provides functionalities to list available blueprints, deploy them to AWS,
    and manage their lifecycle. It supports both CloudFormation templates and Terraform
    configurations.
    """

    def __init__(self, blueprints_dir="./blueprints"):
        """
        Initializes the BlueprintLibrary with the specified blueprints directory.

        Args:
            blueprints_dir (str): The path to the directory containing blueprint definitions.
        """
        self.blueprints_dir = Path(blueprints_dir).resolve()
        self.cf_client = boto3.client('cloudformation')
        self.s3_client = boto3.client('s3')

        if not self.blueprints_dir.exists():
            print(f"Warning: Blueprints directory '{self.blueprints_dir}' does not exist. "
                  "Please create it and add your blueprints.")
            # Optionally create the directory if it's meant to be managed by the tool
            # self.blueprints_dir.mkdir(parents=True, exist_ok=True)

    def _get_blueprint_path(self, blueprint_name):
        """
        Helper to get the full path to a blueprint directory.
        """
        return self.blueprints_dir / blueprint_name

    def _validate_blueprint_exists(self, blueprint_name):
        """
        Validates if a blueprint directory exists.
        """
        blueprint_path = self._get_blueprint_path(blueprint_name)
        if not blueprint_path.is_dir():
            raise ValueError(f"Blueprint '{blueprint_name}' not found at '{blueprint_path}'.")
        return blueprint_path

    def list_blueprints(self):
        """
        Lists all available blueprints in the configured blueprints directory.

        Returns:
            list: A list of blueprint names (directory names).
        """
        print(f"Searching for blueprints in: {self.blueprints_dir}")
        if not self.blueprints_dir.exists():
            return []

        blueprints = [d.name for d in self.blueprints_dir.iterdir() if d.is_dir()]
        return blueprints

    def _upload_template_to_s3(self, template_path, bucket_name, key_prefix="cloudformation-templates/"):
        """
        Uploads a CloudFormation template to an S3 bucket.

        Args:
            template_path (Path): The path to the CloudFormation template file.
            bucket_name (str): The S3 bucket name.
            key_prefix (str): Prefix for the S3 object key.

        Returns:
            str: The S3 URL of the uploaded template.
        """
        s3_key = f"{key_prefix}{template_path.name}"
        try:
            self.s3_client.upload_file(str(template_path), bucket_name, s3_key)
            template_url = f"https://{bucket_name}.s3.amazonaws.com/{s3_key}"
            print(f"Uploaded {template_path.name} to s3://{bucket_name}/{s3_key}")
            return template_url
        except ClientError as e:
            print(f"Error uploading template to S3: {e}")
            raise

    def deploy_cloudformation(self, blueprint_name, stack_name, parameters=None, capabilities=None, s3_bucket=None):
        """
        Deploys a CloudFormation blueprint.

        Args:
            blueprint_name (str): The name of the blueprint to deploy.
            stack_name (str): The name for the new CloudFormation stack.
            parameters (dict, optional): A dictionary of CloudFormation parameters.
            capabilities (list, optional): A list of capabilities for the stack (e.g., ['CAPABILITY_IAM']).
            s3_bucket (str, optional): An S3 bucket to upload the template to if it's too large.

        Returns:
            dict: The response from the CloudFormation create_stack or update_stack call.
        """
        blueprint_path = self._validate_blueprint_exists(blueprint_name)
        template_file = blueprint_path / "template.yaml"
        if not template_file.exists():
            template_file = blueprint_path / "template.json"
            if not template_file.exists():
                raise FileNotFoundError(f"CloudFormation template (template.yaml or template.json) not found in '{blueprint_path}'.")

        with open(template_file, 'r') as f:
            template_body = f.read()

        cf_parameters = []
        if parameters:
            for k, v in parameters.items():
                cf_parameters.append({'ParameterKey': k, 'ParameterValue': v})

        try:
            # Check if stack already exists
            try:
                self.cf_client.describe_stacks(StackName=stack_name)
                print(f"Stack '{stack_name}' already exists. Attempting to update...")
                response = self.cf_client.update_stack(
                    StackName=stack_name,
                    TemplateBody=template_body,
                    Parameters=cf_parameters,
                    Capabilities=capabilities or [],
                )
                print(f"Stack update initiated for '{stack_name}'. StackId: {response['StackId']}")
            except ClientError as e:
                if "does not exist" in str(e):
                    print(f"Stack '{stack_name}' does not exist. Creating new stack...")
                    response = self.cf_client.create_stack(
                        StackName=stack_name,
                        TemplateBody=template_body,
                        Parameters=cf_parameters,
                        Capabilities=capabilities or [],
                        OnFailure='ROLLBACK'
                    )
                    print(f"Stack creation initiated for '{stack_name}'. StackId: {response['StackId']}")
                else:
                    raise
            return response
        except ClientError as e:
            print(f"Error deploying CloudFormation stack '{stack_name}': {e}")
            raise

    def deploy_terraform(self, blueprint_name, var_file=None, auto_approve=False):
        """
        Deploys a Terraform blueprint.

        This function assumes Terraform is installed and configured in the environment.
        It navigates to the blueprint directory and runs 'terraform init' and 'terraform apply'.

        Args:
            blueprint_name (str): The name of the blueprint to deploy.
            var_file (str, optional): Path to a Terraform variable definition file (.tfvars).
            auto_approve (bool): If True, automatically approve Terraform changes.

        Returns:
            subprocess.CompletedProcess: The result of the terraform apply command.
        """
        blueprint_path = self._validate_blueprint_exists(blueprint_name)

        print(f"Initializing Terraform in '{blueprint_path}'...")
        try:
            init_result = subprocess.run(['terraform', 'init'], cwd=blueprint_path, check=True, capture_output=True, text=True)
            print(init_result.stdout)
        except subprocess.CalledProcessError as e:
            print(f"Error during 'terraform init': {e.stderr}")
            raise

        print(f"Applying Terraform blueprint '{blueprint_name}'...")
        command = ['terraform', 'apply']
        if var_file:
            command.extend(['-var-file', var_file])
        if auto_approve:
            command.append('-auto-approve')

        try:
            apply_result = subprocess.run(command, cwd=blueprint_path, check=True, capture_output=True, text=True)
            print(apply_result.stdout)
            print(apply_result.stderr)
            return apply_result
        except subprocess.CalledProcessError as e:
            print(f"Error during 'terraform apply': {e.stderr}")
            raise

    def destroy_cloudformation(self, stack_name):
        """
        Destroys a CloudFormation stack.

        Args:
            stack_name (str): The name of the CloudFormation stack to destroy.

        Returns:
            dict: The response from the CloudFormation delete_stack call.
        """
        print(f"Attempting to delete CloudFormation stack '{stack_name}'...")
        try:
            response = self.cf_client.delete_stack(StackName=stack_name)
            print(f"Stack deletion initiated for '{stack_name}'.")
            return response
        except ClientError as e:
            if "does not exist" in str(e):
                print(f"Stack '{stack_name}' does not exist. No action needed.")
            else:
                print(f"Error deleting CloudFormation stack '{stack_name}': {e}")
                raise

    def destroy_terraform(self, blueprint_name, var_file=None, auto_approve=False):
        """
        Destroys a Terraform blueprint (resources managed by Terraform).

        This function assumes Terraform is installed and configured in the environment.
        It navigates to the blueprint directory and runs 'terraform destroy'.

        Args:
            blueprint_name (str): The name of the blueprint whose resources to destroy.
            var_file (str, optional): Path to a Terraform variable definition file (.tfvars).
            auto_approve (bool): If True, automatically approve Terraform changes.

        Returns:
            subprocess.CompletedProcess: The result of the terraform destroy command.
        """
        blueprint_path = self._validate_blueprint_exists(blueprint_name)

        print(f"Destroying Terraform blueprint '{blueprint_name}'...")
        command = ['terraform', 'destroy']
        if var_file:
            command.extend(['-var-file', var_file])
        if auto_approve:
            command.append('-auto-approve')

        try:
            destroy_result = subprocess.run(command, cwd=blueprint_path, check=True, capture_output=True, text=True)
            print(destroy_result.stdout)
            print(destroy_result.stderr)
            return destroy_result
        except subprocess.CalledProcessError as e:
            print(f"Error during 'terraform destroy': {e.stderr}")
            raise

def main():
    parser = argparse.ArgumentParser(
        description="AWS Blueprint Library CLI tool for CloudFormation and Terraform."
    )
    parser.add_argument(
        "--blueprints-dir",
        default="./blueprints",
        help="Directory containing blueprint definitions (default: ./blueprints)"
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # List command
    list_parser = subparsers.add_parser("list", help="List available blueprints")

    # Deploy CloudFormation command
    deploy_cf_parser = subparsers.add_parser("deploy-cf", help="Deploy a CloudFormation blueprint")
    deploy_cf_parser.add_argument("blueprint_name", help="Name of the CloudFormation blueprint to deploy")
    deploy_cf_parser.add_argument("stack_name", help="Name for the CloudFormation stack")
    deploy_cf_parser.add_argument(
        "--parameters",
        nargs='*',
        metavar='KEY=VALUE',
        help="CloudFormation parameters (e.g., Key1=Value1 Key2=Value2)"
    )
    deploy_cf_parser.add_argument(
        "--capabilities",
        nargs='*',
        default=['CAPABILITY_IAM', 'CAPABILITY_NAMED_IAM', 'CAPABILITY_AUTO_EXPAND'],
        help="CloudFormation capabilities (e.g., CAPABILITY_IAM)"
    )
    deploy_cf_parser.add_argument(
        "--s3-bucket",
        help="S3 bucket to upload large CloudFormation templates (optional)"
    )

    # Deploy Terraform command
    deploy_tf_parser = subparsers.add_parser("deploy-tf", help="Deploy a Terraform blueprint")
    deploy_tf_parser.add_argument("blueprint_name", help="Name of the Terraform blueprint to deploy")
    deploy_tf_parser.add_argument("--var-file", help="Path to a Terraform variable definition file (.tfvars)")
    deploy_tf_parser.add_argument("--auto-approve", action="store_true", help="Automatically approve Terraform changes")

    # Destroy CloudFormation command
    destroy_cf_parser = subparsers.add_parser("destroy-cf", help="Destroy a CloudFormation stack")
    destroy_cf_parser.add_argument("stack_name", help="Name of the CloudFormation stack to destroy")

    # Destroy Terraform command
    destroy_tf_parser = subparsers.add_parser("destroy-tf", help="Destroy a Terraform blueprint")
    destroy_tf_parser.add_argument("blueprint_name", help="Name of the Terraform blueprint to destroy")
    destroy_tf_parser.add_argument("--var-file", help="Path to a Terraform variable definition file (.tfvars)")
    destroy_tf_parser.add_argument("--auto-approve", action="store_true", help="Automatically approve Terraform changes")

    args = parser.parse_args()

    library = BlueprintLibrary(blueprints_dir=args.blueprints_dir)

    try:
        if args.command == "list":
            blueprints = library.list_blueprints()
            if blueprints:
                print("\nAvailable Blueprints:")
                for bp in blueprints:
                    print(f"  - {bp}")
            else:
                print("No blueprints found.")
        elif args.command == "deploy-cf":
            params = {}
            if args.parameters:
                for p in args.parameters:
                    key, value = p.split('=', 1)
                    params[key] = value
            library.deploy_cloudformation(
                args.blueprint_name, args.stack_name, parameters=params, capabilities=args.capabilities, s3_bucket=args.s3_bucket
            )
        elif args.command == "deploy-tf":
            library.deploy_terraform(
                args.blueprint_name, var_file=args.var_file, auto_approve=args.auto_approve
            )
        elif args.command == "destroy-cf":
            library.destroy_cloudformation(args.stack_name)
        elif args.command == "destroy-tf":
            library.destroy_terraform(
                args.blueprint_name, var_file=args.var_file, auto_approve=args.auto_approve
            )
        else:
            parser.print_help()
    except (ValueError, FileNotFoundError, ClientError, subprocess.CalledProcessError) as e:
        print(f"\nError: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()

