import boto3

dynamodb = boto3.resource('dynamodb')

print("Updating cg_tenant_members OWNER -> TEAMOWNER...")
members = dynamodb.Table('cg_tenant_members')
response = members.scan()
for item in response.get('Items', []):
    if item.get('role') == 'OWNER':
        print(f"Updating tenant {item['tenantId']} user {item['userId']}")
        members.update_item(
            Key={'tenantId': item['tenantId'], 'userId': item['userId']},
            UpdateExpression='SET #r = :r',
            ExpressionAttributeNames={'#r': 'role'},
            ExpressionAttributeValues={':r': 'TEAMOWNER'}
        )

print("Updating cg_users admin -> SUPEROWNER...")
users = dynamodb.Table('cg_users')
response = users.scan()
for item in response.get('Items', []):
    if item.get('role') == 'admin':
        print(f"Updating global user {item['email']}")
        users.update_item(
            Key={'email': item['email']},
            UpdateExpression='SET #r = :r',
            ExpressionAttributeNames={'#r': 'role'},
            ExpressionAttributeValues={':r': 'SUPEROWNER'}
        )
print("Done.")
