import boto3

dynamodb = boto3.resource('dynamodb', region_name='us-east-1')
tenants_table = dynamodb.Table('cg_tenants')

def backfill():
    response = tenants_table.scan()
    items = response.get('Items', [])
    
    for item in items:
        tenant_id = item.get('tenantId')
        plan = item.get('plan', 'Free')
        
        if 'quotas' not in item or 'usage' not in item:
            print(f"Backfilling tenant {tenant_id}...")
            
            quotas = {"maxAccounts": 1, "maxResources": 100, "maxAlerts": 50, "maxSessions": 3}
            if plan.lower() == 'pro':
                quotas = {"maxAccounts": 5, "maxResources": 500, "maxAlerts": 500, "maxSessions": 10}
            elif plan.lower() == 'enterprise':
                quotas = {"maxAccounts": -1, "maxResources": -1, "maxAlerts": -1, "maxSessions": -1}
                
            tenants_table.update_item(
                Key={'tenantId': tenant_id},
                UpdateExpression="SET quotas = :q, #u = :u",
                ExpressionAttributeNames={"#u": "usage"},
                ExpressionAttributeValues={
                    ':q': quotas,
                    ':u': {"accounts": 0, "resources": 0, "alerts": 0, "sessions": 0}
                }
            )
            
    print("Backfill complete.")

if __name__ == "__main__":
    backfill()
