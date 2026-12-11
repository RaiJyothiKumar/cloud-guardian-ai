import os
import re

lambdas = [
    "usage_service_lambda/lambda_function.py",
    "prediction_engine_code/lambda_function.py",
    "billing_service_lambda/lambda_function.py",
    "skill_analysis_lambda/lambda_function.py",
    "career_intelligence_lambda/lambda_function.py",
    "course_recommendation_lambda/lambda_function.py",
    "security_service_lambda/lambda_function.py",
    "device_trust_service_lambda/lambda_function.py",
    "audit_service_lambda/lambda_function.py",
    "alert_service_lambda/lambda_function.py",
    "admin_service_lambda/lambda_function.py",
    "advisor_engine_lambda/lambda_function.py"
]

def inject():
    for l_path in lambdas:
        if not os.path.exists(l_path):
            continue
            
        with open(l_path, 'r') as f:
            content = f.read()
            
        # Check if already injected
        if "from rbac_utils import require_role" in content:
            print(f"Skipping {l_path}, already injected.")
            continue
            
        # Determine role based on lambda
        role = "VIEWER"
        if "admin" in l_path or "billing" in l_path:
            role = "ADMIN"
            
        # Inject import at top
        content = "from rbac_utils import require_role\n" + content
        
        # Inject decorator before lambda_handler
        content = re.sub(r'def lambda_handler\(event, context\):', f'@require_role("{role}")\ndef lambda_handler(event, context):', content)
        
        with open(l_path, 'w') as f:
            f.write(content)
            
        print(f"Injected RBAC guard into {l_path} with minimum role {role}")

if __name__ == "__main__":
    inject()
