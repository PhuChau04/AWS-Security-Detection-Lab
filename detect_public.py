import boto3


# Connect to S3 (LocalStack endpoint)
s3 = boto3.client(
    "s3",
    endpoint_url="http://localhost:4566",
    aws_access_key_id="test",
    aws_secret_access_key="test",
    region_name="us-east-1",
)

# Scan through buckets and get each bucket's ACL
for bucket in s3.list_buckets()["Buckets"]:
    acl = s3.get_bucket_acl(Bucket=bucket["Name"])
    # Scan through the list of grants
    for grant in acl["Grants"]:
        # Check if permission is granted to the public (AllUsers) and print the bucket
        if "AllUsers" in grant.get("Grantee", {}).get("URI", ""):
            print(bucket["Name"], " is PUBLIC")
            break
