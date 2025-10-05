
import boto3
import argparse
import json
from datetime import datetime, timedelta

class PipelineOptimizer:
    """
    A tool to analyze AWS CodePipeline pipelines, identify bottlenecks,
    suggest parallelization opportunities, and reduce build times.
    """

    def __init__(self, region_name=None):
        """
        Initializes the PipelineOptimizer with an optional AWS region.

        Args:
            region_name (str, optional): The AWS region to operate in. Defaults to None,
                                         which means boto3 will use the configured default region.
        """
        self.codepipeline_client = boto3.client(
            'codepipeline',
            region_name=region_name
        )

    def list_all_pipelines(self):
        """
        Lists all AWS CodePipelines in the configured region.

        Returns:
            list: A list of pipeline names.
        """
        pipeline_names = []
        try:
            paginator = self.codepipeline_client.get_paginator('list_pipelines')
            for page in paginator.paginate():
                for pipeline in page.get('pipelines', []):
                    pipeline_names.append(pipeline['name'])
        except Exception as e:
            print(f"Error listing pipelines: {e}")
        return pipeline_names

    def get_pipeline_details(self, pipeline_name):
        """
        Retrieves the detailed structure of a specific CodePipeline.

        Args:
            pipeline_name (str): The name of the pipeline.

        Returns:
            dict: The pipeline structure details, or an empty dict if an error occurs.
        """
        try:
            response = self.codepipeline_client.get_pipeline(name=pipeline_name)
            return response.get('pipeline', {})
        except self.codepipeline_client.exceptions.PipelineNotFoundException:
            print(f"Error: Pipeline '{pipeline_name}' not found.")
            return {}
        except Exception as e:
            print(f"Error getting pipeline details for {pipeline_name}: {e}")
            return {}

    def get_pipeline_executions(self, pipeline_name, max_results=10):
        """
        Retrieves recent execution details for a specific CodePipeline.

        Args:
            pipeline_name (str): The name of the pipeline.
            max_results (int): The maximum number of executions to retrieve.

        Returns:
            list: A list of pipeline execution summaries, or an empty list if an error occurs.
        """
        try:
            response = self.codepipeline_client.list_pipeline_executions(
                pipelineName=pipeline_name,
                maxResults=max_results
            )
            return response.get('pipelineExecutionSummaries', [])
        except self.codepipeline_client.exceptions.PipelineNotFoundException:
            print(f"Error: Pipeline '{pipeline_name}' not found when listing executions.")
            return []
        except Exception as e:
            print(f"Error getting pipeline executions for {pipeline_name}: {e}")
            return []

    def get_pipeline_execution_details(self, pipeline_name, execution_id):
        """
        Retrieves detailed information about a specific pipeline execution.
        This is crucial for getting start and end times for stages and actions.

        Args:
            pipeline_name (str): The name of the pipeline.
            execution_id (str): The ID of the pipeline execution.

        Returns:
            dict: Detailed execution information, or an empty dict if an error occurs.
        """
        try:
            response = self.codepipeline_client.get_pipeline_execution(
                pipelineName=pipeline_name,
                pipelineExecutionId=execution_id
            )
            return response.get('pipelineExecution', {})
        except self.codepipeline_client.exceptions.PipelineExecutionNotFoundException:
            print(f"Error: Pipeline execution '{execution_id}' not found for pipeline '{pipeline_name}'.")
            return {}
        except Exception as e:
            print(f"Error getting details for execution {execution_id} of {pipeline_name}: {e}")
            return {}

    def identify_bottlenecks(self, pipeline_name, num_executions=5):
        """
        Identifies bottlenecks in a pipeline by analyzing recent executions.
        Calculates average durations for stages and actions across multiple executions.

        Args:
            pipeline_name (str): The name of the pipeline.
            num_executions (int): Number of recent executions to analyze.

        Returns:
            dict: Bottleneck analysis results including average stage/action durations
                  and top slowest actions.
        """
        print(f"Analyzing bottlenecks for pipeline: {pipeline_name}")
        executions_summaries = self.get_pipeline_executions(pipeline_name, max_results=num_executions)
        if not executions_summaries:
            print(f"No recent executions found for {pipeline_name} to analyze.")
            return {}

        all_stage_durations = {}
        all_action_durations = {}

        for exec_summary in executions_summaries:
            execution_id = exec_summary['pipelineExecutionId']
            print(f"  Processing execution: {execution_id}")
            execution_details = self.get_pipeline_execution_details(pipeline_name, execution_id)

            if not execution_details or 'stageStates' not in execution_details:
                print(f"    Could not retrieve detailed stage states for execution {execution_id}.")
                continue

            for stage_state in execution_details['stageStates']:
                stage_name = stage_state['stageName']
                if 'latestExecution' in stage_state and \
                   'startTime' in stage_state['latestExecution'] and \
                   'endTime' in stage_state['latestExecution']:
                    start_time = stage_state['latestExecution']['startTime']
                    end_time = stage_state['latestExecution']['endTime']
                    duration = (end_time - start_time).total_seconds()
                    all_stage_durations.setdefault(stage_name, []).append(duration)

                for action_state in stage_state.get('actionStates', []):
                    action_name = action_state['actionName']
                    if 'latestExecution' in action_state and \
                       'startTime' in action_state['latestExecution'] and \
                       'endTime' in action_state['latestExecution']:
                        start_time = action_state['latestExecution']['startTime']
                        end_time = action_state['latestExecution']['endTime']
                        duration = (end_time - start_time).total_seconds()
                        all_action_durations.setdefault(action_name, []).append(duration)

        avg_stage_durations = {s: sum(d)/len(d) for s, d in all_stage_durations.items() if d}
        avg_action_durations = {a: sum(d)/len(d) for a, d in all_action_durations.items() if d}

        bottlenecks = sorted(avg_action_durations.items(), key=lambda item: item[1], reverse=True)

        return {
            'averageStageDurations': avg_stage_durations,
            'averageActionDurations': avg_action_durations,
            'topBottlenecks': bottlenecks[:5] # Top 5 slowest actions
        }

    def suggest_parallelization(self, pipeline_name):
        """
        Suggests opportunities for parallelizing actions within stages.
        Identifies stages where multiple actions are defined, indicating potential for parallel execution.
        Note: This is a heuristic. True parallelization depends on action dependencies.

        Args:
            pipeline_name (str): The name of the pipeline.

        Returns:
            list: A list of dictionaries, each describing a stage with potential parallel actions.
        """
        pipeline_details = self.get_pipeline_details(pipeline_name)
        suggestions = []

        for stage in pipeline_details.get('stages', []):
            stage_name = stage['name']
            actions = stage.get('actions', [])

            # If a stage has more than one action, they might be parallelizable
            # assuming no strict sequential dependencies are enforced by CodePipeline itself
            # or external configurations.
            if len(actions) > 1:
                suggestions.append({
                    'stage': stage_name,
                    'potentialParallelActions': [action['name'] for action in actions],
                    'note': 'Consider if these actions can run in parallel without dependencies.'
                })
        return suggestions

    def reduce_build_times_suggestions(self, bottleneck_analysis):
        """
        Provides general suggestions to reduce build times based on bottleneck analysis.

        Args:
            bottleneck_analysis (dict): Results from identify_bottlenecks.

        Returns:
            list: A list of strings, each being a suggestion.
        """
        suggestions = []
        if bottleneck_analysis and bottleneck_analysis.get('topBottlenecks'):
            suggestions.append("Focus on optimizing the following actions, as they are identified as top bottlenecks:")
            for action, duration in bottleneck_analysis['topBottlenecks']:
                suggestions.append(f"- Action '{action}' with average duration of {duration:.2f} seconds.")
            suggestions.append("  Consider:")
            suggestions.append("    - Optimizing the underlying build/test scripts.")
            suggestions.append("    - Using more powerful build environments (e.g., larger CodeBuild instances).")
            suggestions.append("    - Splitting large tasks into smaller, independent actions.")
        else:
            suggestions.append("No significant bottlenecks identified or insufficient data for analysis from recent executions.")

        suggestions.append("\nGeneral recommendations for CI/CD pipeline optimization:")
        suggestions.append("- Ensure CodeBuild projects use appropriate compute types (e.g., `BUILD_GENERAL1_LARGE` for demanding tasks).")
        suggestions.append("- Utilize caching in CodeBuild to speed up dependencies installation.")
        suggestions.append("- Break down monolithic build/test steps into smaller, independent actions.")
        suggestions.append("- Review artifact sizes and consider optimizing them (e.g., exclude unnecessary files).")
        suggestions.append("- Implement parallel execution for independent tasks within a stage where possible (e.g., parallel test suites).")
        suggestions.append("- Leverage AWS CodeBuild's batch builds feature for parallel execution of multiple builds.")
        suggestions.append("- Optimize Docker image builds (e.g., multi-stage builds, smaller base images).")

        return suggestions

