import boto3
from datetime import datetime

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
users_table = dynamodb.Table('cg_users')
members_table = dynamodb.Table('cg_tenant_members')

def backfill_rbac():
    print("Scanning cg_users...")
    response = users_table.scan()
    users = response.get('Items', [])
    
    while 'LastEvaluatedKey' in response:
        response = users_table.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
        users.extend(response.get('Items', []))

    print(f"Found {len(users)} users.")
    
    for user in users:
        email = user['email']
        tenant_id = user.get('tenantId')
        
        if tenant_id:
            print(f"Adding {email} to tenant {tenant_id} as OWNER...")
            
            members_table.put_item(
                Item={
                    "tenantId": tenant_id,
                    "userId": email,
                    "role": "OWNER",
                    "invitedBy": "system_backfill",
                    "joinedAt": str(datetime.utcnow())
                }
            )
        else:
            print(f"User {email} has no tenantId! Run A.1 backfill first.")
            
    print("RBAC backfill complete.")

if __name__ == "__main__":
    backfill_rbac()
