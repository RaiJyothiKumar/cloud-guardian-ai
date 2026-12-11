import boto3
import uuid
from datetime import datetime

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
users_table = dynamodb.Table('cg_users')
tenants_table = dynamodb.Table('cg_tenants')
org_table = dynamodb.Table('cg_organizations')

def backfill():
    print("Scanning cg_users...")
    response = users_table.scan()
    users = response.get('Items', [])
    
    while 'LastEvaluatedKey' in response:
        response = users_table.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
        users.extend(response.get('Items', []))

    print(f"Found {len(users)} users.")
    
    for user in users:
        email = user['email']
        
        if 'tenantId' not in user:
            print(f"Backfilling {email}...")
            
            tenant_id = str(uuid.uuid4())
            org_id = str(uuid.uuid4())
            
            # Create Tenant
            tenants_table.put_item(
                Item={
                    "tenantId": tenant_id,
                    "organizationName": f"{email}'s Personal Workspace",
                    "plan": "FREE",
                    "quotas": {"maxAccounts": 1, "maxResources": 100, "maxAlerts": 1000, "maxSessions": 5},
                    "createdAt": str(datetime.utcnow())
                }
            )
            
            # Create Org
            org_table.put_item(
                Item={
                    "orgId": org_id,
                    "ownerId": email,
                    "createdAt": str(datetime.utcnow()),
                    "transferHistory": []
                }
            )
            
            # Update User
            users_table.update_item(
                Key={'email': email},
                UpdateExpression="SET tenantId = :t",
                ExpressionAttributeValues={':t': tenant_id}
            )
            print(f"Done backfilling {email} -> {tenant_id}")
        else:
            print(f"User {email} already has tenantId {user['tenantId']}")
            
    print("Backfill complete.")

if __name__ == "__main__":
    backfill()