def main():
    parser = argparse.ArgumentParser(
        description="AWS CodePipeline Optimizer: Analyze CI/CD pipelines for bottlenecks and suggest improvements."
    )
    parser.add_argument(
        '--region', 
        type=str, 
        default='us-east-1', 
        help='AWS region (e.g., us-east-1). Defaults to environment configuration if not specified.'
    )
    parser.add_argument(
        '--pipeline-name', 
        type=str, 
        help='Specific pipeline name to analyze. If not provided, all pipelines will be listed.'
    )
    parser.add_argument(
        '--num-executions', 
        type=int, 
        default=5, 
        help='Number of recent executions to analyze for bottlenecks. Defaults to 5.'
    )

    args = parser.parse_args()

    optimizer = PipelineOptimizer(region_name=args.region)

    if args.pipeline_name:
        print(f"\n--- Analyzing Pipeline: {args.pipeline_name} ---")
        pipeline_details = optimizer.get_pipeline_details(args.pipeline_name)
        if not pipeline_details:
            # Error message already printed by get_pipeline_details
            return

        print("\n[1] Bottleneck Analysis:")
        bottlenecks = optimizer.identify_bottlenecks(args.pipeline_name, args.num_executions)
        if bottlenecks:
            print(json.dumps(bottlenecks, indent=2))
        else:
            print("No bottleneck data available for analysis.")

        print("\n[2] Parallelization Opportunities:")
        parallel_suggestions = optimizer.suggest_parallelization(args.pipeline_name)
        if parallel_suggestions:
            print(json.dumps(parallel_suggestions, indent=2))
        else:
            print("No obvious parallelization opportunities found within stages (or pipeline has only single-action stages).")

        print("\n[3] Build Time Reduction Suggestions:")
        reduction_suggestions = optimizer.reduce_build_times_suggestions(bottlenecks)
        for suggestion in reduction_suggestions:
            print(suggestion)

    else:
        print("\n--- Listing All Pipelines ---")
        pipelines = optimizer.list_all_pipelines()
        if pipelines:
            print("Found the following pipelines:")
            for p_name in pipelines:
                print(f"- {p_name}")
            print("\nTo analyze a specific pipeline, use the '--pipeline-name' argument.")
        else:
            print("No CodePipelines found in this region or an error occurred.")

if __name__ == '__main__':
    main()

