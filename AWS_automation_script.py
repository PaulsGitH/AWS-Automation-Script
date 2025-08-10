#!/usr/bin/env python3

import boto3
import subprocess
import random
import string
import sys
import logging
import datetime

# Set up logging for tracking execution and errors
logging.basicConfig(
    filename="acs_ass1.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logging.info("Starting Automated Cloud Assignment 1 Script")

# Generates a random bucket name
random_chars = ''.join(random.choices(string.ascii_lowercase + string.digits, k=6))
BUCKET_NAME = f"{random_chars}-name"
IMAGE_URL = "https://setuacsresources.s3-eu-west-1.amazonaws.com/image.jpeg"
IMAGE_FILE = "image.jpeg"
INDEX_FILE = "index.html"
AMI_NAME = f"PD-{datetime.datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}"
AVAILABILITY_ZONE = "us-east-1a"
INSTANCE_TYPE = "t2.nano"
KEY_NAME = "xxxxxx"
SECURITY_GROUP_ID = "xxxxxxxxxxx"

# Initialize AWS clients
ec2 = boto3.resource("ec2")
s3 = boto3.client("s3")
cloudwatch = boto3.client("cloudwatch")

# 1. Creates an EC2 instance with a web server
try:
    logging.info("Creating EC2 instance...")
    instance = ec2.create_instances(
        ImageId='ami-05b10e08d247fb927',
        InstanceType=INSTANCE_TYPE,
        KeyName=KEY_NAME,
        SecurityGroups=[SECURITY_GROUP_ID],
        MinCount=1,
        MaxCount=1,
        Placement={'AvailabilityZone': AVAILABILITY_ZONE},
        UserData="""#!/bin/bash
yum update -y
yum install -y httpd
systemctl start httpd
systemctl enable httpd
TOKEN=`curl -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 21600"`
echo '<html>' > /var/www/html/index.html
echo 'Instance ID: ' >> /var/www/html/index.html
curl -H "X-aws-ec2-metadata-token: $TOKEN" -s http://169.254.169.254/latest/meta-data/instance-id >> /var/www/html/index.html
echo '<br>Availability Zone: ' >> /var/www/html/index.html
curl -H "X-aws-ec2-metadata-token: $TOKEN" -s http://169.254.169.254/latest/meta-data/placement/availability-zone >> /var/www/html/index.html
echo '<br>Local IPv4: ' >> /var/www/html/index.html
curl -H "X-aws-ec2-metadata-token: $TOKEN" -s http://169.254.169.254/latest/meta-data/local-ipv4 >> /var/www/html/index.html
""",
        TagSpecifications=[
            {
                'ResourceType': 'instance',
                'Tags': [{'Key': 'Name', 'Value': 'Assignment1Instance'}]
            }
        ]
    )[0]

    logging.info("Waiting for instance to start...")
    instance.wait_until_running()  # Boto3 Waiter: https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/ec2/instance/wait_until_running.html
    instance.reload()
    INSTANCE_ID = instance.id
    INSTANCE_IP = instance.public_ip_address
    logging.info(f"EC2 Instance launched: {INSTANCE_ID} with IP {INSTANCE_IP}")

except Exception as e:
    logging.error(f"Error creating EC2 instance: {e}")
    sys.exit(1)

# 2. Create an AMI of the instance
try:
    logging.info("Creating AMI of instance...")
    ami_id = instance.create_image(Name=AMI_NAME)
    logging.info(f"Created AMI: {ami_id}")
except Exception as e:
    logging.error(f"Error creating AMI: {e}")

# 3. Create an S3 bucket
try:
    logging.info("Creating S3 bucket...")
    s3.create_bucket(Bucket=BUCKET_NAME)
    s3.delete_public_access_block(Bucket=BUCKET_NAME)   # Boto3 delete_public_access_block(): https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3/client/delete_public_access_block.html
    logging.info("S3 bucket created successfully")

# To allow bucket to make image in bucket public as standard settings require manually setting up bucket item visibility.
# put_bucket_policy usage: https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3.html#S3.Client.put_bucket_policy
    import json
    policy = {
      "Version": "2012-10-17",
      "Statement": [
        {
          "Sid": "PublicReadGetObject",
          "Effect": "Allow",
          "Principal": "*",
          "Action": "s3:GetObject",
          "Resource": f"arn:aws:s3:::{BUCKET_NAME}/*"
        }
      ]
    }
    s3.put_bucket_policy(Bucket=BUCKET_NAME, Policy=json.dumps(policy))

except Exception as e:
    logging.error(f"Error creating S3 bucket: {e}")
    sys.exit(1)

# 4. Download an image and upload it to S3
try:
    logging.info("Downloading and uploading image to S3...")
    # subprocess.run() usage: https://docs.python.org/3/library/subprocess.html#subprocess.run
    subprocess.run(["curl", "-O", IMAGE_URL], check=True)
    s3.upload_file(
        IMAGE_FILE,
        BUCKET_NAME,
        IMAGE_FILE,
        ExtraArgs= {"ContentType": "image/jpeg"}
    )
except Exception as e:
    logging.error(f"Error handling image: {e}")
    sys.exit(1)

# 5. Configure S3 static website
website_url = f"http://{BUCKET_NAME}.s3-website-us-east-1.amazonaws.com"
html_content = """<!DOCTYPE html>
<html>
<head><title>S3 Static Website</title></head>
<body>
    <h1>Image Hosted on S3</h1>
    <img src='image.jpeg' alt='S3 Image'>
</body>
</html>
"""
try:
    with open(INDEX_FILE, "w") as file:
        file.write(html_content)

    s3.upload_file(
        INDEX_FILE,
        BUCKET_NAME,
        INDEX_FILE,
        ExtraArgs={"ContentType": "text/html"}
    )
    website_configuration = {
        'IndexDocument': {'Suffix': 'index.html'},
        'ErrorDocument': {'Key': 'index.html'},
    }
    # put_bucket_website usage: https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/s3.html#S3.Client.put_bucket_website
    s3.put_bucket_website(Bucket=BUCKET_NAME, WebsiteConfiguration=website_configuration)

except Exception as e:
    logging.error(f"Error setting up S3 website: {e}")
    sys.exit(1)

# 6. Write the EC2 & S3 website URLs to file
urls = f"EC2 Website: http://{INSTANCE_IP}\nS3 Website: {website_url}"
try:
    with open("pdolan-websites.txt", "w") as file:
        file.write(urls)
    print("Website saved to pdolan-websites.txt")
except Exception as e:
    logging.error(f"Error writing URLs to file: {e}")

# 7. Transfer and execute monitoring script on the instance
try:
    # subprocess.run() usage (SCP + SSH): https://docs.python.org/3/library/subprocess.html#subprocess.run
    subprocess.run(
        ["scp", "-o", "StrictHostKeyChecking=no", "-i", "paulskey2.pem", "monitoring.sh",
         f"ec2-user@{INSTANCE_IP}:~/"],
        check=True
    )
    subprocess.run(
        ["ssh", "-o", "StrictHostKeyChecking=no", "-i", "paulskey2.pem",
         f"ec2-user@{INSTANCE_IP}", "chmod 700 monitoring.sh && ./monitoring.sh"],
        check=True
    )
    print("Monitoring script executed.")
except Exception as e:
    logging.error(f"Error executing monitoring script: {e}")

# 8. Set up CloudWatch monitoring for CPU utilization
try:
    logging.info("Setting up CloudWatch monitoring...")
    metric_data = {
        'MetricName': 'CPUUtilization',
        'Namespace': 'AWS/EC2',
        'Dimensions': [{'Name': 'InstanceId', 'Value': INSTANCE_ID}],
        'Statistic': 'Average',
        'Period': 300,
        'EvaluationPeriods': 1,
        'Threshold': 80.0,
        'ComparisonOperator': 'GreaterThanOrEqualToThreshold',
        'AlarmActions': [],
    }
    # put_metric_alarm usage: https://boto3.amazonaws.com/v1/documentation/api/latest/reference/services/cloudwatch/client/put_metric_alarm.html
    cloudwatch.put_metric_alarm(
        AlarmName=f"HighCPU-{INSTANCE_ID}",
        **metric_data
    )
    logging.info(f"CloudWatch alarm for high CPU usage set on instance {INSTANCE_ID}")
except Exception as e:
    logging.error(f"Error setting up CloudWatch monitoring: {e}")