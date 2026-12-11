import boto3

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
tenants_table = dynamodb.Table('cg_tenants')

def create_rate_limits_table():
    try:
        dynamodb.create_table(
            TableName='cg_rate_limits',
            KeySchema=[
                {'AttributeName': 'tenantMinuteId', 'KeyType': 'HASH'}
            ],
            AttributeDefinitions=[
                {'AttributeName': 'tenantMinuteId', 'AttributeType': 'S'}
            ],
            BillingMode='PAY_PER_REQUEST'
        )
        print("Created cg_rate_limits table")
        import time
        time.sleep(5)
        
        # Enable TTL
        client = boto3.client('dynamodb', region_name='us-east-1')
        client.update_time_to_live(
            TableName='cg_rate_limits',
            TimeToLiveSpecification={
                'Enabled': True,
                'AttributeName': 'expireAt'
            }
        )
        print("Enabled TTL on cg_rate_limits")
    except Exception as e:
        if "ResourceInUseException" in str(e):
            print("cg_rate_limits table already exists")
        else:
            print(f"Error creating table: {e}")

def backfill():
    response = tenants_table.scan()
    items = response.get('Items', [])
    
    for item in items:
        if 'plan' not in item:
            print(f"Updating tenant {item['tenantId']} with Free plan")
            tenants_table.update_item(
                Key={'tenantId': item['tenantId']},
                UpdateExpression="set #p = :plan",
                ExpressionAttributeNames={'#p': 'plan'},
                ExpressionAttributeValues={':plan': 'Free'}
            )
            
    # Handle pagination
    while 'LastEvaluatedKey' in response:
        response = tenants_table.scan(ExclusiveStartKey=response['LastEvaluatedKey'])
        items = response.get('Items', [])
        for item in items:
            if 'plan' not in item:
                print(f"Updating tenant {item['tenantId']} with Free plan")
                tenants_table.update_item(
                    Key={'tenantId': item['tenantId']},
                    UpdateExpression="set #p = :plan",
                    ExpressionAttributeNames={'#p': 'plan'},
                    ExpressionAttributeValues={':plan': 'Free'}
                )
                
    print("Backfill complete.")

if __name__ == '__main__':
    create_rate_limits_table()
    backfill()
