import boto3
import time
import sys
import os
from botocore.exceptions import ClientError

# Add project root to path so encryption_utils can be imported
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from encryption_utils import get_tenant_encryption_metadata

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
client = boto3.client('dynamodb', region_name='us-east-1')
sts = boto3.client('sts', region_name='us-east-1')

TABLE_NAME = 'cg_encryption_metadata'

def run_e2_execution():
    account_id = sts.get_caller_identity()['Account']
    print("======================================================================")
    print(f"  MODULE E.2 -- CG_ENCRYPTION_METADATA TABLE IN ACCOUNT {account_id}")
    print("======================================================================\n")
    
    print("[Step 1] Checking/Creating DynamoDB table cg_encryption_metadata...")
    try:
        table_desc = client.describe_table(TableName=TABLE_NAME)['Table']
        print(f"Table {TABLE_NAME} already exists. Status: {table_desc['TableStatus']}\n")
    except ClientError as e:
        if e.response['Error']['Code'] == 'ResourceNotFoundException':
            print(f"Creating table {TABLE_NAME} (PAY_PER_REQUEST - $0.00 idle cost)...")
            client.create_table(
                TableName=TABLE_NAME,
                KeySchema=[{'AttributeName': 'tenantId', 'KeyType': 'HASH'}],
                AttributeDefinitions=[{'AttributeName': 'tenantId', 'AttributeType': 'S'}],
                BillingMode='PAY_PER_REQUEST'
            )
            print("Waiting for table to become ACTIVE...")
            waiter = client.get_waiter('table_exists')
            waiter.wait(TableName=TABLE_NAME)
            print(f"Table {TABLE_NAME} created and ACTIVE!\n")
        else:
            raise e
            
    table = dynamodb.Table(TABLE_NAME)
    
    # Step 2: Seed default managed records
    print("[Step 2] Seeding managed encryption metadata for tenants...")
    tenants = ['tenant-default-org', 'tenant-A-test-iso', 'tenant-B-test-iso']
    kms_arn = f"arn:aws:kms:us-east-1:{account_id}:alias/cloudguardian-data-key"
    
    for tid in tenants:
        table.put_item(Item={
            'tenantId': tid,
            'mode': 'MANAGED',
            'kmsKeyArn': kms_arn,
            'rotationEnabled': True,
            'lastRotatedAt': '2026-08-04T00:00:00Z',
            'enterpriseKeyPolicyStatus': 'DEFERRED_E3'
        })
        print(f"  Seeded encryption metadata for tenantId='{tid}' -> mode: MANAGED")
    print("All tenant records seeded successfully.\n")
    
    # Step 3: Verify schema and retrieval via get_tenant_encryption_metadata
    print("[Step 3] Verifying retrieval and schema forward-compatibility...")
    for tid in tenants:
        meta = get_tenant_encryption_metadata(tid)
        assert meta['tenantId'] == tid, f"tenantId mismatch for {tid}"
        assert meta['mode'] == 'MANAGED', f"Expected mode MANAGED for {tid}"
        assert meta['kmsKeyArn'] == kms_arn, f"kmsKeyArn mismatch for {tid}"
        assert meta['rotationEnabled'] is True, f"rotationEnabled should be True for {tid}"
        print(f"  Verified metadata for '{tid}': [PASS] (mode='MANAGED')")
    print("Schema verification and helper integration: [PASS]\n")
    
    # Step 4: Post-Task Cleanup ($0.00 idle cost)
    print("[Step 4] Performing Post-Task Cleanup of temporary test tenants...")
    for tid in ['tenant-A-test-iso', 'tenant-B-test-iso']:
        table.delete_item(Key={'tenantId': tid})
        print(f"  Deleted temporary test record for tenantId='{tid}'")
    print("Retained permanent baseline record for 'tenant-default-org' ($0.00 idle cost).\n")
    
    print("======================================================================")
    print("  [E.2 VERIFIED]: CG_ENCRYPTION_METADATA TABLE CREATED & MANAGED      ")
    print("======================================================================\n")

if __name__ == "__main__":
    run_e2_execution()
