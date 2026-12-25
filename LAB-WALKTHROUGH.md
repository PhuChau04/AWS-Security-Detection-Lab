# AWS Security Detection Lab: Full Walkthrough

[Back to project README](../README.md)

I built this lab for my Cyber Attack and Defend II course (UTSA, Spring 2026), as a project called "From Network to Cloud": build detection skills on a simulated AWS environment. This walkthrough documents each step with the commands I ran and screenshots of the results. The lab has two milestones: stand up a simulated AWS environment, then break it two ways on purpose, attack it from Kali Linux across the network, and build a detection that catches the problem.

LocalStack runs AWS services such as S3 and IAM inside a Docker container. The AWS CLI commands are the same ones used against real AWS, so the skills carry over directly.

## Lab setup

| Machine | Role | Notes |
|---|---|---|
| Ubuntu Server VM | Hosts the simulated AWS environment | Docker running the `localstack/localstack` image, AWS API exposed on port 4566 (10.45.106.11 on the lab subnet) |
| Kali Linux VM | Attacker / remote tester | AWS CLI pointed at the Ubuntu VM's IP on port 4566 |
| VMware ESXi / vCenter | Hypervisor | Course lab environment, managed through VMware Workstation; both VMs on the same lab subnet |

I configured the AWS CLI with dummy credentials (`aws configure` with `test` / `test` and region `us-east-1`), and every command uses `--endpoint-url` so it talks to LocalStack instead of real AWS. No real AWS account or data was used.

---

## Milestone 1: Building the simulated AWS environment

### Step 1. Run LocalStack in Docker

I installed Docker on the Ubuntu VM and started LocalStack. `docker ps` shows the container as healthy with port 4566 published, and `systemctl status docker` confirms the Docker service is running.

```bash
sudo docker ps
sudo systemctl status docker
```

![Docker and LocalStack running](images/1A.%20Shows%20docker%20and%20localstack%20running.png)

### Step 2. Test S3: create a bucket, upload and download a file

To confirm S3 worked end to end, I created a bucket, uploaded a test file, listed the bucket and downloaded the file back. The screenshot shows the last two steps: `test_1.txt` in the bucket and the downloaded copy's contents.

```bash
aws --endpoint-url=http://localhost:4566 s3 mb s3://my-first-bucket
aws --endpoint-url=http://localhost:4566 s3 cp test_1.txt s3://my-first-bucket
aws --endpoint-url=http://localhost:4566 s3 ls s3://my-first-bucket
aws --endpoint-url=http://localhost:4566 s3 cp s3://my-first-bucket/test_1.txt downloaded_test_1.txt
cat downloaded_test_1.txt
```

![Downloaded test file](images/2B.%20Downloaded%20test%20file.png)

### Step 3. Test IAM: create a user and attach a policy

I created `test_user1` and attached the AWS managed `ReadOnlyAccess` policy, then listed the attached policies to confirm it.

```bash
aws --endpoint-url=http://localhost:4566 iam create-user --user-name test_user1
aws --endpoint-url=http://localhost:4566 iam attach-user-policy \
    --user-name test_user1 \
    --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
aws --endpoint-url=http://localhost:4566 iam list-attached-user-policies --user-name test_user1
```

Two mistakes along the way were useful lessons: running `aws iam` without `--endpoint-url` sent the request to real AWS and failed with `InvalidClientTokenId`, and AWS managed policy ARNs need the double colon (`arn:aws:iam::aws:policy/...`).

![Creating IAM user and attaching policy](images/3B.%20Creating%20IAM%20user%20and%20attaching%20policy.png)

At this point I had a working S3 and IAM environment to break in Milestone 2.

---

## Milestone 2: Exploiting and detecting S3 and IAM misconfigurations

### Step 4. Plant sensitive-looking data in a bucket

I created a bucket called `stored-data` and uploaded two files that stand in for data an attacker would want: `customer_data.csv` and `backup_creds.txt`.

