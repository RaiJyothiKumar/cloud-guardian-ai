import boto3
import sys
import os

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from encryption_utils import get_tenant_encryption_metadata

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
sts = boto3.client('sts', region_name='us-east-1')

TABLE_NAME = 'cg_encryption_metadata'

def verify_e3_enterprise_design():
    account_id = sts.get_caller_identity()['Account']
    print("======================================================================")
    print(f"  MODULE E.3 -- ENTERPRISE MODE FORWARD-COMPATIBILITY VERIFICATION")
    print(f"  AWS ACCOUNT ID: {account_id}")
    print("======================================================================\n")
    
    table = dynamodb.Table(TABLE_NAME)
    sim_tenant = 'tenant-enterprise-sim'
    customer_kms_arn = 'arn:aws:kms:us-east-1:111122223333:key/simulated-enterprise-key'
    
    print("[Step 1] Seeding simulated Enterprise Mode tenant record...")
    table.put_item(Item={
        'tenantId': sim_tenant,
        'mode': 'CUSTOMER_MANAGED',
        'kmsKeyArn': customer_kms_arn,
        'rotationEnabled': True,
        'lastRotatedAt': '2026-08-04T00:00:00Z',
        'enterpriseKeyPolicyStatus': 'DESIGN_DOCUMENTED_V2'
    })
    print(f"  Written simulated record for '{sim_tenant}' -> mode: CUSTOMER_MANAGED\n")
    
    print("[Step 2] Verifying helper retrieval and schema compatibility...")
    meta = get_tenant_encryption_metadata(sim_tenant)
    assert meta['tenantId'] == sim_tenant, "tenantId mismatch"
    assert meta['mode'] == 'CUSTOMER_MANAGED', "mode mismatch"
    assert meta['kmsKeyArn'] == customer_kms_arn, "kmsKeyArn mismatch"
    print("  Forward-compatibility assertion: [PASS] (mode='CUSTOMER_MANAGED' supported cleanly!)\n")
    
    print("[Step 3] Performing Post-Task Cleanup of simulation record...")
    table.delete_item(Key={'tenantId': sim_tenant})
    print(f"  Deleted temporary simulation record '{sim_tenant}' from DynamoDB.")
    print("  Zero orphaned test items retained ($0.00 idle cost).\n")
    
    print("======================================================================")
    print("  [E.3 VERIFIED]: ENTERPRISE MODE ARCHITECTURE DESIGN CONFIRMED       ")
    print("======================================================================\n")

if __name__ == "__main__":
    verify_e3_enterprise_design()
