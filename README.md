# AWS Automation Script

This Python script automates the deployment and configuration of AWS resources for a small cloud-based web application. It provisions an **EC2 instance** with a preinstalled Apache web server, creates an **S3 bucket** configured as a public static website, uploads content including an image and HTML page, and sets up **CloudWatch monitoring** for CPU utilization. The script also handles AMI creation for backup, writes generated URLs to a file for quick access, and securely transfers and executes a remote monitoring script on the EC2 instance. Built with **Boto3** and standard Python libraries, it provides a repeatable, end-to-end setup workflow for testing and demonstration purposes.

---

## Features

- **EC2 Instance Provisioning**
  - Launches an EC2 instance in a specified availability zone.
  - Installs and configures Apache HTTP server.
  - Displays instance metadata (ID, Availability Zone, Local IP) on the hosted web page.

- **S3 Static Website Hosting**
  - Creates an S3 bucket with a unique, randomized name.
  - Configures public access and bucket policy for static content.
  - Uploads an image and a custom HTML index page.

- **Automation & Backup**
  - Automatically creates an Amazon Machine Image (AMI) of the instance.
  - Saves generated EC2 and S3 website URLs to a text file.

- **Remote Script Execution**
  - Securely transfers and executes a custom monitoring script (`monitoring.sh`) on the EC2 instance.

- **CloudWatch Monitoring**
  - Sets up a CloudWatch alarm to track CPU utilization and trigger on high usage.

---

## Requirements

- **Python 3.6+**
- **AWS Account** with appropriate permissions for EC2, S3, and CloudWatch.
- AWS credentials configured locally (via `~/.aws/credentials` or environment variables).
- Installed Python dependencies:
  ```bash
  pip install boto3
