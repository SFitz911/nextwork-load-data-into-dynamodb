"""Assertions run against the mocked AWS account after `terraform apply` (see local-test.sh)."""
import json
import os

import boto3

EP = os.environ.get("AWS_ENDPOINT_URL")  # unset = real AWS
OUT = {k: v["value"] for k, v in json.load(open(os.environ["TF_OUTPUTS"])).items()}
ec2 = boto3.client("ec2", endpoint_url=EP)
s3 = boto3.client("s3", endpoint_url=EP)
iam = boto3.client("iam", endpoint_url=EP)
PASSED = []


def check(name, cond, detail=""):
    if not cond:
        raise SystemExit(f"FAIL: {name} {detail}")
    PASSED.append(name)
    print(f"PASS: {name}" + (f" ({detail})" if detail else ""))

ddb = boto3.client("dynamodb", endpoint_url=EP)
from load_data import load_all
counts = load_all()
check("batch-write loaded all 4 tables", counts == {"ContentCatalog": 5, "Forum": 2, "Post": 3, "Comment": 3}, str(counts))
for t, n in counts.items():
    check(f"{t} scan returns {n} items", ddb.scan(TableName=t, Select="COUNT")["Count"] == n)
# Edit an item (the guide edits attributes in the console) and read it back
ddb.update_item(TableName="ContentCatalog", Key={"Id": {"N": "202"}}, UpdateExpression="SET Published = :p, Difficulty = :d",
                ExpressionAttributeValues={":p": {"BOOL": True}, ":d": {"S": "Easy peasy"}})
it = ddb.get_item(TableName="ContentCatalog", Key={"Id": {"N": "202"}})["Item"]
check("item edit persisted (flexible schema: new attribute added)", it["Published"]["BOOL"] and it["Difficulty"]["S"] == "Easy peasy")

print(f"ALL {len(PASSED)} CHECKS PASSED")
