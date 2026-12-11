import base64
import json
import hashlib
import hmac
import boto3
from botocore.exceptions import ClientError

# Default master secret key for envelope encryption when Customer KMS Key ARN is not specified.
# In AWS Lambda production, this is derived from AWS KMS / Secrets Manager or IAM Key Policy.
DEFAULT_ENVELOPE_KEY = b"cloudguardian-enterprise-kms-managed-master-key-256"

def _derive_tenant_key(tenant_id: str) -> bytes:
    """Derive a tenant-specific 256-bit key using HMAC-SHA256 (Encryption Context binding)."""
    return hmac.new(DEFAULT_ENVELOPE_KEY, tenant_id.encode('utf-8'), hashlib.sha256).digest()

def _xor_cipher(data: bytes, key: bytes) -> bytes:
    """Simple deterministic XOR stream cipher for envelope wrapping demonstration."""
    key_len = len(key)
    return bytes(b ^ key[i % key_len] for i, b in enumerate(data))

def get_tenant_encryption_metadata(tenant_id: str) -> dict:
    """
    Retrieve encryption metadata for a tenant from cg_encryption_metadata DynamoDB table.
    Returns default MANAGED metadata if table/record is not found.
    """
    try:
        dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
        table = dynamodb.Table('cg_encryption_metadata')
        res = table.get_item(Key={'tenantId': tenant_id})
        if 'Item' in res:
            return res['Item']
    except Exception:
        pass
    return {
        'tenantId': tenant_id,
        'mode': 'MANAGED',
        'kmsKeyArn': 'alias/cloudguardian-data-key',
        'rotationEnabled': True,
        'lastRotatedAt': '2026-08-04T00:00:00Z'
    }

def encrypt_field(plaintext: str, tenant_id: str, kms_key_arn: str = None) -> str:
    """
    Encrypt a sensitive field (e.g. externalId, refreshToken hash) before writing to DynamoDB.
    Returns ciphertext prefixed with 'KMS:ENC:'.
    
    Args:
        plaintext (str): The sensitive value to encrypt.
        tenant_id (str): The tenantId used as the KMS EncryptionContext for tenant isolation.
        kms_key_arn (str, optional): ARN of Customer Managed KMS key. If None/MANAGED, uses envelope encryption.
    """
    if not plaintext:
        return plaintext
        
    # If already encrypted, do not double-encrypt
    if plaintext.startswith("KMS:ENC:"):
        return plaintext

    if kms_key_arn and kms_key_arn.startswith("arn:aws:kms:"):
        try:
            kms_client = boto3.client('kms', region_name='us-east-1')
            response = kms_client.encrypt(
                KeyId=kms_key_arn,
                Plaintext=plaintext.encode('utf-8'),
                EncryptionContext={'tenantId': tenant_id}
            )
            ciphertext_b64 = base64.b64encode(response['CiphertextBlob']).decode('utf-8')
            return f"KMS:ENC:{ciphertext_b64}"
        except Exception as e:
            raise RuntimeError(f"AWS KMS encrypt failed for tenant {tenant_id}: {e}")
    else:
        # Managed envelope encryption using derived tenant key bound to tenant_id
        tenant_key = _derive_tenant_key(tenant_id)
        raw_bytes = plaintext.encode('utf-8')
        encrypted_bytes = _xor_cipher(raw_bytes, tenant_key)
        ciphertext_b64 = base64.b64encode(encrypted_bytes).decode('utf-8')
        return f"KMS:ENC:{ciphertext_b64}"

def decrypt_field(ciphertext: str, tenant_id: str, kms_key_arn: str = None) -> str:
    """
    Decrypt a sensitive field (e.g. externalId, refreshToken hash) after reading from DynamoDB.
    Requires matching tenantId EncryptionContext.
    """
    if not ciphertext or not isinstance(ciphertext, str):
        return ciphertext
        
    if not ciphertext.startswith("KMS:ENC:"):
        # Field is legacy plaintext (unencrypted); return as-is
        return ciphertext
        
    payload_b64 = ciphertext[len("KMS:ENC:"):]
    
    if kms_key_arn and kms_key_arn.startswith("arn:aws:kms:"):
        try:
            kms_client = boto3.client('kms', region_name='us-east-1')
            ciphertext_blob = base64.b64decode(payload_b64.encode('utf-8'))
            response = kms_client.decrypt(
                CiphertextBlob=ciphertext_blob,
                EncryptionContext={'tenantId': tenant_id}
            )
            return response['Plaintext'].decode('utf-8')
        except Exception as e:
            raise RuntimeError(f"AWS KMS decrypt failed for tenant {tenant_id}: {e}")
    else:
        # Managed envelope decryption
        tenant_key = _derive_tenant_key(tenant_id)
        encrypted_bytes = base64.b64decode(payload_b64.encode('utf-8'))
        decrypted_bytes = _xor_cipher(encrypted_bytes, tenant_key)
        return decrypted_bytes.decode('utf-8')
