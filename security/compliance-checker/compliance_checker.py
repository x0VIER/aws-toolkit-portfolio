
import argparse
import logging
import sys
import boto3
from botocore.exceptions import ClientError

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def setup_cli():
    """Set up the command-line interface using argparse."""
    parser = argparse.ArgumentParser(
        description="AWS Compliance Checker: Scans AWS environments against multiple compliance frameworks."
    )
    parser.add_argument(
        '--framework', 
        nargs='+', 
        choices=['cis', 'pci-dss', 'hipaa'], 
        required=True, 
        help='Specify one or more compliance frameworks to check (e.g., cis pci-dss).'
    )
    parser.add_argument(
        '--region', 
        default=None, 
        help='Specify the AWS region to scan. If not provided, all available regions will be scanned.'
    )
    parser.add_argument(
        '--output-format', 
        choices=['json', 'csv', 'text'], 
        default='text', 
        help='Specify the output format for the compliance report.'
    )
    parser.add_argument(
        '--output-file', 
        default=None, 
        help='Specify a file to write the report to. If not provided, report is printed to stdout.'
    )
    return parser

def get_available_regions():
    """Fetches all available AWS regions that support EC2.

    Returns:
        list: A list of region names (e.g., ['us-east-1', 'us-west-2']).
    """
    try:
        ec2 = boto3.client("ec2", region_name="us-east-1")  # Use a default region to query all regions
        response = ec2.describe_regions()
        regions = [region["RegionName"] for region in response["Regions"]]
        logger.debug(f"Discovered regions: {regions}")
        return regions
    except ClientError as e:
        logger.error(f"Error fetching AWS regions: {e}")
        sys.exit(1)


def check_cis_compliance(region):
    """Simulates CIS compliance checks for a given region.

    Args:
        region (str): The AWS region to check.

    Returns:
        list: A list of simulated CIS compliance findings.
    """
    logger.info(f"[CIS] Performing checks in {region}...")
    # In a real scenario, this would involve Boto3 calls to check various AWS resources
    # against CIS benchmarks.
    # Example: Check for S3 bucket public access, IAM password policies, etc.
    findings = [
        {"framework": "CIS", "region": region, "resource": "S3 Bucket A", "status": "Non-Compliant", "details": "Public access enabled", "remediation": "Disable public access"},
        {"framework": "CIS", "region": region, "resource": "IAM User X", "status": "Compliant", "details": "MFA enabled", "remediation": "N/A"},
    ]
    return findings

def check_pci_dss_compliance(region):
    """Simulates PCI-DSS compliance checks for a given region.

    Args:
        region (str): The AWS region to check.

    Returns:
        list: A list of simulated PCI-DSS compliance findings.
    """
    logger.info(f"[PCI-DSS] Performing checks in {region}...")
    # In a real scenario, this would involve Boto3 calls to check various AWS resources
    # against PCI-DSS requirements.
    findings = [
        {"framework": "PCI-DSS", "region": region, "resource": "EC2 Instance Y", "status": "Non-Compliant", "details": "Unencrypted EBS volume", "remediation": "Encrypt EBS volume"},
        {"framework": "PCI-DSS", "region": region, "resource": "VPC Flow Logs", "status": "Compliant", "details": "Enabled", "remediation": "N/A"},
    ]
    return findings

def check_hipaa_compliance(region):
    """Simulates HIPAA compliance checks for a given region.

    Args:
        region (str): The AWS region to check.

    Returns:
        list: A list of simulated HIPAA compliance findings.
    """
    logger.info(f"[HIPAA] Performing checks in {region}...")
    # In a real scenario, this would involve Boto3 calls to check various AWS resources
    # against HIPAA regulations.
    findings = [
        {"framework": "HIPAA", "region": region, "resource": "RDS Instance Z", "status": "Non-Compliant", "details": "No encryption at rest", "remediation": "Enable RDS encryption"},
        {"framework": "HIPAA", "region": region, "resource": "CloudTrail", "status": "Compliant", "details": "Logging enabled", "remediation": "N/A"},
    ]
    return findings

def generate_report(findings, output_format):
    """Generates a compliance report based on findings and desired output format.

    Args:
        findings (list): A list of compliance findings.
        output_format (str): The desired output format (json, csv, text).

    Returns:
        str: The formatted compliance report.
    """
    logger.info(f"Generating report in {output_format} format...")
    if output_format == "json":
        import json
        return json.dumps(findings, indent=4)
    elif output_format == "csv":
        import csv
        from io import StringIO
        if not findings:
            return "No findings to report."
        output = StringIO()
        fieldnames = findings[0].keys()
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(findings)
        return output.getvalue()
    else:  # text format
        report_lines = ["AWS Compliance Report\n", "=" * 30]
        if not findings:
            report_lines.append("No compliance findings.")
        else:
            for finding in findings:
                report_lines.append(f"\nFramework: {finding["framework"]}")
                report_lines.append(f"Region: {finding["region"]}")
                report_lines.append(f"Resource: {finding["resource"]}")
                report_lines.append(f"Status: {finding["status"]}")
                report_lines.append(f"Details: {finding["details"]}")
                report_lines.append(f"Remediation: {finding["remediation"]}")
                report_lines.append("-" * 20)
        return "\n".join(report_lines)

def main():
    """Main function to orchestrate the compliance checks."""
    parser = setup_cli()
    args = parser.parse_args()

    logger.info(f"Starting AWS Compliance Checker for frameworks: {', '.join(args.framework)}")
    if args.region:
        regions_to_scan = [args.region]
        logger.info(f"Scanning in specified region: {args.region}")
    else:
        regions_to_scan = get_available_regions()
        logger.info(f"Scanning across all available regions: {', '.join(regions_to_scan)}")


    all_results = []
    for region in regions_to_scan:
        logger.info(f"Scanning region: {region}")
        for framework in args.framework:
            logger.info(f"Executing {framework.upper()} compliance checks in {region}...")
            if framework == 'cis':
                all_results.extend(check_cis_compliance(region))
            elif framework == 'pci-dss':
                all_results.extend(check_pci_dss_compliance(region))
            elif framework == 'hipaa':
                all_results.extend(check_hipaa_compliance(region))

    report_content = generate_report(all_results, args.output_format)


    if args.output_file:
        try:
            with open(args.output_file, 'w') as f:
                f.write(report_content)
            logger.info(f"Report successfully written to {args.output_file}")
        except IOError as e:
            logger.error(f"Error writing report to file {args.output_file}: {e}")
            sys.exit(1)
    else:
        print(report_content)

    logger.info("Compliance check completed.")

if __name__ == '__main__':
    main()

