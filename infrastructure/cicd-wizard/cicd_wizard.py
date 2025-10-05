
import argparse
import boto3
import json
import os
import sys

class CICDWizard:
    """A class to manage AWS CodePipeline and CodeBuild resources."""

    def __init__(self, region_name='us-east-1'):
        """Initializes the CICDWizard with a specified AWS region.

        Args:
            region_name (str): The AWS region to operate in.
        """
        self.codepipeline_client = boto3.client('codepipeline', region_name=region_name)
        self.codebuild_client = boto3.client('codebuild', region_name=region_name)
        self.iam_client = boto3.client('iam', region_name=region_name)
        self.s3_client = boto3.client('s3', region_name=region_name)
        self.region_name = region_name

    def _create_s3_bucket(self, bucket_name):
        """Creates an S3 bucket for CodePipeline artifacts.

        Args:
            bucket_name (str): The name of the S3 bucket to create.

        Returns:
            str: The name of the created S3 bucket.
        """
        try:
            print(f"Attempting to create S3 bucket: {bucket_name}")
            if self.region_name == 'us-east-1':
                self.s3_client.create_bucket(Bucket=bucket_name)
            else:
                self.s3_client.create_bucket(Bucket=bucket_name, CreateBucketConfiguration={'LocationConstraint': self.region_name})
            print(f"S3 bucket '{bucket_name}' created successfully.")
            return bucket_name
        except self.s3_client.exceptions.BucketAlreadyOwnedByYou:
            print(f"S3 bucket '{bucket_name}' already exists and is owned by you. Skipping creation.")
            return bucket_name
        except Exception as e:
            print(f"Error creating S3 bucket '{bucket_name}': {e}")
            raise

    def _create_iam_role(self, role_name, service, policy_arn=None):
        """Creates an IAM role with a trust policy and optionally attaches a managed policy.

        Args:
            role_name (str): The name of the IAM role to create.
            service (str): The AWS service that will assume this role (e.g., 'codepipeline.amazonaws.com').
            policy_arn (str, optional): The ARN of a managed policy to attach. Defaults to None.

        Returns:
            str: The ARN of the created or existing IAM role.
        """
        assume_role_policy_document = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Principal": {"Service": service},
                    "Action": "sts:AssumeRole"
                }
            ]
        }
        try:
            print(f"Attempting to create IAM role: {role_name}")
            response = self.iam_client.create_role(
                RoleName=role_name,
                AssumeRolePolicyDocument=json.dumps(assume_role_policy_document),
                Description=f'IAM role for {service} access'
            )
            role_arn = response['Role']['Arn']
            print(f"IAM role '{role_name}' created successfully with ARN: {role_arn}")

            if policy_arn:
                print(f"Attaching policy '{policy_arn}' to role '{role_name}'")
                self.iam_client.attach_role_policy(RoleName=role_name, PolicyArn=policy_arn)
                print(f"Policy '{policy_arn}' attached to role '{role_name}'.")
            return role_arn
        except self.iam_client.exceptions.EntityAlreadyExistsException:
            print(f"IAM role '{role_name}' already exists. Retrieving ARN.")
            role_arn = self.iam_client.get_role(RoleName=role_name)['Role']['Arn']
            if policy_arn:
                # Check if policy is already attached
                attached_policies = self.iam_client.list_attached_role_policies(RoleName=role_name)['AttachedPolicies']
                if not any(p['PolicyArn'] == policy_arn for p in attached_policies):
                    print(f"Attaching policy '{policy_arn}' to existing role '{role_name}'")
                    self.iam_client.attach_role_policy(RoleName=role_name, PolicyArn=policy_arn)
                    print(f"Policy '{policy_arn}' attached to role '{role_name}'.")
                else:
                    print(f"Policy '{policy_arn}' is already attached to role '{role_name}'.")
            return role_arn
        except Exception as e:
            print(f"Error creating or configuring IAM role '{role_name}': {e}")
            raise

    def _get_iam_role_arn(self, role_name):
        """Retrieves the ARN of an existing IAM role.

        Args:
            role_name (str): The name of the IAM role.

        Returns:
            str: The ARN of the IAM role.

        Raises:
            Exception: If the role does not exist.
        """
        try:
            response = self.iam_client.get_role(RoleName=role_name)
            return response['Role']['Arn']
        except self.iam_client.exceptions.NoSuchEntityException:
            raise Exception(f"IAM role '{role_name}' does not exist.")
        except Exception as e:
            print(f"Error retrieving IAM role '{role_name}': {e}")
            raise

    def create_pipeline(self, pipeline_name, repo_owner, repo_name, branch, github_token_secret_arn, buildspec_path, deploy_type, deploy_target=None):
        """Creates an AWS CodePipeline with CodeBuild for CI/CD.

        Args:
            pipeline_name (str): The name of the CodePipeline.
            repo_owner (str): The owner of the GitHub repository.
            repo_name (str): The name of the GitHub repository.
            branch (str): The branch to monitor for changes (e.g., 'main').
            github_token_secret_arn (str): The ARN of the AWS Secrets Manager secret containing the GitHub OAuth token.
            buildspec_path (str): The path to the buildspec.yml file in the repository.
            deploy_type (str): The type of deployment (e.g., 'S3', 'ECS', 'ElasticBeanstalk').
            deploy_target (str, optional): The target for deployment (e.g., S3 bucket name, ECS service name). Required for 'S3' and 'ECS' deploy_type.
        """
        print(f"Starting creation of CI/CD pipeline '{pipeline_name}'...")

        # 1. Create S3 bucket for artifacts
        artifact_bucket_name = f"{pipeline_name}-artifacts-{self.region_name}"
        self._create_s3_bucket(artifact_bucket_name)

        # 2. Create IAM roles
        codepipeline_role_name = f"{pipeline_name}-CodePipelineRole"
        codebuild_role_name = f"{pipeline_name}-CodeBuildRole"

        codepipeline_role_arn = self._create_iam_role(
            codepipeline_role_name,
            'codepipeline.amazonaws.com',
            'arn:aws:iam::aws:policy/AWSCodePipelineFullAccess'
        )
        # Add S3 permissions for artifact bucket to CodePipeline role
        codepipeline_s3_policy_name = f"{pipeline_name}-CodePipelineS3Policy"
        codepipeline_s3_policy_document = {
            "Version": "2012-10-17",
            "Statement": [
                {
                    "Effect": "Allow",
                    "Action": [
                        "s3:GetObject",
                        "s3:GetObjectVersion",
                        "s3:GetBucketVersioning",
                        "s3:PutObject"
                    ],
                    "Resource": [
                        f"arn:aws:s3:::{artifact_bucket_name}",
                        f"arn:aws:s3:::{artifact_bucket_name}/*"
                    ]
                }
            ]
        }
        try:
            self.iam_client.put_role_policy(
                RoleName=codepipeline_role_name,
                PolicyName=codepipeline_s3_policy_name,
                PolicyDocument=json.dumps(codepipeline_s3_policy_document)
            )
            print(f"Inline S3 policy '{codepipeline_s3_policy_name}' attached to CodePipeline role.")
        except Exception as e:
            print(f"Error attaching S3 policy to CodePipeline role: {e}")
            raise

        codebuild_role_arn = self._create_iam_role(
            codebuild_role_name,
            'codebuild.amazonaws.com',
            'arn:aws:iam::aws:policy/AWSCodeBuildDeveloperAccess'
        )

        # 3. Create CodeBuild project
        build_project_name = f"{pipeline_name}-BuildProject"
        try:
            print(f"Attempting to create CodeBuild project: {build_project_name}")
            self.codebuild_client.create_project(
                name=build_project_name,
                description=f'CodeBuild project for {pipeline_name}',
                source={
                    'type': 'GITHUB',
                    'location': f'https://github.com/{repo_owner}/{repo_name}.git',
                    'buildspec': buildspec_path,
                    'auth': {
                        'type': 'OAUTH',
                        'resource': github_token_secret_arn # Use Secrets Manager ARN
                    },
                    'gitCloneDepth': 1,
                    'reportBuildStatus': True
                },
                artifacts={'type': 'CODEPIPELINE'},
                environment={
                    'type': 'LINUX_CONTAINER',
                    'image': 'aws/codebuild/standard:5.0',
                    'computeType': 'BUILD_GENERAL1_SMALL',
                    'privilegedMode': True
                },
                serviceRole=codebuild_role_arn,
                tags=[
                    {'key': 'PipelineName', 'value': pipeline_name}
                ]
            )
            print(f"CodeBuild project '{build_project_name}' created successfully.")
        except self.codebuild_client.exceptions.ResourceAlreadyExistsException:
            print(f"CodeBuild project '{build_project_name}' already exists. Skipping creation.")
        except Exception as e:
            print(f"Error creating CodeBuild project '{build_project_name}': {e}")
            raise

        # 4. Define CodePipeline stages
        stages = [
            {
                'name': 'Source',
                'actions': [
                    {
                        'name': 'Source',
                        'actionType': {
                            'category': 'Source',
                            'owner': 'ThirdParty',
                            'provider': 'GitHub',
                            'version': '1'
                        },
                        'outputArtifacts': [{'name': 'SourceArtifact'}],
                        'configuration': {
                            'Owner': repo_owner,
                            'Repo': repo_name,
                            'Branch': branch,
                            'OAuthToken': github_token_secret_arn, # Use Secrets Manager ARN
                            'PollForSourceChanges': 'false' # Webhooks are preferred
                        },
                        'runOrder': 1
                    }
                ]
            },
            {
                'name': 'Build',
                'actions': [
                    {
                        'name': 'Build',
                        'actionType': {
                            'category': 'Build',
                            'owner': 'AWS',
                            'provider': 'CodeBuild',
                            'version': '1'
                        },
                        'inputArtifacts': [{'name': 'SourceArtifact'}],
                        'outputArtifacts': [{'name': 'BuildArtifact'}],
                        'configuration': {
                            'ProjectName': build_project_name
                        },
                        'runOrder': 1
                    }
                ]
            }
        ]

        if deploy_type == 'S3':
            if not deploy_target:
                raise ValueError("deploy_target (S3 bucket name) is required for S3 deployment.")
            deploy_action = {
                'name': 'Deploy',
                'actionType': {
                    'category': 'Deploy',
                    'owner': 'AWS',
                    'provider': 'S3',
                    'version': '1'
                },
                'inputArtifacts': [{'name': 'BuildArtifact'}],
                'configuration': {
                    'BucketName': deploy_target,
                    'Extract': 'true' # Extract artifacts to the root of the S3 bucket
                },
                'runOrder': 1
            }
            stages.append({'name': 'Deploy', 'actions': [deploy_action]})
            # Add S3 deploy permissions to CodePipeline role
            codepipeline_s3_deploy_policy_name = f"{pipeline_name}-CodePipelineS3DeployPolicy"
            codepipeline_s3_deploy_policy_document = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Action": [
                            "s3:PutObject",
                            "s3:PutObjectAcl",
                            "s3:GetObject",
                            "s3:GetObjectVersion",
                            "s3:DeleteObject",
                            "s3:ListBucket"
                        ],
                        "Resource": [
                            f"arn:aws:s3:::{deploy_target}",
                            f"arn:aws:s3:::{deploy_target}/*"
                        ]
                    }
                ]
            }
            try:
                self.iam_client.put_role_policy(
                    RoleName=codepipeline_role_name,
                    PolicyName=codepipeline_s3_deploy_policy_name,
                    PolicyDocument=json.dumps(codepipeline_s3_deploy_policy_document)
                )
                print(f"Inline S3 deploy policy '{codepipeline_s3_deploy_policy_name}' attached to CodePipeline role.")
            except Exception as e:
                print(f"Error attaching S3 deploy policy to CodePipeline role: {e}")
                raise

        elif deploy_type == 'ECS':
            if not deploy_target:
                raise ValueError("deploy_target (ECS service name) is required for ECS deployment.")
            # For ECS, you typically need CodeDeploy or direct ECS actions. This is a simplified example.
            # A full implementation would involve creating an ECS task definition, service, and potentially CodeDeploy application/deployment group.
            print("ECS deployment is complex and requires more setup (e.g., CodeDeploy, ECS task/service definitions). This wizard provides a basic placeholder.")
            # Example placeholder for ECS deployment - usually involves CodeDeploy
            deploy_action = {
                'name': 'Deploy',
                'actionType': {
                    'category': 'Deploy',
                    'owner': 'AWS',
                    'provider': 'ECS',
                    'version': '1'
                },
                'inputArtifacts': [{'name': 'BuildArtifact'}],
                'configuration': {
                    'ClusterName': deploy_target.split('/')[0], # Assuming deploy_target is cluster/service
                    'ServiceName': deploy_target.split('/')[1],
                    'FileName': 'imagedefinitions.json' # Artifact from CodeBuild with image details
                },
                'runOrder': 1
            }
            stages.append({'name': 'Deploy', 'actions': [deploy_action]})
            # Add ECS deploy permissions to CodePipeline role
            codepipeline_ecs_policy_name = f"{pipeline_name}-CodePipelineECSPolicy"
            codepipeline_ecs_policy_document = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Action": [
                            "ecs:DescribeServices",
                            "ecs:CreateTaskSet",
                            "ecs:UpdateServicePrimaryTaskSet",
                            "ecs:DeleteTaskSet",
                            "ecs:DescribeTaskSets"
                        ],
                        "Resource": "*" # Refine this to specific ECS resources if possible
                    },
                    {
                        "Effect": "Allow",
                        "Action": [
                            "iam:PassRole"
                        ],
                        "Resource": "*" # Refine this to specific task execution role if possible
                    }
                ]
            }
            try:
                self.iam_client.put_role_policy(
                    RoleName=codepipeline_role_name,
                    PolicyName=codepipeline_ecs_policy_name,
                    PolicyDocument=json.dumps(codepipeline_ecs_policy_document)
                )
                print(f"Inline ECS policy '{codepipeline_ecs_policy_name}' attached to CodePipeline role.")
            except Exception as e:
                print(f"Error attaching ECS policy to CodePipeline role: {e}")
                raise

        elif deploy_type == 'ElasticBeanstalk':
            if not deploy_target:
                raise ValueError("deploy_target (Elastic Beanstalk application name/environment name) is required for Elastic Beanstalk deployment.")
            app_name, env_name = deploy_target.split('/')
            deploy_action = {
                'name': 'Deploy',
                'actionType': {
                    'category': 'Deploy',
                    'owner': 'AWS',
                    'provider': 'ElasticBeanstalk',
                    'version': '1'
                },
                'inputArtifacts': [{'name': 'BuildArtifact'}],
                'configuration': {
                    'ApplicationName': app_name,
                    'EnvironmentName': env_name
                },
                'runOrder': 1
            }
            stages.append({'name': 'Deploy', 'actions': [deploy_action]})
            # Add Elastic Beanstalk deploy permissions to CodePipeline role
            codepipeline_eb_policy_name = f"{pipeline_name}-CodePipelineEBPolicy"
            codepipeline_eb_policy_document = {
                "Version": "2012-10-17",
                "Statement": [
                    {
                        "Effect": "Allow",
                        "Action": [
                            "elasticbeanstalk:*",
                            "s3:GetObject",
                            "s3:PutObject",
                            "s3:ListBucket",
                            "s3:GetBucketLocation"
                        ],
                        "Resource": "*" # Refine this to specific EB resources if possible
                    }
                ]
            }
            try:
                self.iam_client.put_role_policy(
                    RoleName=codepipeline_role_name,
                    PolicyName=codepipeline_eb_policy_name,
                    PolicyDocument=json.dumps(codepipeline_eb_policy_document)
                )
                print(f"Inline Elastic Beanstalk policy '{codepipeline_eb_policy_name}' attached to CodePipeline role.")
            except Exception as e:
                print(f"Error attaching Elastic Beanstalk policy to CodePipeline role: {e}")
                raise

        else:
            print(f"Warning: No deployment stage configured for deploy_type '{deploy_type}'. Pipeline will only build.")

        # 5. Create CodePipeline
        try:
            print(f"Attempting to create CodePipeline: {pipeline_name}")
            self.codepipeline_client.create_pipeline(
                pipeline={
                    'name': pipeline_name,
                    'roleArn': codepipeline_role_arn,
                    'artifactStore': {
                        'type': 'S3',
                        'location': artifact_bucket_name
                    },
                    'stages': stages
                }
            )
            print(f"CodePipeline '{pipeline_name}' created successfully.")
        except self.codepipeline_client.exceptions.PipelineAlreadyExistsException:
            print(f"CodePipeline '{pipeline_name}' already exists. Skipping creation.")
        except Exception as e:
            print(f"Error creating CodePipeline '{pipeline_name}': {e}")
            raise

    def list_pipelines(self):
        """Lists all AWS CodePipelines in the current region."""
        print("Listing CodePipelines...")
        try:
            response = self.codepipeline_client.list_pipelines()
            pipelines = response.get('pipelines', [])
            if pipelines:
                for p in pipelines:
                    print(f"  - {p['name']}")
            else:
                print("No CodePipelines found.")
        except Exception as e:
            print(f"Error listing CodePipelines: {e}")
            raise

    def delete_pipeline(self, pipeline_name):
        """Deletes an AWS CodePipeline and associated resources (CodeBuild project, IAM roles, S3 bucket).

        Args:
            pipeline_name (str): The name of the CodePipeline to delete.
        """
        print(f"Deleting CI/CD pipeline '{pipeline_name}' and associated resources...")
        try:
            # 1. Delete CodePipeline
            print(f"Deleting CodePipeline '{pipeline_name}'...")
            self.codepipeline_client.delete_pipeline(name=pipeline_name)
            print(f"CodePipeline '{pipeline_name}' deleted.")
        except self.codepipeline_client.exceptions.PipelineNotFoundException:
            print(f"CodePipeline '{pipeline_name}' not found. Skipping deletion.")
        except Exception as e:
            print(f"Error deleting CodePipeline '{pipeline_name}': {e}")
            # Continue to try deleting other resources even if pipeline deletion fails

        # 2. Delete CodeBuild project
        build_project_name = f"{pipeline_name}-BuildProject"
        try:
            print(f"Deleting CodeBuild project '{build_project_name}'...")
            self.codebuild_client.delete_project(name=build_project_name)
            print(f"CodeBuild project '{build_project_name}' deleted.")
        except self.codebuild_client.exceptions.ResourceNotFoundException:
            print(f"CodeBuild project '{build_project_name}' not found. Skipping deletion.")
        except Exception as e:
            print(f"Error deleting CodeBuild project '{build_project_name}': {e}")

        # 3. Delete IAM roles and policies
        codepipeline_role_name = f"{pipeline_name}-CodePipelineRole"
        codebuild_role_name = f"{pipeline_name}-CodeBuildRole"
        artifact_bucket_name = f"{pipeline_name}-artifacts-{self.region_name}"

        for role_name in [codepipeline_role_name, codebuild_role_name]:
            try:
                print(f"Attempting to delete IAM role '{role_name}'...")
                # Detach policies first
                attached_policies = self.iam_client.list_attached_role_policies(RoleName=role_name)['AttachedPolicies']
                for policy in attached_policies:
                    print(f"Detaching policy '{policy['PolicyArn']}' from role '{role_name}'")
                    self.iam_client.detach_role_policy(RoleName=role_name, PolicyArn=policy['PolicyArn'])

                # Delete inline policies
                inline_policies = self.iam_client.list_role_policies(RoleName=role_name)['PolicyNames']
                for policy_name in inline_policies:
                    print(f"Deleting inline policy '{policy_name}' from role '{role_name}'")
                    self.iam_client.delete_role_policy(RoleName=role_name, PolicyName=policy_name)

                # Delete the role
                self.iam_client.delete_role(RoleName=role_name)
                print(f"IAM role '{role_name}' deleted.")
            except self.iam_client.exceptions.NoSuchEntityException:
                print(f"IAM role '{role_name}' not found. Skipping deletion.")
            except Exception as e:
                print(f"Error deleting IAM role '{role_name}': {e}")

        # 4. Delete S3 artifact bucket (only if empty)
        try:
            print(f"Attempting to delete S3 bucket '{artifact_bucket_name}'...")
            # Empty the bucket first
            bucket_objects = self.s3_client.list_objects_v2(Bucket=artifact_bucket_name)
            if 'Contents' in bucket_objects:
                objects_to_delete = [{'Key': obj['Key']} for obj in bucket_objects['Contents']]
                self.s3_client.delete_objects(Bucket=artifact_bucket_name, Delete={'Objects': objects_to_delete})
                print(f"Emptied S3 bucket '{artifact_bucket_name}'.")
            self.s3_client.delete_bucket(Bucket=artifact_bucket_name)
            print(f"S3 bucket '{artifact_bucket_name}' deleted.")
        except self.s3_client.exceptions.NoSuchBucket:
            print(f"S3 bucket '{artifact_bucket_name}' not found. Skipping deletion.")
        except Exception as e:
            print(f"Error deleting S3 bucket '{artifact_bucket_name}': {e}")

        print(f"Deletion process for '{pipeline_name}' completed. Please verify resources in AWS console.")