```bash
aws --endpoint-url=http://localhost:4566 s3 mb s3://stored-data
echo "Customer Data" > customer_data.csv
echo "Backup Creds"  > backup_creds.txt
aws --endpoint-url=http://localhost:4566 s3 cp customer_data.csv s3://stored-data
aws --endpoint-url=http://localhost:4566 s3 cp backup_creds.txt  s3://stored-data
```

![Bucket created and data uploaded](images/1B.%20Creation%20of%20bucket%20and%20upload%20of%20vulnerable%20data.png)

### Step 5. Create an over-permissioned "read-only" user

This is the IAM misconfiguration. I created a user named `readonly_user`, but instead of read-only access I attached `IAMFullAccess` and `AmazonS3FullAccess`, then removed `ReadOnlyAccess`. The name says read-only; the permissions let it manage every bucket and every IAM identity, including granting itself more access.

```bash
aws --endpoint-url=http://localhost:4566 iam create-user --user-name readonly_user
aws --endpoint-url=http://localhost:4566 iam attach-user-policy --user-name readonly_user \
    --policy-arn arn:aws:iam::aws:policy/IAMFullAccess
aws --endpoint-url=http://localhost:4566 iam attach-user-policy --user-name readonly_user \
    --policy-arn arn:aws:iam::aws:policy/AmazonS3FullAccess
aws --endpoint-url=http://localhost:4566 iam detach-user-policy --user-name readonly_user \
    --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
aws --endpoint-url=http://localhost:4566 iam list-attached-user-policies --user-name readonly_user
```

![Misconfigured read-only user](images/2B.%20Misconfigured%20ReadOnly%20user.png)

I also created `admin_user` with `AdministratorAccess`, a legitimate full-control account that my instructor could use to drop test "artifacts" into the environment.

![Misconfigured user and admin user](images/3B.%20Creation%20of%20misconfigured%20user%20and%20admin%20user.png)

### Step 6. Read the exposed data from Kali Linux

From the Kali VM I pointed the AWS CLI at the Ubuntu VM (`10.45.106.11:4566`), listed the buckets, listed the contents of `stored-data`, and downloaded `customer_data.csv`.

```bash
aws --endpoint-url=http://10.45.106.11:4566 s3 ls s3://
aws --endpoint-url=http://10.45.106.11:4566 s3 ls s3://stored-data
aws --endpoint-url=http://10.45.106.11:4566 s3 cp s3://stored-data/customer_data.csv downloaded_customer_data.csv
cat downloaded_customer_data.csv
```

A remote machine could enumerate the bucket and pull its contents over the network.

![Read and downloaded file from bucket](images/4B.%20Read%20and%20Downloaded%20File%20from%20bucket.png)

### Step 7. Create a bucket as the "read-only" user

Still on Kali, I configured the CLI as `readonly_user` and created a new bucket, `unauthorized-bucket`. A truly read-only user should not be able to do this. (The first attempt failed only because S3 bucket names must be lowercase.)

```bash
aws configure          # access key: readonly_user
aws --endpoint-url=http://10.45.106.11:4566 s3 mb s3://unauthorized-bucket
aws --endpoint-url=http://10.45.106.11:4566 s3 ls s3://
```

![Unauthorized bucket creation](images/5B.%20Unauthorized%20bucket%20creation.png)

