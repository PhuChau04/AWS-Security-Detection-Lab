<h1>From Network to Cloud: AWS Security Detection Lab</h1>
 
 [View the Full Lab Walkthrough](LAB-Walkthrough/LAB-WALKTHROUGH.md) · [Detection Script](detect_public.py)

<h2>Description</h2>
Built a simulated AWS environment using LocalStack and Docker for my "From Network to Cloud" project in my Cyber Attack and Defend II course (UTSA, Spring 2026). I intentionally introduced S3 and IAM misconfigurations, attacked them from Kali Linux across the lab network, and developed a Python/Boto3 detection script that identifies publicly exposed S3 buckets, validated with before-and-after tests.
<br />

<h2>Languages and Utilities Used</h2>

- <b>Python</b>
- <b>Boto3</b>
- <b>AWS CLI</b>
- <b>Docker</b>
- <b>LocalStack</b>

<h2>Environments Used</h2>

- <b>Ubuntu Server</b>
- <b>Kali Linux</b>
- <b>VMware ESXi (vCenter)</b>

<h2>Key Skills Demonstrated</h2>

- <b>AWS CLI</b>
- <b>S3 Security</b>
- <b>IAM Permissions</b>
- <b>LocalStack</b>
- <b>Docker</b>
- <b>Boto3</b>
- <b>Python Scripting</b>
- <b>Cloud Misconfiguration Testing</b>
- <b>Security Detection</b>

<h2>Key Takeaways</h2>

- <b>Gained hands-on experience configuring and managing simulated AWS services using LocalStack and AWS CLI.</b>
- <b>Demonstrated how S3 and IAM misconfigurations can expose data and provide users with excessive permissions.</b>
- <b>Used Kali Linux to test and validate cloud security weaknesses from a remote system.</b>
- <b>Developed a Python/Boto3 detection script to identify publicly accessible S3 buckets.</b>
- <b>Practiced the full security workflow of building, misconfiguring, exploiting, detecting, and validating a cloud environment.</b>

<h2>Milestone 1 - Building the Simulated AWS Environment</h2>
The first milestone focused on creating a simulated AWS environment using LocalStack running inside Docker on an Ubuntu VM. LocalStack provided locally hosted AWS services that could be accessed using the standard AWS CLI through port 4566.

After verifying that the LocalStack container was running successfully, I configured the AWS CLI to communicate with the local environment. I then tested S3 functionality by creating a bucket, uploading and downloading a test file, and verifying its contents.

Finally, I created an IAM user and attached a ReadOnlyAccess policy to verify IAM functionality. This established the working cloud environment that would later be intentionally misconfigured and tested from Kali Linux.

<h2>Milestone 2 — Exploiting and Detecting S3 & IAM Misconfigurations</h2>
The second milestone focused on intentionally introducing security weaknesses into the simulated AWS environment and testing whether they could be exploited and detected. I filled a bucket with sensitive-looking files (`customer_data.csv`, `backup_creds.txt`) and created a "read-only" IAM user that actually had `AmazonS3FullAccess` and `IAMFullAccess`. From Kali Linux, I listed and downloaded the bucket's data over the network and used the read-only user's profile to create a new bucket. Then I wrote [`detect_public.py`](detect_public.py), which flags any bucket whose ACL grants access to everyone, and confirmed it flags public buckets and stays quiet once they are fixed.

<b>Note:</b> LocalStack does not enforce IAM policies by default, so the Kali tests show what these misconfigurations would allow in real AWS rather than AWS enforcing them. The [full walkthrough](LAB-Walkthrough/LAB-WALKTHROUGH.md) covers this, how to fix each issue, and what I learned.