def main():
    parser = argparse.ArgumentParser(description="AWS CI/CD Wizard: Automate CodePipeline and CodeBuild setup.")
    parser.add_argument('--region', default='us-east-1', help="AWS region (default: us-east-1)")

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Create pipeline command
    create_parser = subparsers.add_parser('create-pipeline', help='Create a new CI/CD pipeline.')
    create_parser.add_argument('--name', required=True, help='Name of the CodePipeline.')
    create_parser.add_argument('--repo-owner', required=True, help='GitHub repository owner.')
    create_parser.add_argument('--repo-name', required=True, help='GitHub repository name.')
    create_parser.add_argument('--branch', default='main', help='Repository branch to monitor (default: main).')
    create_parser.add_argument('--github-token-secret-arn', required=True,
                               help='ARN of AWS Secrets Manager secret containing GitHub OAuth token.')
    create_parser.add_argument('--buildspec-path', default='buildspec.yml',
                               help='Path to the buildspec.yml file in the repository (default: buildspec.yml).')
    create_parser.add_argument('--deploy-type', choices=['S3', 'ECS', 'ElasticBeanstalk', 'None'], default='None',
                               help='Deployment type (S3, ECS, ElasticBeanstalk, or None for build-only pipeline).')
    create_parser.add_argument('--deploy-target', help='Deployment target (e.g., S3 bucket name, ECS cluster/service, EB app/env). Required for S3, ECS, ElasticBeanstalk deploy types.')

    # List pipelines command
    list_parser = subparsers.add_parser('list-pipelines', help='List existing CI/CD pipelines.')

    # Delete pipeline command
    delete_parser = subparsers.add_parser('delete-pipeline', help='Delete an existing CI/CD pipeline and associated resources.')
    delete_parser.add_argument('--name', required=True, help='Name of the CodePipeline to delete.')

    args = parser.parse_args()

    wizard = CICDWizard(region_name=args.region)

    try:
        if args.command == 'create-pipeline':
            if args.deploy_type != 'None' and not args.deploy_target:
                parser.error(f"--deploy-target is required for deploy-type '{args.deploy_type}'.")
            wizard.create_pipeline(
                pipeline_name=args.name,
                repo_owner=args.repo_owner,
                repo_name=args.repo_name,
                branch=args.branch,
                github_token_secret_arn=args.github_token_secret_arn,
                buildspec_path=args.buildspec_path,
                deploy_type=args.deploy_type,
                deploy_target=args.deploy_target
            )
        elif args.command == 'list-pipelines':
            wizard.list_pipelines()
        elif args.command == 'delete-pipeline':
            wizard.delete_pipeline(pipeline_name=args.name)
        else:
            parser.print_help()
    except Exception as e:
        print(f"An error occurred: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == '__main__':
    main()