> **Note on LocalStack and IAM.** By default LocalStack does not enforce IAM policies: requests succeed regardless of which policies a user has, and policy enforcement is an opt-in feature ([LocalStack docs](https://docs.localstack.cloud/aws/capabilities/security-testing/iam-policy-enforcement/)). So Steps 6 and 7 show what the misconfigured permissions *would allow* in real AWS, not LocalStack enforcing them. In a real account, `AmazonS3FullAccess` on this user would allow exactly this bucket creation, and a properly scoped `ReadOnlyAccess` user would be denied.

### Step 8. Write a detection script for public buckets

To detect exposed buckets, I wrote [`detect_public.py`](../detect_public.py) with Python and Boto3. It lists every bucket, reads each bucket's ACL, and flags any bucket that grants access to the `AllUsers` group (anyone on the internet).

```python
import boto3

s3 = boto3.client(
    "s3",
    endpoint_url="http://localhost:4566",
    aws_access_key_id="test",
    aws_secret_access_key="test",
    region_name="us-east-1",
)

for bucket in s3.list_buckets()["Buckets"]:
    acl = s3.get_bucket_acl(Bucket=bucket["Name"])
    for grant in acl["Grants"]:
        if "AllUsers" in grant.get("Grantee", {}).get("URI", ""):
            print(bucket["Name"], " is PUBLIC")
            break
```

![Detection code](images/7B.%20Detection%20Code.png)

### Step 9. Validate the detection

Before planting any public buckets, I ran the script once and it printed nothing. Then I created two buckets, `public-test` and `private-test`, made both `public-read`, and ran the script again: it flagged both. I then set `private-test` back to `private` and ran it again: only `public-test` was flagged. The goal for the detection was that it fires when the bad thing exists and stays quiet when it doesn't, and this before/after test confirms both: it catches a public ACL and clears once the ACL is fixed.

```bash
aws --endpoint-url=http://localhost:4566 s3 mb s3://public-test
aws --endpoint-url=http://localhost:4566 s3 mb s3://private-test
aws --endpoint-url=http://localhost:4566 s3api put-bucket-acl --bucket public-test  --acl public-read
aws --endpoint-url=http://localhost:4566 s3api put-bucket-acl --bucket private-test --acl public-read
python3 detect_public.py      # (no output before the test buckets existed)
# ...
python3 detect_public.py      # private-test is PUBLIC / public-test is PUBLIC
aws --endpoint-url=http://localhost:4566 s3api put-bucket-acl --bucket private-test --acl private
python3 detect_public.py      # public-test is PUBLIC
```

![Test of detection method](images/6B.%20Test%20of%20detection%20method.png)

---

## How to fix these misconfigurations in real AWS

- **Least privilege.** Give a read-only user only `ReadOnlyAccess`, or better, a custom policy limited to the buckets it needs. Never attach `IAMFullAccess` to a non-admin user, because it lets them grant themselves anything.
- **Block public access.** Turn on S3 Block Public Access at the account and bucket level, and use bucket policies instead of ACLs (new buckets have ACLs disabled by default).
- **Keep secrets out of S3.** Credentials belong in AWS Secrets Manager or Parameter Store, not in a `backup_creds.txt` file.
- **Detect continuously.** Run a check like `detect_public.py` on a schedule, or use AWS Config rules and IAM Access Analyzer, so a public bucket is caught as soon as it appears.

## What I learned

- **Every command needs the endpoint.** When I left off `--endpoint-url`, the AWS CLI sent the request to real AWS and failed with `InvalidClientTokenId`. In a real environment that kind of slip can mean running commands against the wrong account.
- **Details matter in AWS syntax.** AWS managed policy ARNs use a double colon (`arn:aws:iam::aws:policy/...`), bucket names must be lowercase, and bucket ACL changes use `aws s3api put-bucket-acl`, not `aws s3`.
- **A name is not a permission.** `readonly_user` sounded harmless, but with `AmazonS3FullAccess` and `IAMFullAccess` attached, in real AWS it would be able to manage every bucket and every IAM identity. Auditing means checking the attached policies, not the user name.
- **How public access works in S3.** A bucket ACL is public when it grants access to the `AllUsers` group, and that is exactly what my script looks for.
- **Know your tool's limits.** LocalStack accepts requests without checking IAM policies by default, so it shows what a misconfiguration would allow in AWS, not AWS actually enforcing it.
- **A detection has to be tested both ways.** My script had to fire when a public bucket existed and stay quiet when none did, so I tested it before and after making a bucket public and after fixing it.
