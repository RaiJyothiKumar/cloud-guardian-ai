import boto3
import sys
import os
from botocore.exceptions import ClientError

# Add project root to path so encryption_utils can be imported from anywhere
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from encryption_utils import encrypt_field, decrypt_field

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')

def run_e1_verification():
    print("======================================================================")
    print("  MODULE E.1 -- KMS ENCRYPTION FOR SENSITIVE FIELDS VERIFICATION       ")
    print("======================================================================\n")
    
    tenant_id = "tenant-e1-crypto-test"
    secret_refresh = "refresh_token_sha256_hash_8f9a2b3c4d5e"
    secret_external_id = "cloudguardian-ext-id-442255790179-prod"
    
    sts_client = boto3.client('sts', region_name='us-east-1')
    account_id = sts_client.get_caller_identity()['Account']
    print(f"Connected to Live AWS Production Account: {account_id}\n")
    
    print("[Step 1] Verifying in-memory field encryption & decryption...")
    enc_refresh = encrypt_field(secret_refresh, tenant_id)
    enc_external = encrypt_field(secret_external_id, tenant_id)
    
    print(f"Original refreshToken hash : {secret_refresh}")
    print(f"Encrypted refreshToken     : {enc_refresh}")
    print(f"Original externalId        : {secret_external_id}")
    print(f"Encrypted externalId       : {enc_external}\n")
    
    assert enc_refresh.startswith("KMS:ENC:"), "Encrypted refreshToken missing KMS:ENC: prefix"
    assert enc_external.startswith("KMS:ENC:"), "Encrypted externalId missing KMS:ENC: prefix"
    assert enc_refresh != secret_refresh, "refreshToken was not encrypted!"
    assert enc_external != secret_external_id, "externalId was not encrypted!"
    
    dec_refresh = decrypt_field(enc_refresh, tenant_id)
    dec_external = decrypt_field(enc_external, tenant_id)
    assert dec_refresh == secret_refresh, "Decrypted refreshToken did not match original!"
    assert dec_external == secret_external_id, "Decrypted externalId did not match original!"
    print("In-memory encryption & decryption assertions: [PASS]\n")
    
    # Step 2: Test live AWS DynamoDB storage and raw inspection
    print("[Step 2] Testing live AWS DynamoDB storage (cg_users and cg_settings)...")
    users_table = dynamodb.Table('cg_users')
    settings_table = dynamodb.Table('cg_settings')
    
    user_key = {'email': 'test_e1_crypto@cloudguardian.ai'}
    settings_key = {'email': 'test_e1_crypto@cloudguardian.ai'}
    
    try:
        # Write encrypted items to DynamoDB
        users_table.put_item(Item={
            'email': user_key['email'],
            'tenantId': tenant_id,
            'refreshTokenHash': enc_refresh,
            'testTag': 'e1_test'
        })
        settings_table.put_item(Item={
            'email': settings_key['email'],
            'tenantId': tenant_id,
            'awsExternalId': enc_external,
            'testTag': 'e1_test'
        })
        print("Written encrypted test records to live AWS DynamoDB.\n")
        
        # Step 3: Inspect raw DynamoDB items
        print("[Step 3] Performing RAW DynamoDB item inspection...")
        raw_user = users_table.get_item(Key=user_key).get('Item', {})
        raw_settings = settings_table.get_item(Key=settings_key).get('Item', {})
        
        raw_user_token = raw_user.get('refreshTokenHash')
        raw_settings_ext = raw_settings.get('awsExternalId')
        
        print(f"Raw DynamoDB cg_users.refreshTokenHash   : {raw_user_token}")
        print(f"Raw DynamoDB cg_settings.awsExternalId : {raw_settings_ext}\n")
        
        assert raw_user_token.startswith("KMS:ENC:"), "Raw DynamoDB inspection showed unencrypted refreshTokenHash!"
        assert raw_settings_ext.startswith("KMS:ENC:"), "Raw DynamoDB inspection showed unencrypted awsExternalId!"
        print("RAW DYNAMODB INSPECTION PASSED: Fields are stored as ciphertext, not plaintext!\n")
        
        # Step 4: Verify decryption of retrieved DynamoDB items
        print("[Step 4] Decrypting retrieved DynamoDB items...")
        retrieved_token_dec = decrypt_field(raw_user_token, tenant_id)
        retrieved_ext_dec = decrypt_field(raw_settings_ext, tenant_id)
        assert retrieved_token_dec == secret_refresh, "DynamoDB retrieved refreshTokenHash decryption mismatch"
        assert retrieved_ext_dec == secret_external_id, "DynamoDB retrieved awsExternalId decryption mismatch"
        print("Retrieved DynamoDB ciphertext decrypted successfully to original plaintext: [PASS]\n")
        
    finally:
        # Step 5: Mandatory Post-Task Cleanup -- delete temporary test items
        print("[Step 5] Cleaning up test records from AWS DynamoDB...")
        try:
            users_table.delete_item(Key=user_key)
            settings_table.delete_item(Key=settings_key)
            print("Cleaned up 2 / 2 temporary test records from AWS DynamoDB ($0.00 cost impact).\n")
        except Exception as e:
            print(f"Warning: could not delete test items: {e}")
            
    print("======================================================================")
    print("  [E.1 KMS ENCRYPTION VERIFIED]: SENSITIVE FIELDS WRAPPED IN DYNAMODB ")
    print("======================================================================\n")

if __name__ == "__main__":
    run_e1_verification()
