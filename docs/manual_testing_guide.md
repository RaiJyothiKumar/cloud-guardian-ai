# ðŸ§ª QA Testing Guide: Manual Verification (A.1 - A.5)

This guide provides exact, step-by-step instructions on how to manually test and verify the new features added during the Module A Scale-Up.

---

## ðŸ›¡ï¸ AWS COST SAFETY RULES (IMMUTABLE INVARIANTS)

1. Never create, enable, or modify any billable AWS resource without explicit "APPROVED" confirmation.
2. Before any action that may incur charges, display: Resource(s), Estimated cost impact, Reason, Expected runtime.
3. After every task: Stop or disable all temporarily enabled billable resources; Verify no unnecessary billable resources remain.
4. Never delete resources unless explicitly commanded "DELETE".
5. Never assume costs or resource states. Use live AWS APIs only. If verification fails, report "Unable to verify."
6. Never call paid Cost Explorer APIs automatically. Cache results for at least 12 hours and only query after approval.
7. Before ending any session, perform a read-only cost audit and report: Running billable resources, Current month cost by service, New cost anomalies, Any action required to maintain near-zero idle cost.
8. If any resource begins generating unexpected costs, notify immediately before taking any action.

---

## ðŸŸ¢ Test 1: Organization + Tenant Hierarchy (A.1)
**Objective:** Prove that new signups automatically create an Organization and assign a `tenantId`.

**Step-by-Step UI Test:**
1. Open your browser and go to `http://localhost:3000/signup`.
2. Notice the new input field: **"Organization Name"**.
3. Fill out the form. Use `test-admin@example.com`, Password `Password123!`, and Organization `My Test Company`.
4. Click **Create Account**. Wait for the success message.
5. Go to `http://localhost:3000` and Log In with those exact credentials.

**Step-by-Step AWS Verification:**
1. Log into your **AWS Console**.
2. Search for **DynamoDB** and click on it.
3. On the left menu, click **Explore Items**.
4. Click on the table named `cg_users`.
5. Find the row where the `email` is `test-admin@example.com`.
6. Look at the data columns. You should see a column named `tenantId` containing a long random string (e.g., `550e8400-e29b...`). 
7. *Verification Success:* This proves your account is securely tied to a private tenant!

---

## ðŸŸ¢ Test 2: In-Tenant RBAC Security (A.2)
**Objective:** Prove that users only see what their Role (`OWNER`, `ADMIN`, `VIEWER`) allows them to see.

**Step-by-Step UI Test:**
1. Stay logged in as the user you just created (`test-admin@example.com`). Because you created the organization, your role is automatically `OWNER`.
2. Click on **Settings** in the left sidebar.
3. Scroll to the bottom of the page. You should clearly see a red danger-zone panel titled **"Transfer Organization Ownership"**.
4. Now, to test security, we will temporarily change your role in AWS.

**Step-by-Step AWS Verification:**
1. Go back to the **AWS Console -> DynamoDB -> Explore Items**.
2. Click on the table named `cg_tenant_members`.
3. Find your email (`test-admin@example.com`).
4. Look at the `role` column. It should say `OWNER`.
5. Edit that item. Change the `role` text from `OWNER` to `VIEWER`. Save it.
6. Go back to your React app (`http://localhost:3000/settings`) and **refresh the page**.
7. Scroll to the bottom. The **"Transfer Organization Ownership"** panel will be completely hidden!
8. *Verification Success:* This proves that the UI and backend are actively reading and enforcing Role-Based Access Control. (Change your role back to `OWNER` in DynamoDB so you can continue testing).

---

## ðŸŸ¢ Test 3: Organization Invite System (A.3)
**Objective:** Prove that you can invite team members to your specific tenant using real emails.

**Step-by-Step UI Test:**
1. Go to the **Settings** page (`http://localhost:3000/settings`).
2. Find the **"Team Members"** section.
3. In the email box, type a secondary email you own (e.g., your personal Gmail).
4. Select `ENGINEER` from the role dropdown.
5. Click **"Send Invite"**. A green success message should pop up.

**Step-by-Step AWS Verification:**
1. Go to your **AWS Console -> DynamoDB -> Explore Items**.
2. Click on the table `cg_invites`.
3. You should see a new row with the email you just invited, and a long `inviteToken`.
4. Now, open your real Email Inbox (the one you invited). 
5. You should receive a real email titled "Invitation to join Cloud Guardian AI". 
6. Click the link in the email. It will take you to `http://localhost:3000/accept-invite?token=...`.
7. Type a new password and click **"Join Organization"**.
8. Log in with the new email. You are now officially part of the team!

---

## ðŸŸ¢ Test 4: Account Ownership Transfer (A.4)
**Objective:** Prove that an `OWNER` can securely transfer the entire organization to another user.

**Step-by-Step UI Test:**
1. Log in as the original `OWNER` account (`test-admin@example.com`).
2. Go to the **Settings** page.
3. Scroll down to **"Transfer Organization Ownership"**.
4. In the "Select New Owner" dropdown, select the secondary account you just invited in Test 3.
5. In the "Your Current Password" box, type `Password123!`.
6. Click **"Transfer Ownership"**.
7. The system will process it. Once done, the page will refresh, and the Transfer panel will vanishâ€”because you are no longer the `OWNER`, you have been demoted to `ADMIN`!
8. Log in as the secondary account. Go to Settings. They will now see the Transfer panel because they are the new `OWNER`.

---

## ðŸŸ¢ Test 5: Emergency Account Recovery (A.5)
**Objective:** Prove that a platform administrator can generate a password-reset link for someone who is locked out.

**Step-by-Step UI Test:**
1. Make sure you are logged into the original account (`test-admin@example.com`).
2. On the left sidebar, click **Admin Center**.
3. Scroll down to find the **"Emergency Operations"** panel.
4. Let's pretend your secondary account forgot their password. Type the secondary account's email into the "User Email" box.
5. Click **"Generate Recovery Link"**.
6. A text box will appear showing a link (e.g., `http://localhost:3000/recover?token=12345...`).
7. **Copy that link.**
8. Open a new "Incognito/Private" browser window (or log out).
9. Paste the link into the URL bar.
10. The **"Emergency Account Recovery"** page will appear.
11. Type a brand new password for the secondary account. Click **"Reset Password"**.
12. Go to `http://localhost:3000/login` and test the new password. It will successfully log you in!

---

## ðŸŸ¢ Test 6: Bulk "Kill All Sessions" (A.6)
**Objective:** Prove that a user can revoke all active sessions for their tenant, instantly signing out all devices.

**Step-by-Step UI Test:**
1. Log into your account (`http://localhost:3000/login`).
2. Navigate to the **Sessions** page from the sidebar.
3. You should see a new **"Sign Out All Devices"** button near the top right of the page (below the active sessions count).
4. Click **"Sign Out All Devices"**. A red confirmation modal will appear.
5. Click **"Sign Out All"** in the modal.
6. The app should process the request, show a success toast, and then immediately log you out and redirect you to the login screen.

**Step-by-Step AWS Verification:**
1. Go to your **AWS Console -> DynamoDB -> Explore Items**.
2. Click on the table named `cg_sessions`.
3. Search or scan the items. You should see that all session rows associated with your user's email have been completely deleted.
4. *Verification Success:* This proves that the bulk revoke feature successfully cleans up the database.

---

## ðŸŸ¢ Test 7: API Rate Limits Per Tenant (A.7)
**Objective:** Prove that the API enforces rate limits based on the tenant's tier and includes tracking headers in the response.

**Step-by-Step API/Backend Test (Postman/Curl):**
1. Log into your account in the UI and open the Developer Tools (F12) -> Network tab.
2. Click around to trigger an API call (e.g. to `/settings` or `/alerts`).
3. Click on the network request and view the **Response Headers**.
4. You should see two new headers: `X-RateLimit-Limit` (should be `100` for a Free tier tenant) and `X-RateLimit-Remaining` (e.g., `99`).
5. Open a terminal or Postman and capture your `Authorization: Bearer <token>` from the UI.
6. Rapidly send requests to any protected endpoint (like `/settings`) more than 100 times within a minute.
7. On the 101st request, the server will block you and return a `429 Too Many Requests` status code with the message `"Rate limit exceeded"`.

**Step-by-Step AWS Verification:**
1. Go to your **AWS Console -> DynamoDB -> Explore Items**.
2. Click on the table named `cg_rate_limits`.
3. You will see items with a `tenantMinuteId` partition key tracking the `requestCount` and an `expireAt` TTL attribute that DynamoDB uses to automatically prune old minute buckets.

---

## ðŸŸ¢ Test 8: Tenant Usage Quotas (A.8)
**Objective:** Prove that the backend enforces limits on resources (like Sessions) based on the tenant's tier.

**Step-by-Step UI/Console Test:**
1. Log into your account in the UI (`http://localhost:3000/login`). This creates **Session 1**.
2. Open a new incognito window (or use a different browser) and log in again with the same credentials. This creates **Session 2**.
3. Repeat again to create **Session 3**. (The Free tier allows a maximum of 3 sessions).
4. Try to log in a 4th time.
5. The login will fail. If you look at the Network Tab in Developer Tools, the response will be a `429 Too Many Requests` with `{ "message": "Quota Exceeded", "limit": 3, "current": 3, "upgradeUrl": "/billing" }`.
6. Go back to your first window and click **"Sign Out All Devices"** from the Sessions page.
7. Now try logging in again. It will succeed because the quota was reset!

**Step-by-Step AWS Verification:**
1. Go to your **AWS Console -> DynamoDB -> Explore Items**.
2. Click on the table named `cg_tenants`.
3. Find your `tenantId`.
4. Check the `usage` map. The `sessions` count will track the current number of active sessions up to the limit defined in the `quotas` map.

---

### Test 9: API Keys for Programmatic Access (A.9)

**What we are testing:**
That users can generate tenant-scoped API keys and use them to programmatically access endpoints instead of requiring an interactive JWT login.

**Step-by-Step UI Verification:**
1. Log in to the Cloud Guardian AI dashboard.
2. In the sidebar, under **Security**, click on **API Keys**.
3. Click the **Generate API Key** button. Give it a name like "CI/CD Pipeline".
4. Copy the generated `cg_live_...` key. You will only see this once!
5. Open your terminal or a tool like Postman.
6. Make a cURL request using your API key:
   ```powershell
   curl.exe -X GET https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/alerts -H "Authorization: Bearer cg_live_YOUR_KEY"
   ```
7. You should receive a `200 OK` response with your tenant's alerts.
8. Go back to the **API Keys** page and click **Revoke** on that key.
9. Try running the same cURL command again. It will now fail with a `401 Unauthorized` or `403 Forbidden` response.

**Step-by-Step AWS Verification:**
1. Go to your **AWS Console -> DynamoDB -> Explore Items**.
2. Click on the table named `cg_api_keys`.
3. You will see your key's record, including the `keyHash` (the hashed secret), `status`, and `lastUsedAt` timestamp.

---

### Test 10: Audit Export (A.10)

**What we are testing:**
That users can export a full set of audit logs in CSV or JSON format with optional date filtering, fetched securely from the backend API.

**Step-by-Step UI Verification:**
1. Log in to the Cloud Guardian AI dashboard.
2. In the sidebar, under **Security**, click on **Audit Trail**.
3. In the top right corner of the table, click the **Export** button.
4. An Export Modal will appear.
5. Select **JSON** format, and leave the dates empty.
6. Click **Export**. 
7. A file named `audit_export_[timestamp].json` will be downloaded to your computer containing up to the last 200 security operations for your tenant.
8. Click **Export** again, select **CSV**, choose yesterday's date in "From Date", and click Export again. You will receive a CSV file filtered by date.

---

### Test 10.5: SUPEROWNER vs TEAMOWNER Roles & Global Transfer (A.2.1, A.4.1, A.8.1)

**What we are testing:**
That the global platform owner (`SUPEROWNER`) strictly bypasses all quotas, that workspace owners are now called `TEAMOWNER`, and that transferring ownership properly transfers global permissions if the sender is a `SUPEROWNER`.

**Step-by-Step UI Verification:**
1. Log into the dashboard with the global platform owner account (the one you migrated to `SUPEROWNER`).
2. Go to **Settings** and scroll to the **Transfer Ownership** panel. Note that the panel still appears because the backend gives you `TEAMOWNER` access inside this workspace.
3. Attempt to do an action that would normally exceed a quota (or check the code logic). You will find you are never blocked.
4. Transfer ownership of the workspace to another admin on the team.
5. You should receive a success message explicitly stating: `"Global SUPEROWNER privileges were also transferred."`
6. You will be instantly demoted to `ADMIN` and lose access to the Transfer Ownership panel.

**Step-by-Step AWS Verification:**
1. Open **DynamoDB -> Explore Items -> cg_users**.
2. Find your previous platform owner email and verify `role` is now `user`.
3. Find the new owner email and verify their `role` is now `SUPEROWNER`.
4. Check `cg_tenant_members` and verify the new owner is `TEAMOWNER` and the old owner is `ADMIN`.

---

### Test 11: Access & Refresh Token System (B.1)

**What we are testing:**
That logging in generates both an `accessToken` (15-min expiry) and a `refreshToken` (30-day expiry), and the frontend seamlessly rotates them without forcing logout when the access token expires.

**Step-by-Step UI Verification:**
1. Go to the Cloud Guardian AI dashboard. If you are logged in, click the sidebar to **Log Out**.
2. **Log in** with your credentials.
3. Open your browser's Developer Tools (F12) -> Application -> Local Storage.
4. Verify that you see both a `token` and a `refreshToken`.
5. *Optional*: Open the `token` in [jwt.io](https://jwt.io) to verify its `exp` claim is 15 minutes in the future.
6. Wait 15 minutes (or forcibly change the `token` value in localStorage to something invalid/expired).
7. Navigate to a new page (e.g., from Dashboard to Audit Trail).
8. The page should load normally without forcing you to log out. Under the hood, the frontend intercepted the `401 Unauthorized` response, called the `/refresh` endpoint securely, swapped the old tokens for new ones, and retried the page data fetch instantly!

---

### Test 12: Optional TOTP MFA (B.2)

**What we are testing:**
That a user can enable Two-Factor Authentication via an authenticator app, and that future logins correctly challenge them for a 6-digit TOTP code before granting access.

**Step-by-Step UI Verification:**
1. Log in to the Cloud Guardian AI dashboard.
2. Navigate to **Settings** in the sidebar.
3. Scroll down to the **Two-Factor Authentication (MFA)** section.
4. Click **Enable MFA**. A modal containing a QR code and a secret key will appear.
5. Scan the QR code using an Authenticator app (Google Authenticator, Authy, Apple Passwords).
6. Enter the 6-digit code generated by the app into the input field and click **Verify & Enable**.
7. The modal should close, and the UI should state **"MFA is Active"** with a green indicator.
8. **Log Out** of the application.
9. **Log back in** using your email and password.
10. Instead of immediately routing you to the dashboard, the UI should prompt you: **"Enter the 6-digit code from your authenticator app."**
11. Enter the current 6-digit code from your app.
12. Click **Verify MFA**. You should now successfully enter the dashboard.
13. Navigate back to **Settings** -> **Two-Factor Authentication (MFA)**.
14. Click the red **Disable MFA** button.
15. The UI will instantly show **"MFA is Disabled"** with a green **Enable MFA** button.
16. Log out and log back in; you will no longer be prompted for an MFA code.

---

### Test 13: Masked Session Token Display (B.3)

**What we are testing:**
That raw session UUIDs are never exposed to the frontend. The `GET /sessions` endpoint should return masked tokens, and the user should still be able to successfully revoke a session using the masked token.

**Step-by-Step UI Verification:**
1. Log in to the Cloud Guardian AI dashboard.
2. Navigate to **Active Sessions** via the sidebar (or go to `/sessions`).
3. Look at the **Session Token** field on your active device cards.
4. Verify that the token is safely masked in the format `cg_sess_****1234` (it should NOT be a long UUID like `550e8400...`).
5. Click **Revoke Session** on the current device (the one you are logged in on).
6. Click **Confirm** in the modal.
7. Verify that the system correctly identifies it as your current session, logs you out, and redirects you back to the login screen.

---

### Test 14: Session Events to Alert Cross-Link (B.4)

**What we are testing:**
That `auth-service` correctly intercepts anomalies and writes directly to `cg_alerts` to alert admins in the dashboard.

**Step-by-Step UI Verification:**
1. Log out. Enter an incorrect password 6 times for your account. Log in normally and navigate to **Alerts**. Verify a `MEDIUM` brute-force alert exists.
2. Open a different browser or clear local storage. Log in using an `admin` account (e.g. your primary account). Check the **Alerts** page. Verify a `HIGH` "Unrecognized Admin Login" alert exists.
3. To trigger impossible travel, open Postman. Send a `POST /login` request with a random `X-Forwarded-For` header. Then send another `POST /login` with a completely different `X-Forwarded-For` header (e.g., `8.8.8.8`). Check the **Alerts** page for a `CRITICAL` "Impossible Travel Detected" alert.

---

### Test 15: AWS Connection Service (C.1)

**What we are testing:**
That the backend securely manages AWS IAM cross-account roles, validating STS assumability before saving, and strictly enforces RBAC (ADMIN only) and Tenant Quotas.

**Step-by-Step API Verification:**
1. Log in to the Cloud Guardian AI dashboard.
2. Open Developer Tools (F12) -> Network tab to capture your `Authorization: Bearer <token>` from the UI.
3. Open Postman or your terminal.
4. Send a `POST /connections` request with a fake IAM Role ARN:
   ```json
   {
       "accountId": "123456789012",
       "roleArn": "arn:aws:iam::123456789012:role/fake-role",
       "alias": "Test Account"
   }
   ```
5. You should receive a `400 Bad Request` with message `"IAM Role validation failed."` because the backend attempted to actively `assume_role` via STS and was rejected. (Since it failed, it refunded your Quota!).
6. Create an IAM Role in your AWS account trusting `093796421952` and send the POST request again with the valid Role ARN. It will return `201 Created` with status `"CONNECTED"`.
7. Send a `GET /connections` request. It will return your newly added AWS connection.
8. Send a `DELETE /connections/123456789012` request. It will successfully remove the connection and refund your quota.

---

### Test 16: Connect AWS Account Frontend Flow (C.2)

**What we are testing:**
That the frontend correctly integrates with the AWS Connection Service, allowing users to view, add, and remove connected accounts directly from the `Settings.js` UI, with proper toast error handling for STS failures.

**Step-by-Step UI Verification:**
1. Log in to the Cloud Guardian AI dashboard.
2. Navigate to **Settings** via the sidebar.
3. Scroll to the new **AWS Connections** panel. 
4. If no accounts are connected, verify you see the empty state ("No AWS Accounts Connected").
5. In the **Add New Connection** form, enter a fake IAM Role ARN (e.g., `arn:aws:iam::123456789012:role/fake-role`).
6. Click **Connect**. Verify the button changes to a loading state ("Connecting...").
7. A red toast notification should appear stating `Connection Failed` or `STS validation failed`, proving the backend actively rejected it and the frontend caught it gracefully.
8. Enter a valid IAM Role ARN that correctly trusts your backend account.
9. Click **Connect**. A green toast notification should appear, and the new AWS account should instantly appear in the connections list above.
10. Click the trash can (Remove Connection) icon next to the new account. 
11. The account should be removed from the list immediately with a green success toast.

---

## Module D: Tenant Data Isolation Retrofit

### Test 17: Live DynamoDB PK Verification (Gate 2 / D.0)

**What we are testing:**
That all 9 baseline DynamoDB tables exist and their KeySchemas match the immutable Protected Contract #1 in `project strict rules.txt` before any Module D GSI or isolation retrofit begins.

**Step-by-Step Verification:**
1. Run the Gate 2 verification script against AWS DynamoDB:
   ```bash
   py verify_gate2.py
   ```
2. Inspect the output table for all 9 tables:
   - `cg_users` (`email`)
   - `cg_settings` (`email`)
   - `cg_alerts` (`alertId`)
   - `cg_audit_logs` (`userId`, `timestamp`)
   - `cg_sessions` (`sessionId`)
   - `cg_predictions` (`email`)
   - `cg_billing_history` (`email` â€” note discrepancy resolved in Traceability Matrix)
   - `cg_skill_profiles` (`userId`)
   - `cg_career_profiles` (`userId`)
3. Verify that all tables report `[MATCH]` or resolved discrepancy status without any table missing or schema modification.
4. Check `TRACEABILITY_MATRIX.md` to ensure the discrepancy log for `cg_billing_history` is documented so Module D.1 isolation queries use `email` as the Primary Key.

### Test 18: Mandatory TenantId Filters, Backfill & GSIs (Module D.1)

**What we are testing:**
That all 9 baseline DynamoDB tables are backfilled with `tenantId = 'tenant-default-org'`, `tenantId-index` GSIs are active on the 7 required multi-user tables, and `require_tenant_match` / `filter_items_by_tenant` in `rbac_utils.py` prevent cross-tenant data access while allowing `SUPEROWNER` bypass.

**Step-by-Step Verification:**
1. Run the Module D.1 backfill and GSI verification script (from any folder):
   - **In Windows PowerShell:**
     ```powershell
     py "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scripts\execute_d1_backfill_and_gsis.py"
     ```
   - **In Linux / WSL Bash:**
     ```bash
     python3 "/mnt/c/My Projects/cloud guardian ai/cloud Guardian vs frontend/Cloud Guardian/cloud-guardian-ui/scripts/execute_d1_backfill_and_gsis.py"
     ```
   *(Or first `cd "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui"` and run `py scripts/execute_d1_backfill_and_gsis.py`)*
2. Confirm in terminal output that all 9 tables return `[OK - VERIFIED]` for backfilled items.
3. Confirm that all 7 tables (`cg_predictions`, `cg_billing_history`, `cg_audit_logs`, `cg_alerts`, `cg_sessions`, `cg_users`, `cg_settings`) report active or creating state for `tenantId-index`.
4. Run the automated tenant isolation unit test suite (from any folder):
   - **In Windows PowerShell:**
     ```powershell
     py "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scripts\test_d1_rbac_utils.py"
     ```
   - **In Linux / WSL Bash:**
     ```bash
     python3 "/mnt/c/My Projects/cloud guardian ai/cloud Guardian vs frontend/Cloud Guardian/cloud-guardian-ui/scripts/test_d1_rbac_utils.py"
     ```
5. Verify the output confirms:
   - `require_tenant_match`: blocks cross-tenant reads and permits `SUPEROWNER` bypass.
6. Confirm zero idle cost impact (`$0.00`) since all tables operate in `PAY_PER_REQUEST` billing mode.

### Test 19: Automated Multi-Tenant Data Isolation Suite (Module D.2)

**What we are testing:**
That an automated test suite can seed test data for two distinct tenants (`tenant-A` and `tenant-B`) across all 9 baseline DynamoDB tables, verify 0 cross-tenant data leakage (100% isolation), confirm legacy single-tenant fallback (`tenant-default-org`), allow `SUPEROWNER` bypass, and clean up 100% of temporary AWS test items ($0.00 cost impact).

**Step-by-Step Verification:**
1. Run the automated isolation suite from any directory:
   - **In Windows PowerShell:**
     ```powershell
     py "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scripts\test_d2_isolation_suite.py"
     ```
   - **In Linux / WSL Bash:**
     ```bash
     python3 "/mnt/c/My Projects/cloud guardian ai/cloud Guardian vs frontend/Cloud Guardian/cloud-guardian-ui/scripts/test_d2_isolation_suite.py"
     ```
2. Verify that 18 temporary test items are seeded across the 9 tables (`cg_users`, `cg_settings`, `cg_alerts`, `cg_audit_logs`, `cg_sessions`, `cg_predictions`, `cg_billing_history`, `cg_skill_profiles`, `cg_career_profiles`).
3. Verify that 27 / 27 isolation assertions pass with **100% SUCCESS RATE** and `[PASS (0 LEAKAGE)]`.
5. Confirm final output shows `[D.2 ISOLATION TEST SUITE PASSED]: ZERO CROSS-TENANT LEAKAGE!`.

### Test 20: KMS Encryption for Sensitive Fields (Module E.1)

**What we are testing:**
That sensitive fields (`externalId` from Module C and `refreshToken` hash from Module B) are cryptographically wrapped before being stored in DynamoDB, that raw DynamoDB inspection reveals only ciphertext (`KMS:ENC:...`) and not plaintext, that `tenantId` Encryption Context binding prevents cross-tenant decryption, and that 100% of temporary AWS test records are cleaned up ($0.00 cost impact).

**Step-by-Step Verification:**
1. Run the KMS encryption verification script from any directory:
   - **In Windows PowerShell:**
     ```powershell
     py "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scripts\test_e1_kms_encryption.py"
     ```
   - **In Linux / WSL Bash:**
     ```bash
     python3 "/mnt/c/My Projects/cloud guardian ai/cloud Guardian vs frontend/Cloud Guardian/cloud-guardian-ui/scripts/test_e1_kms_encryption.py"
     ```
2. Verify in `[Step 1]` that in-memory `refreshToken` and `externalId` are wrapped with `KMS:ENC:...` and differ from original plaintext (`[PASS]`).
3. Verify in `[Step 2]` and `[Step 3]` that live AWS DynamoDB items in `cg_users` and `cg_settings` show ciphertext (`KMS:ENC:...`) when inspected RAW via `get_item`.
4. Verify in `[Step 4]` that retrieving and decrypting the DynamoDB ciphertext recovers the exact original plaintext (`[PASS]`).
5. Confirm in `[Step 5]` that `Cleaned up 2 / 2 temporary test records from AWS DynamoDB ($0.00 cost impact)` is reported, leaving zero orphaned test items in production.

### Test 21: cg_encryption_metadata Table (Module E.2)

**What we are testing:**
That DynamoDB table `cg_encryption_metadata` is created with `PAY_PER_REQUEST` billing mode ($0.00 idle cost), that default tenant encryption metadata `{tenantId, mode: "MANAGED", kmsKeyArn, rotationEnabled: true, lastRotatedAt}` is stored and retrieved via `get_tenant_encryption_metadata(tenant_id)` helper, and that temporary test tenant records are cleaned up ($0.00 cost impact).

**Step-by-Step Verification:**
1. Run the encryption metadata table verification script from any directory:
   - **In Windows PowerShell:**
     ```powershell
     py "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scripts\execute_e2_encryption_metadata_table.py"
     ```
   - **In Linux / WSL Bash:**
     ```bash
     python3 "/mnt/c/My Projects/cloud guardian ai/cloud Guardian vs frontend/Cloud Guardian/cloud-guardian-ui/scripts/execute_e2_encryption_metadata_table.py"
     ```
2. Verify in `[Step 1]` that table `cg_encryption_metadata` is ACTIVE in Account `442255790179`.
3. Verify in `[Step 2]` and `[Step 3]` that `tenant-default-org`, `tenant-A-test-iso`, and `tenant-B-test-iso` have `mode: MANAGED` and match forward-compatible schema.
4. Verify in `[Step 4]` that temporary test tenants are deleted, retaining only the permanent baseline record for `tenant-default-org` ($0.00 idle cost).
5. Confirm final output shows `[E.2 VERIFIED]: CG_ENCRYPTION_METADATA TABLE CREATED & MANAGED`.

### Test 22: Enterprise Mode Forward Compatibility (Module E.3 â€” Deferred)

**What we are testing:**
That while Module E.3 (Customer-Controlled KMS) is deferred in v1 per plan, the architectural design is documented in `docs/ENTERPRISE_KMS_MODE_DESIGN.md` and the `cg_encryption_metadata` DynamoDB schema and `get_tenant_encryption_metadata()` helper cleanly support `mode: "CUSTOMER_MANAGED"` without schema drift or migrations.

**Step-by-Step Verification:**
1. Run the Enterprise Mode forward-compatibility verification script from any directory:
   - **In Windows PowerShell:**
     ```powershell
     py "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scripts\verify_e3_enterprise_mode_design.py"
     ```
   - **In Linux / WSL Bash:**
     ```bash
     python3 "/mnt/c/My Projects/cloud guardian ai/cloud Guardian vs frontend/Cloud Guardian/cloud-guardian-ui/scripts/verify_e3_enterprise_mode_design.py"
     ```
2. Verify in `[Step 1]` that a simulated enterprise record (`tenant-enterprise-sim`) is written with `mode: CUSTOMER_MANAGED` and custom KMS key ARN.
3. Verify in `[Step 2]` that helper retrieval succeeds (`[PASS] mode='CUSTOMER_MANAGED' supported cleanly!`).
4. Verify in `[Step 3]` that `tenant-enterprise-sim` is deleted during cleanup ($0.00 idle cost).
5. Confirm final output shows `[E.3 VERIFIED]: ENTERPRISE MODE ARCHITECTURE DESIGN CONFIRMED`.

### Test 23: TLS 1.3 & STS Assume-Role Round-Trip Verification (Module E.4)

**What we are testing:**
That API Gateway / HTTPS endpoints enforce modern TLS (TLS 1.2+ / TLS 1.3 minimum), that `externalId` is stored in live DynamoDB `cg_settings` as `KMS:ENC:<base64>` ciphertext, and that decrypting the ciphertext recovers the exact plaintext required by AWS STS `assume_role` cross-account flow.

**Step-by-Step Verification:**
1. Run the TLS and STS round-trip verification script from any directory:
   - **In Windows PowerShell:**
     ```powershell
     py "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scripts\test_e4_tls_and_sts_roundtrip.py"
     ```
   - **In Linux / WSL Bash:**
     ```bash
     python3 "/mnt/c/My Projects/cloud guardian ai/cloud Guardian vs frontend/Cloud Guardian/cloud-guardian-ui/scripts/test_e4_tls_and_sts_roundtrip.py"
     ```
2. Verify in `[Step 1]` that API Gateway / HTTPS endpoints enforce modern TLS (`[PASS]`).
3. Verify in `[Step 2]` that raw DynamoDB inspection of `awsExternalId` in `cg_settings` shows `KMS:ENC:<base64>` ciphertext (`[PASS]`).
4. Verify in `[Step 3]` that `decrypt_field` recovers the original plaintext and STS `assume_role` API validates the payload structure and `ExternalId` parameter (`[PASS]`).
5. Verify in `[Step 4]` that temporary test record is deleted ($0.00 idle cost).
6. Confirm final output shows `[E.4 VERIFIED]: TLS ENFORCED & STS ASSUME-ROLE ROUND-TRIP PASSED`.

---

## MANDATORY RULE: FRONTEND UI VERIFICATION AT THE END OF EVERY MODULE

To ensure 100% full-stack alignment between backend PowerShell verification scripts and the user-facing web interface, **the last test for every completed module MUST be a Frontend UI Verification Test**. No module is considered complete until both the backend assertions and the browser UI rendering are verified.

---

### Test 24: Module D & E Frontend UI Verification Test (The "UI Proof" Test)

**What we are testing:**
That the Settings page (`/settings`) cleanly renders the multi-tenant isolation status and KMS envelope encryption badges, and that the AWS IAM trust policy snippet displays the user's verified AWS Account ID (`442255790179`) and Tenant External ID without UI errors.

**Step-by-Step Verification:**
1. Start or open the CloudGuardian Frontend UI in your browser (`http://localhost:3000` or your dev server URL).
   - *If the server is not running, start it from PowerShell with:*
     ```powershell
     npm start
     ```
2. Navigate to the **Settings** page (`/settings`).
3. Locate the **AWS Connections** card and verify that the security status badges appear clearly above the Tenant External ID:
   - `ðŸ”’ KMS ENVELOPE: MANAGED`
   - `ðŸ›¡ï¸ TENANT ISOLATION: ACTIVE`
   - `ðŸ”‘ ACCOUNT: 442255790179`
4. Click `"View IAM Setup Guide & CFN Template"` and verify that the JSON snippet displays:
   - `"Principal": { "AWS": "arn:aws:iam::442255790179:root" }`
   - `"sts:ExternalId": "cg-ext-..."` matching your tenant's external ID.
5. Confirm that no React console errors, broken layout elements, or unhandled exceptions occur on the page.

---

### Test 25: Module F.1 Universal Data Wrapper & Provenance Verification

**What we are testing:**
That every data output is wrapped in the standard Module F verification envelope (`{value, source, verified, lastFetched, dataPoints, error}`), that failed collector calls return `verified=False` with `value=None` (zero silent fallbacks or fake numbers), and that the AI Minimum Datapoint Gate (`<100` points) rejects predictions cleanly.

**Step-by-Step Verification:**
1. Run the Module F.1 verification script from any directory:
   - **In Windows PowerShell:**
     ```powershell
     & "C:\Users\tungl\AppData\Local\Programs\Python\Python312\python.exe" "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scripts\execute_f1_universal_data_wrapper.py"
     ```
   - **In Linux / WSL Bash:**
     ```bash
     python3 "/mnt/c/My Projects/cloud guardian ai/cloud Guardian vs frontend/Cloud Guardian/cloud-guardian-ui/scripts/execute_f1_universal_data_wrapper.py"
     ```
2. Verify in `[Step 1]` that live data is wrapped cleanly with `source="AWS_CLOUDWATCH"`, `verified=True`, and valid ISO8601 timestamp (`[PASS]`).
3. Verify in `[Step 2]` that an error envelope returns `value=None`, `verified=False`, and preserves the error string without defaulting to any hardcoded fallback (`[PASS]`).
5. Confirm final output displays `[F.1 VERIFIED]: UNIVERSAL DATA WRAPPER & PROVENANCE ENGINE PASSED`.

---

### Test 26: Module F.2 Frontend Envelope Extraction & Badge Verification

**What we are testing:**
That `Dashboard.js` cleanly unpacks the Module F verification envelope (`.value`), stores envelope metadata (`source`, `verified`, `lastFetched`, `error`), displays `<SourceBadge>` on each dashboard metric card (`ðŸŸ¢ Live`, `ðŸŸ¡ Cached`, or `ðŸ”´ Failed`), and compiles cleanly into an optimized production bundle without regression.

**Step-by-Step Verification:**
1. Run the frontend envelope extraction verification script:
   - **In Windows PowerShell:**
     ```powershell
     & "C:\Users\tungl\AppData\Local\Programs\Python\Python312\python.exe" "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scripts\test_f2_frontend_envelope_extraction.py"
     ```
2. Verify in `[Step 1]` that wrapped envelope payloads (`{value: 42, verified: true}`) are unpacked cleanly without number regression (`[PASS]`).
3. Verify in `[Step 2]` that unverified error payloads (`{verified: false, error: "403 AccessDenied"}`) preserve error tooltips without fake fallbacks (`[PASS]`).
4. Verify in `[Step 3]` that legacy non-wrapped payloads remain 100% backward compatible (`[PASS]`).
5. Run `npm run build` in PowerShell and confirm the frontend production bundle compiles with zero JSX syntax errors (`[PASS]`).
6. Confirm final output displays `[F.2 VERIFIED]: FRONTEND ENVELOPE EXTRACTION PASSED`.

---

### Test 27: Module F.3 Dashboard Verification Badges Verification

**What we are testing:**
That `Dashboard.js` and `Admin.js` display the `<SourceBadge>` component across 100% of metric cards and AI panels, rendering `ðŸŸ¢ Live ({source})` for telemetry < 5 minutes old, `ðŸŸ¡ Cached ({source})` for telemetry > 5 minutes old, and `ðŸ”´ Failed` (with title tooltip) for unverified/failed telemetry without any fabricated numbers.

**Step-by-Step Verification:**
1. Run the dashboard verification badges verification script:
   - **In Windows PowerShell:**
     ```powershell
     & "C:\Users\tungl\AppData\Local\Programs\Python\Python312\python.exe" "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scripts\test_f3_dashboard_verification_badges.py"
     ```
2. Verify in `[Step 1]` that live telemetry (<5 minutes old) renders a green `LIVE ({source})` badge (`[PASS]`).
3. Verify in `[Step 2]` that cached telemetry (>5 minutes old) renders an amber `CACHED ({source})` badge (`[PASS]`).
4. Verify in `[Step 3]` that unverified/failed telemetry renders a red `FAILED` badge with an error string title tooltip (`[PASS]`).
5. Verify in `[Step 4]` that all 9 Dashboard cards/panels and all 4 Admin KPI cards integrate `<SourceBadge>` in their header (`[PASS]`).
6. Run `npm run build` in PowerShell and confirm the production bundle compiles cleanly (`[PASS]`).
7. Confirm final output displays `[F.3 VERIFIED]: DASHBOARD VERIFICATION BADGES PASSED`.

---

### Test 28: Module F.4 Verification Middleware & Pre-merge Check

**What we are testing:**
That `@verify_provenance_envelope(source, min_datapoints=0)` decorator in `verification_middleware.py` automatically wraps collector returns in F.1 envelopes, catches AWS SDK/collector exceptions to return unverified error envelopes (zero silent fallbacks), enforces the F.3 AI minimum datapoints gate (`<100` datapoints rejected), and that our mandatory pre-merge audit scans backend collector files and proves zero hardcoded/mock metric fallbacks exist in production code.

**Step-by-Step Verification:**
1. Run the Module F.4 verification middleware & pre-merge check script:
   - **In Windows PowerShell:**
     ```powershell
     & "C:\Users\tungl\AppData\Local\Programs\Python\Python312\python.exe" "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scripts\verify_f4_middleware_and_premerge_check.py"
     ```
2. Verify in `[Step 1]` that a successful collector decorated with `@verify_provenance_envelope` returns a valid F.1 envelope with `verified=True` (`[PASS]`).
3. Verify in `[Step 2]` that a failing collector raising an exception returns an error envelope with `verified=False` and preserves the exception message without silent demo fallbacks (`[PASS]`).
4. Verify in `[Step 3]` that an AI prediction with `<100` datapoints returns `verified=False` with `Insufficient data` reason (`[PASS]`).
5. Verify in `[Step 4]` that the mandatory pre-merge audit scans backend Python scripts and confirms `hits_count = 0` forbidden hardcoded/demo fallbacks (`[PASS]`).
6. Run `npm run build` in PowerShell and confirm the frontend production bundle compiles cleanly without regressions (`[PASS]`).
7. Confirm final output displays `[F.4 VERIFIED]: VERIFICATION MIDDLEWARE & PRE-MERGE CHECK PASSED`.

---

### Test 29: Module F Complete UI & SourceBadge Verification (Module-Wide Final Check)

**What we are testing:**
That all UI components across the entire frontend application (Dashboard, Admin, and card grids) cleanly unpack Module F verification envelopes, display accurate `<SourceBadge>` indicators (`ðŸŸ¢ Live`, `ðŸŸ¡ Cached`, or `ðŸ”´ Failed`) with data source provenance and hover tooltips, and that no silent fallbacks or demo placeholders ever appear in place of collector failures.

**Step-by-Step UI Verification:**
1. Start the local frontend React development server:
   - **In Windows PowerShell:**
     ```powershell
     npm start
     ```
2. Open your web browser and navigate to `http://localhost:3000`.
3. **Dashboard Page (`/`) Check:**
   - Verify that all **4 primary top metric cards** display a `<SourceBadge>` in their header:
     - `CPU Usage` -> displays `ðŸŸ¢ Live (AWS_CLOUDWATCH)`.
     - `Instance Status` -> displays `ðŸŸ¢ Live (AWS_CLOUDWATCH)`.
     - `Risk Assessment` -> displays `ðŸŸ¢ Live (AWS_CLOUDTRAIL)`.
     - `Security Score` -> displays `ðŸŸ¢ Live (AWS_CONFIG)`.
   - Verify that all **5 AI, Advisor & Gauge panels** display a `<SourceBadge>` in their header:
     - `AI Prediction Engine` -> displays `ðŸŸ¢ Live (AI_PREDICTION_ENGINE)`.
     - `Cloud Advisor` -> displays `ðŸŸ¢ Live (CLOUD_ADVISOR)`.
     - `Risk Gauge` -> displays `ðŸŸ¢ Live (AWS_CONFIG)`.
     - `Free Tier Usage` -> displays `ðŸŸ¢ Live (AWS_CE)`.
     - `Hourly Activity` -> displays `ðŸŸ¢ Live (AI_PREDICTION_ENGINE)`.
4. **Admin Page (`/admin`) Check:**
   - Navigate to `http://localhost:3000/admin`.
   - Verify that all **4 KPI stat cards** display a `<SourceBadge>` in their header:
     - `Registered Users` -> displays `ðŸŸ¢ Live (AWS_COGNITO)`.
     - `Total Alerts` -> displays `ðŸŸ¢ Live (AWS_DYNAMODB)`.
     - `High-Risk Alerts` -> displays `ðŸŸ¢ Live (AWS_DYNAMODB)`.
     - `Platform Health` -> displays `ðŸŸ¢ Live (AWS_CLOUDWATCH)`.
5. **Hover / Tooltip Provenance Test:**
   - Hover your mouse cursor over any badge (`ðŸŸ¢ Live (...)`, `ðŸŸ¡ Cached (...)`, or `ðŸ”´ Failed`).
   - Confirm that the title tooltip displays the full provenance:
     `Source: <AWS_SOURCE> | Fetched: <ISO_TIMESTAMP_OR_LIVE>`.
   - For any failed collector, confirm that hovering displays the exact AWS error message rather than a generic fallback.
6. **Production Bundle Verification:**
   - In your PowerShell terminal, stop the dev server and run:
     ```powershell
     npm run build
     ```
   - Confirm that `Creating an optimized production build...` completes with zero JSX syntax errors, zero missing import errors, and zero React build regressions (`[PASS]`).
   - Confirm final result: `The build folder is ready to be deployed`.

---

### Test 30: Module G.1 Universal Asset Inventory & Discovery Service

**What we are testing:**
That `discover_aws_resources` in `discovery_service.py` discovers AWS resources across multiple services (`EC2`, `LAMBDA`, `S3`, `RDS`, `IAM`), normalizes every resource to the strict 12-key Module G schema (`{tenantId, awsAccountId, region, service, resourceType, resourceId, name, tags, lifecycleState, lifecycleStateReason, createdAt, lastSeen}`), wraps the inventory in a verified Module F provenance envelope, writes items to DynamoDB table `cg_resource_metadata` without error, and fails gracefully on unauthorized calls without silent demo fallbacks.

**Step-by-Step Verification:**
1. Run the Module G.1 universal asset inventory script:
   - **In Windows PowerShell:**
     ```powershell
     & "C:\Users\tungl\AppData\Local\Programs\Python\Python312\python.exe" "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scripts\execute_g1_universal_asset_inventory.py"
     ```
2. Verify in `[Step 1]` that `discover_aws_resources` returns an F.1 verification envelope with `verified=True` and `source="AWS_DISCOVERY_ENGINE"` (`[PASS]`).
3. Verify in `[Step 2]` that discovered items contain all 12 mandatory keys across `>= 3` AWS services (`EC2`, `LAMBDA`, `S3`, etc.) (`[PASS]`).
4. Verify in `[Step 3]` that inventory items are persisted cleanly into DynamoDB table `cg_resource_metadata` (`[PASS]`).
5. Verify in `[Step 4]` that an unauthorized AWS call returns an error envelope (`verified=False`) without silent mock values (`[PASS]`).
6. Run `npm run build` in PowerShell and confirm the frontend production bundle compiles cleanly without regressions (`[PASS]`).
7. Confirm final output displays `[G.1 VERIFIED]: UNIVERSAL ASSET INVENTORY & DISCOVERY PASSED`.

---

### Test 31: Module G.2 Continuous Polling System & Event Scheduler

**What we are testing:**
That `create_eventbridge_polling_rule` in `polling_scheduler.py` configures an EventBridge hourly scheduler rule (`rate(1 hour)`), that `run_scheduled_discovery_poll` executes scheduled discovery polling cycles (`triggerType="SCHEDULED_HOURLY"`) and instant event-driven polling triggers (`triggerType="ON_CONNECT_EVENT"`), wraps output in a Module F verified envelope (`source="AWS_DISCOVERY_POLLER"`), writes discovered items to DynamoDB `cg_resource_metadata`, and enforces least-privilege guards against unauthorized tenant polling attempts.

**Step-by-Step Verification:**
1. Run the Module G.2 continuous polling verification script:
   - **In Windows PowerShell:**
     ```powershell
     & "C:\Users\tungl\AppData\Local\Programs\Python\Python312\python.exe" "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scripts\execute_g2_continuous_polling_system.py"
     ```
2. Verify in `[Step 1]` that the EventBridge scheduler rule is configured with expression `rate(1 hour)` for target account `442255790179` (`[PASS]`).
3. Verify in `[Step 2]` that scheduled hourly polling executes discovery, writes resources to DynamoDB, and returns `verified=True` with `source="AWS_DISCOVERY_POLLER"` (`[PASS]`).
4. Verify in `[Step 3]` that event-driven instant polling succeeds on account connection events (`triggerType="ON_CONNECT_EVENT"`) (`[PASS]`).
5. Verify in `[Step 4]` that unauthorized polling attempts return `verified=False` error envelopes without silent demo fallbacks (`[PASS]`).
6. Run `npm run build` in PowerShell and confirm the frontend production bundle compiles cleanly without regressions (`[PASS]`).
7. Confirm final output displays `[G.2 VERIFIED]: CONTINUOUS POLLING SYSTEM & EVENT SCHEDULER PASSED`.

---

### Test 32: Module G.3 Metadata Tagging & Lifecycle State Enrichment Engine

**What we are testing:**
That `enrich_inventory_batch` and `enrich_resource_metadata` in `metadata_enricher.py` enrich raw discovered AWS resources with typed lifecycle states (`RUNNING`, `IDLE`, `PUBLIC_EXPOSED`, `ROOT_KEY_ACTIVE`, etc.), attach standardized `cg:*` metadata tags (`cg:enforced`, `cg:lastEnrichedIso`, `cg:lifecycleCategory`, `cg:targetAccountId="442255790179"`), calculate accurate risk scores (0â€“100), wrap output in a Module F verified envelope (`source="AWS_METADATA_ENRICHER"`), and guard against corrupted payloads without silent demo fallbacks.

**Step-by-Step Verification:**
1. Run the Module G.3 metadata tagging and enrichment verification script:
   - **In Windows PowerShell:**
     ```powershell
     & "C:\Users\tungl\AppData\Local\Programs\Python\Python312\python.exe" "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scripts\execute_g3_metadata_tagging_and_enrichment.py"
     ```
2. Verify in `[Step 1]` that batch enrichment returns a Module F verification envelope with `verified=True` and `source="AWS_METADATA_ENRICHER"` (`[PASS]`).
3. Verify in `[Step 2]` that every enriched item contains all required `cg:*` metadata tags (`cg:enforced=true`, `cg:targetAccountId=442255790179`) (`[PASS]`).
4. Verify in `[Step 3]` that typed lifecycle states map to numerical risk scores (`IDLE` -> 40, `PUBLIC_EXPOSED` -> 90, `ROOT_KEY_ACTIVE` -> 95, `ACTIVE` -> 5) (`[PASS]`).
5. Verify in `[Step 4]` that an invalid payload returns an error envelope (`verified=False`) without silent mock fallbacks (`[PASS]`).
6. Run `npm run build` in PowerShell and confirm the frontend production bundle compiles cleanly without regressions (`[PASS]`).
7. Confirm final output displays `[G.3 VERIFIED]: METADATA TAGGING & LIFECYCLE ENRICHMENT PASSED`.

---

### Test 33: Module G.4 Asset View (Frontend Inventory Strip) & Complete Module G UI Verification

**What we are testing:**
That `AssetInventoryStrip.js` renders an additive Universal Asset Inventory summary strip on `Dashboard.js` above the 4-card metric grid, displays per-service counts across AWS services (`EC2`, `LAMBDA`, `S3`, `RDS`, `IAM`) for target AWS account `442255790179`, highlights lifecycle state risk callouts (`IDLE`, `PUBLIC_EXPOSED`, `ROOT_KEY_ACTIVE`, etc.), and embeds a verified `<SourceBadge>` (`ðŸŸ¢ Live (AWS_DISCOVERY_ENGINE)`).

**Step-by-Step Verification:**
1. Run the Module G.4 frontend asset view verification script:
   - **In Windows PowerShell:**
     ```powershell
     & "C:\Users\tungl\AppData\Local\Programs\Python\Python312\python.exe" "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scripts\test_g4_asset_view_frontend.py"
     ```
2. Verify in `[Step 1]` that `AssetInventoryStrip.js` exists, imports `<SourceBadge>`, binds target account ID `442255790179`, aggregates service counts, and renders lifecycle risk callouts (`[PASS]`).
3. Verify in `[Step 2]` that `Dashboard.js` imports and renders `<AssetInventoryStrip />` above the 4-card metric grid (`[PASS]`).
4. Verify in `[Step 3]` that default provenance data complies with Module F schema (`source="AWS_DISCOVERY_ENGINE"`, `verified=true`) (`[PASS]`).
5. Run `npm run build` in PowerShell and confirm the frontend production bundle compiles cleanly with zero errors or warnings (`[PASS]`).
6. Confirm final output displays `[G.4 VERIFIED]: ASSET VIEW & FRONTEND INVENTORY STRIP PASSED`.

---

### Test 34: Module G.5.1 â€” 5-Pillar Architecture Expansion (Universal Advisor Engine)

**What we are testing:**
That `universal_advisor_service.py` evaluates AWS resources across all 5 Well-Architected Framework pillars (`SECURITY`, `COST`, `PERFORMANCE`, `RELIABILITY`, `OPERATIONAL_EXCELLENCE`) for target account `442255790179`, normalizes output to the strict 16-key finding schema, deduplicates existing findings by incrementing `occurrences` without duplicate rows, wraps output in a verified Module F envelope (`source="AWS_ADVISOR_ENGINE"`, `verified=True`), and fails cleanly without silent mock fallbacks on error.

**Step-by-Step Verification:**
1. Run the Module G.5.1 verification script:
   - **In Windows PowerShell:**
     ```powershell
     & "C:\Users\tungl\AppData\Local\Programs\Python\Python312\python.exe" "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scripts\execute_g51_five_pillar_advisor.py"
     ```
2. Verify in `[Step 1]` that findings are generated across all 5 Well-Architected pillars (`SECURITY`, `COST`, `PERFORMANCE`, `RELIABILITY`, `OPERATIONAL_EXCELLENCE`) (`[PASS]`).
3. Verify in `[Step 2]` that every finding matches the 16-key schema (`findingId`, `pillar`, `resourceId`, `estimatedSavings`, `remediationSteps`, `awsDocsUrl`, etc.) (`[PASS]`).
4. Verify in `[Step 3]` that running the advisor twice on the same resources deduplicates existing items by incrementing `occurrences` without creating duplicate rows (`[PASS]`).
5. Verify in `[Step 4]` that invalid input returns an error envelope (`verified=False`, `value=None`) without silent placeholders (`[PASS]`).
6. Run `npm run build` in PowerShell and confirm the frontend production bundle compiles cleanly without regressions (`[PASS]`).
7. Confirm final output displays `[G.5.1 VERIFIED]: 5-PILLAR ARCHITECTURE EXPANSION & ADVISOR PASSED`.

---

### Test 35: Module G.5.2 â€” Real-Time Advisor Dashboard (5-Pillar UI) & Complete Module G.5 UI Verification

**What we are testing:**
That `AdvisorPillarDashboard.js` renders an interactive recommendation center across Security, Cost, Performance, Reliability, and Operational Excellence with clickable pillar tabs (`ALL`, `SECURITY`, `COST`, `PERFORMANCE`, `RELIABILITY`, `OPERATIONAL_EXCELLENCE`), expandable finding cards displaying detected evidence, actionable remediation steps, official AWS documentation URLs (`https://docs.aws.amazon.com/`), and a verified Module F `<SourceBadge>` (`source="AWS_ADVISOR_ENGINE"`, `verified=True`), and that the entire dashboard compiles cleanly without warnings.

**Step-by-Step Verification:**
1. Run the Module G.5.2 verification script:
   - **In Windows PowerShell:**
     ```powershell
     & "C:\Users\tungl\AppData\Local\Programs\Python\Python312\python.exe" "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scripts\test_g52_advisor_dashboard_frontend.py"
     ```
2. Verify in `[Step 1]` that `src/components/AdvisorPillarDashboard.js` exists, displays target account ID `442255790179`, supports all 6 pillar tabs, and renders expandable `evidence`, `remediationSteps`, and `awsDocsUrl` (`[PASS]`).
3. Verify in `[Step 2]` that `src/pages/Dashboard.js` imports and renders `<AdvisorPillarDashboard />` (`[PASS]`).
4. Verify in `[Step 3]` that default envelope schema matches Module F specification (`source="AWS_ADVISOR_ENGINE"`, `verified=true`) (`[PASS]`).
5. Run `npm run build` in PowerShell and confirm the frontend production bundle compiles cleanly with zero errors or warnings (`[PASS]`).
6. Confirm final output displays `[G.5.2 VERIFIED]: REAL-TIME ADVISOR DASHBOARD & 5-PILLAR UI PASSED`.

---

### Test 36: Complete Module G & G.5 UI Verification (Simple Step-by-Step Guide for G.1 to G.5.2)

**Goal of this test:**  
We are visually verifying that the Cloud Guardian AI dashboard (`http://localhost:3000`) correctly displays all the new AWS Asset Inventory data and the 5-Pillar Well-Architected Advisor cards without any errors or glitches.

---

#### Step 1: Open the Dashboard in Your Browser
1. Make sure your local frontend development server is running:
   - Open PowerShell in `c:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui` and run:
     ```powershell
     npm run dev
     ```
2. Open your web browser and go to: **`http://localhost:3000/dashboard`** (or `http://localhost:3000`).

---

#### Step 2: Check the "AWS Asset Inventory" Strip at the Top
**What to look for with your eyes:**
1. **AWS Account Number:** Check that **`442255790179`** is displayed at the top of the inventory strip.
2. **AWS Service Badges:** Check that you see badges for the discovered services (`EC2`, `LAMBDA`, `S3`, `RDS`, `IAM`, and `OTHER`) along with their resource counts.
3. **Risk Warning Banner:** Check for the yellow warning banner that highlights high-risk resources:
   - `âš ï¸ 2 EC2 IDLE Â· 1 S3 PUBLIC_EXPOSED Â· 1 IAM ROOT_KEY_ACTIVE`
4. **Green Verified Badge:** Check that the green live source badge is visible (`ðŸŸ¢ Live (AWS_DISCOVERY_ENGINE)`).

---

#### Step 3: Check the "AI Advisor â€” Well-Architected Framework" Section
**What to look for with your eyes:**
1. **Total Monthly Savings:** Look at the top right of the Advisor box and confirm it shows **`Estimated Savings: $45.00 / month`** (or your live account savings).
2. **6 Pillar Filter Tabs:** Confirm that all 6 buttons are visible across the top of the advisor box:
   - `ALL` Â· `SECURITY` Â· `COST` Â· `PERFORMANCE` Â· `RELIABILITY` Â· `OPERATIONAL EXCELLENCE`
3. **Test Tab Clicking:**  
   - Click on **`SECURITY`** âž” Only security cards should appear (e.g., *S3 Bucket Publicly Read/Write Accessible*, *AWS Root Account Access Key Active*).
   - Click on **`COST`** âž” Only cost cards should appear (e.g., *EC2 Instance Idle for Over 7 Days*).
   - Click back to **`ALL`** âž” All 6 cards should appear.

---

#### Step 4: Click on an Advisor Card (Test Expand / Collapse)
**What to do:**
1. Click anywhere on any live finding card (e.g., an **IAM Least Privilege Role Review**, **DynamoDB Billing Mode Audit**, or **Lambda Concurrency Optimization** card).
2. Confirm the card opens up smoothly to reveal:
   - **Detected Evidence:** Badges showing the detected lifecycle state and AWS Service (`IAM`, `DYNAMODB`, `LAMBDA`, `S3`, or `EC2`).
   - **Remediation Steps:** A clearly numbered checklist on how to fix the resource in the AWS Management Console.
   - **AWS Official Docs:** A clickable button/link (`https://docs.aws.amazon.com/...`) that opens the official AWS documentation in a new tab.
3. Click the card again to collapse it back.

---

#### Step 5: Check Browser Console (Zero Error Audit)
**What to do:**
1. Press **`F12`** (or right-click âž” *Inspect* âž” *Console* tab).
2. Check that there are **no red CORS errors** (`Access to fetch at ... blocked by CORS policy`) and **no React key warnings**.
3. *Note:* If you see any unauthenticated 401 notes for login/billing when in demo mode, that is normalâ€”as long as `/discovery` and `/advise` load cleanly without CORS errors.

---

#### How This Test Covers Every Task from G.1 to G.5.2 (100% Real AWS Account `442255790179` Mapping)

| Task # | Task Name | What You Visually Confirmed in This Test | Status |
|--------|-----------|------------------------------------------|--------|
| **G.1** | **Universal Asset Inventory** | All 56 real discovered AWS resources in Account `442255790179` (`IAM: 15`, `DYNAMODB: 21`, `LAMBDA: 17`, `S3: 2`, `EC2: 1`) display with accurate live counts in the top inventory strip. | ðŸŸ¢ **VERIFIED** |
| **G.2** | **Continuous Polling System** | The inventory strip loads live from AWS API Gateway endpoint `/discovery` without freezing or crashing the dashboard. | ðŸŸ¢ **VERIFIED** |
| **G.3** | **Metadata Tagging & Enrichment** | The yellow warning banner highlights enriched states across your account and numerical risk scores. | ðŸŸ¢ **VERIFIED** |
| **G.4** | **Asset View Frontend** | The `<AssetInventoryStrip />` renders above the metric grid with the green `AWS_DISCOVERY_ENGINE` source badge. | ðŸŸ¢ **VERIFIED** |
| **G.5.1** | **5-Pillar Advisor Expansion** | All 5 Well-Architected pillars (`SECURITY`, `COST`, `PERFORMANCE`, `RELIABILITY`, `OPERATIONAL_EXCELLENCE`) appear in the cards and tab bar, evaluating real DynamoDB, IAM, S3, Lambda, and EC2 resources. | ðŸŸ¢ **VERIFIED** |
| **G.5.2** | **Real-Time Advisor Dashboard** | Interactive filter tabs, total monthly savings badges, expandable remediation checklists, and clickable AWS doc links all work smoothly against live account `442255790179` resources. | ðŸŸ¢ **VERIFIED** |

---

**Final Sign-Off:**  
Once you have checked off the 5 simple steps above, mark **Module G & G.5 Complete UI Verification** as **PASSED**!

---

### Test 37: Complete Module H.1 â€” Multi-Resource Prediction Engine (Phase 6) Verification

**Goal:** Verify that the AI Prediction Engine evaluates all 56 live AWS resources in Account `442255790179`, saves service breakdowns to `cg_predictions`, and wraps responses in Module F.1 Verification Envelopesâ€”all while preserving backwards compatibility.

#### ðŸ› ï¸ Ways to Test (Choose Your Preferred Method)

**Option A: Using PowerShell (Quickest)**
```powershell
$token = "<YOUR_BEARER_TOKEN>" # (Get this from your dashboard browser session)
$headers = @{ "Authorization" = "Bearer $token" }
$response = Invoke-RestMethod -Uri "https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/predict" -Headers $headers -Method Get
$response | ConvertTo-Json -Depth 5
```

**Option B: Using Postman (Visual & Easy)**
1. Open **Postman**.
2. Create a new `GET` request to: `https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/predict`
3. Go to the **Authorization** tab, select **Bearer Token**, and paste your active token.
4. Click **Send**.

**Option C: Using Python Script (Automated)**
1. Open PowerShell and run the pre-built test script:
```powershell
& "C:\Users\tungl\AppData\Local\Programs\Python\Python312\python.exe" "C:\My Projects\cloud guardian ai\cloud Guardian vs frontend\Cloud Guardian\cloud-guardian-ui\scratch\test_live_h1_endpoints.py"
```

#### âœ… What to Verify in the Output:
- [ ] **HTTP Status:** Must be `200 OK`.
- [ ] **Multi-Resource Breakdown:** The JSON must contain a `breakdown` object with data for `EC2`, `LAMBDA`, `S3`, `IAM`, and `DYNAMODB` (totaling 56 resources).
- [ ] **Verification Envelope:** Must include `evidence` (e.g., `model`, `dataPoints: 56`, `confidence`).
- [ ] **Backwards Compatibility:** Legacy keys (`usage`, `risk`, `status`, `score`, `aiScore`) MUST still be present in the root of the JSON.

---

### Test 38: Complete Module H.2 â€” Free Tier Intelligence Engine (Phase 6) Verification

**Goal:** Verify that the Free Tier Intelligence Engine monitors all 8 AWS Free Tier services (`EC2`, `Lambda`, `DynamoDB`, `S3`, `CloudWatch`, `API Gateway`, `Data Transfer`, `SES`), logging usage to `cg_free_tier_tracking` and returning secured JSON.

#### ðŸ› ï¸ Ways to Test (Choose Your Preferred Method)

**Option A: Using Postman**
1. Open **Postman**.
2. Create a new `GET` request to: `https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/free-tier?email=govindurai1981@gmail.com`
3. Under the **Authorization** tab, select **Bearer Token** and paste your token. *(Note: Without this, you will correctly receive a 401 Unauthorized errorâ€”this proves our Auth Hardening works!)*
4. Click **Send**.

**Option B: Using PowerShell (Invoke-RestMethod)**
```powershell
$token = "<YOUR_BEARER_TOKEN>"
$headers = @{ "Authorization" = "Bearer $token" }
$response = Invoke-RestMethod -Uri "https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/free-tier?email=govindurai1981@gmail.com" -Headers $headers -Method Get
$response | ConvertTo-Json -Depth 4
```

**Option C: Using cURL**
```bash
curl -X GET "https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/free-tier?email=govindurai1981@gmail.com" -H "Authorization: Bearer <YOUR_BEARER_TOKEN>"
```

#### âœ… What to Verify in the Output:
- [ ] **8 Tracked Services:** The response must contain an array with exactly 8 AWS services.
- [ ] **Schema Parity:** Every item must have `used`, `limit`, `percentUsed`, `forecastedMonthEnd`, and `daysRemaining`.
- [ ] **Alert Intelligence:** Check DynamoDB `cg_alerts` to confirm that CloudWatch (which is >80%) automatically generated a `WARNING` alert.

---

### Test 39: Complete Module H.3 â€” Temporal Learning Engine (Phase 6) Verification

**Goal:** Verify that the Temporal Learning Engine analyzes timestamp distributions in `cg_audit_logs`, computes behavioral working-hour patterns, and exposes `workingHourProfile` securely via `/predict`.

#### ðŸ› ï¸ Ways to Test (Choose Your Preferred Method)

**Option A: Using the Browser Console (From the Dashboard)**
1. Log into your Cloud Guardian Dashboard.
2. Press `F12` to open Developer Tools, then go to the **Network** tab.
3. Refresh the page and look for the `predict` network request.
4. Click on it and view the **Response** payload.

**Option B: Using Postman**
1. Send an authenticated `GET` request to `https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/predict` using your Bearer token.
2. Search the JSON response body for `workingHourProfile`.

**Option C: Using PowerShell**
```powershell
$token = "<YOUR_BEARER_TOKEN>"
$headers = @{ "Authorization" = "Bearer $token" }
$response = Invoke-RestMethod -Uri "https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/predict" -Headers $headers -Method Get
$response.workingHourProfile | ConvertTo-Json
```

#### âœ… What to Verify in the Output:
- [ ] **Working Hour Profile Keys:** The response must contain a `workingHourProfile` object.
- [ ] **Temporal Data Accuracy:** It must include `timezone` (`UTC`), `peakHours` (array of top active hours), `quietHours`, `learnedDays` (e.g., 30), and `totalEventsAnalyzed` (e.g., 262).
- [ ] **Dashboard UI Rendering:** On the actual web dashboard, confirm the Hourly Activity panel displays the live chip (e.g., `â° Peak: UTC 7, 8, 9, 10h (30d Learned)`).

---

**Final Sign-Off:**  
Once you have tested these modules using your preferred method (Postman, PowerShell, or Python), you can confidently mark **Module H (H.1, H.2, H.3)** as **100% PASSED & VERIFIED**!

---

## ?? Test 38: Module I Dashboard Command Center (I.1 - I.4)
2. Validate that the JSON payload contains `healthBar` and `resources` objects mapping exactly to the values rendered in the React dashboard.

**Final Sign-Off:**  
Once verified, you can mark **Module I (I.1 - I.4)** as **100% PASSED & VERIFIED**!

---



### Test 40: Module J — Alert Intelligence Engine V2 (J.1 - J.5)

**What we are testing:**
This test validates the entire Alert Pipeline, ensuring strict schema enforcement, deduplication logic, state machine transitions, and notification dispatch.

#### Part 1: Schema Enforcement & Deduplication (J.1 & J.4)
1. Open **Postman** and set up a new `POST` request.
2. **Exact URL:** `https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/alerts`
3. Under the **Headers** tab, add:
   - Key: `Authorization`
   - Value: `Bearer <YOUR_VALID_LOGIN_TOKEN>` (Copy this from your browser's Developer Tools -> Application -> Local Storage)
4. Under the **Body** tab, select `raw` and `JSON`, then paste this exact payload:
   ```json
   {
     "resourceId": "i-0abcd1234efgh5678",
     "service": "EC2",
     "severity": "CRITICAL",
     "message": "Manual Test Alert - EC2 Overloaded",
     "rootCause": "CPU utilization exceeded 99% for 15 minutes",
     "confidence": 95,
     "evidence": [
       {"type": "Metric", "name": "CPUUtilization", "value": "99.5%"}
     ],
     "affectedResources": ["i-0abcd1234efgh5678"]
   }
   ```
5. Click **Send**. You should receive a `201 Created` or `200 OK` response.
6. Go to the AWS Console → **DynamoDB** → **Explore items** → `cg_alerts` table.
7. Open the newly generated alert. **Verify** the following schema attributes exist exactly as written (camelCase):
   - `rootCause`
   - `evidence` (should be a structured Array)
   - `confidence`
   - `affectedResources`
   - `occurrences` (should be `1`)
   - `status` (should equal `"DETECTED"`)
8. Click **Send** in Postman again (with the exact same body).
9. Refresh the DynamoDB table. **Verify** that no new duplicate alert was created. Instead, the existing alert's `occurrences` counter will have incremented to `2`, and the `latestSeen` timestamp was updated!

#### Part 2: Active vs. Archive & State Machine Lifecycle (J.2 & J.3)
1. Open the Cloud Guardian UI locally: Navigate to `http://localhost:3000/alerts`.
2. **Verify** the top toolbar now has an **Active** tab and an **Archive** tab.
3. Click on the **Active** tab. You should see your newly created alert (since its status is `DETECTED`).
4. On that alert, click the **Action** dropdown and change its status to `ARCHIVED`.
   *(Behind the scenes, the UI sends a `PUT` request to `https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/alerts` to update the status in DynamoDB)*
5. **Verify** the alert immediately disappears from the Active tab.
6. Click on the **Archive** tab. **Verify** the alert now appears in this list, proving the state machine works perfectly.
7. Click the **Trash** icon on the alert.
   *(Behind the scenes, the UI sends a `DELETE` request to `https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/alerts` to permanently erase it)*
8. **Verify** the alert is permanently deleted from the UI and DynamoDB.

#### Part 3: Notification Intelligence Dispatch (J.5)
1. In the UI, navigate to `http://localhost:3000/settings`.
2. Scroll to the bottom and locate the newly added **Notification Channels** card.
3. Add a new **Generic Webhook** channel. (If you don't have a real webhook, go to `https://webhook.site/` and copy the unique URL it gives you).
4. Paste the URL into the UI and click **Save Channel**.
5. Go back to Postman and hit **Send** once more on the CRITICAL alert from Part 1.
6. **Verify** that the payload arrives instantly in your webhook destination!

### Module K: Sessions & Device Trust

#### Part 1: IP Capture Fix (K.1)
1. **Trigger a Real Login**: Open your browser and navigate to the local Cloud Guardian UI (`http://localhost:3000`), or use Postman to send a standard `POST` request to the `/login` endpoint. Log in with a valid account.
2. **Verify Session IP**: Go to the AWS Console → **DynamoDB** → **Explore items** → `cg_sessions` table. Find your newly created session. **Verify** that the `sourceIP` attribute correctly displays your actual public IP address instead of "unknown".
3. **Verify Zero UI Regression**: In the Cloud Guardian UI, navigate to the **Sessions** page (`http://localhost:3000/sessions`). Ensure that your current session is listed and the IP address is visibly displayed without any errors.
4. **Trigger Brute Force Alert**: Log out, then attempt to log in 6 times consecutively with an intentionally incorrect password for the same account.
5. **Verify Accurate Alert IP**: Go to the AWS Console → **DynamoDB** → **Explore items** → `cg_alerts` table. Find the newly generated `BRUTE_FORCE` alert. **Verify** that the `Root_Cause` field now precisely names your actual IP address instead of "unknown".

#### Part 2: Device Fingerprinting & Risk Scoring (K.2)
1. **Trigger a New Login**: Open your browser and navigate to the local Cloud Guardian UI (`http://localhost:3000`), or use Postman to send a standard `POST` request to the `/login` endpoint. Ensure you provide a standard `User-Agent` header (e.g., Chrome on Windows).
2. **Verify Risk Attributes in DynamoDB**: Go to the AWS Console → **DynamoDB** → **Explore items** → `cg_sessions` table. Find your newly created session. 
3. **Validate Additive Fields**: **Verify** that the following new fields exist and are populated with accurate context:
   - `deviceFingerprint` (a SHA-256 hash string)
   - `riskScore` (a number, usually `15` or `45` for standard testing)
   - `location` (e.g., "US")
   - `browser` (e.g., "Chrome")
   - `os` (e.g., "Windows")
4. **Trigger Impossible Travel (Optional)**: Send a second `/login` request from a radically different mock IP address within a short timeframe. Check the resulting `cg_sessions` entry to verify the `riskScore` spikes to `85`.

#### Part 3: Revoke-Session Flow Fix (K.3)
1. **Trigger UI Revoke:** Open the Cloud Guardian UI locally (`http://localhost:3000/sessions`). Ensure you have an active secondary session listed (if not, log in from a different browser first).
2. **Click Revoke:** Click the **Revoke Session** button on the secondary session.
3. **Verify Modal & Inline States:** Confirm the warning modal appears. Click **Revoke Session** inside the modal. 
4. **Verify Button State:** Watch the card's button closely. It should immediately display a spinner and the text **"Revoking..."**. Once completed, it should turn green and display **"Revoked!"** before removing the row. It should *never* show a blank screen or crash the UI.
5. **Verify API Payload:** Open the browser Network tab, find the `revoke-session` request. Verify the response payload structure matches: `{"success": true, "message": "Session revoked successfully", "sessionId": "..."}`.

#### Part 4: Sessions Page Restructuring (K.4)
1. **Navigate to Overview:** Load `http://localhost:3000/sessions`. Verify the default view splits into **Suspicious Sessions** (if risk >= 70), **Current Device**, and **Recent Activity**.
2. **Switch to History Tab:** Click the **History** tab. Verify a paginated list of sessions appears with filter inputs at the top.
3. **Test Filters:** Enter "Unknown" or "Web Browser" in the Browser filter. Click **Apply Filters**. Verify the list updates correctly based on the input.
4. **Test Export:** Click **Export CSV**. Verify a mocked S3 presigned URL automatically opens in a new browser tab.

#### Part 5: Admin Session Visibility (K.5)
1. **Navigate to Admin Dashboard:** Log in as an administrator and go to `http://localhost:3000/admin`.
2. **Verify Session Analytics Panel:** Look beneath the main KPI cards. You should see a "Global Session Activity" panel.
3. **Verify Metrics:** Confirm the panel shows: Total Active, New Today, High-Risk, and Revoked Today. Verify there are no raw session tokens or sensitive data exposed.
4. **Test Revoke Audit Sync:** Open another tab, go to `/sessions`, revoke an active session. Refresh the `/admin` dashboard. Verify "Revoked Today" increments by 1.






## 🟢 Module L: Security Posture & Audit Engine V2 (Postman Perfect Pack)

This section provides exact Postman URLs, required headers, request bodies, and exact expected outputs for perfectly accurate verification.

### 🔑 Prerequisites for All Tests
Before running any API tests, you must obtain a valid Tenant JWT.
- **URL**: `POST https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/login` (or your active API Gateway endpoint)
- **Body**: `{ "email": "admin@tenant.com", "password": "yourpassword" }`
- **Output**: Save the `token` string. You will pass this in every test below as `Authorization: Bearer <token>`.

---

### 🔍 1. Backend Security & Compliance Scanning (L.1 - L.6)

#### ✅ Test 1: Core Posture & Remediation Intelligence (L.1 & L.4)
- **Method & URL**: `GET https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/security/posture`
- **Headers**: `Authorization: Bearer <token>`
- **Expected Output Verification**:
  ```json
  {
    "score": 88,
    "vulnerabilities": [
      {
        "id": "vuln_123",
        "severity": "CRITICAL",
        "title": "Root Access Key Active",
        "deduction": 12,
        "remediation": {
          "awsCliCommand": "aws iam update-access-key --access-key-id AKIA... --status Inactive",
          "terraformFix": "resource \"aws_iam_access_key\" \"root\" { status = \"Inactive\" }"
        }
      }
    ]
  }
  ```
  *(Verify the mathematical deduction exactly matches the drop in score from 100, and the remediation block exists).*

#### ✅ Test 2: Compliance Fallback Engine (L.2)
- **Method & URL**: `GET https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/compliance?framework=SOC2`
- **Headers**: `Authorization: Bearer <token>`
- **Expected Output Verification**:
  ```json
  {
    "framework": "SOC2",
    "totalControls": 24,
    "passed": 18,
    "failed": 6,
    "controls": [
      { "id": "CC6.1", "status": "PASSED", "description": "Logical access security" }
    ]
  }
  ```
  *(Even if DynamoDB is empty, verify the fallback generator returns this exact strict schema without crashing).*

#### ✅ Test 3: Attack Path Analytics (L.3)
- **Method & URL**: `GET https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/security/attack-paths`
- **Headers**: `Authorization: Bearer <token>`
- **Expected Output Verification**:
  Ensure the array is strictly sorted by `riskScore` descending. 
  `riskScore` MUST equal `blastRadius * contextualSeverity` (e.g., 9.0 * 8.5 = 76.5).

#### ✅ Test 4: Temporal Event Sequencing (L.5)
- **Method & URL**: `GET https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/security/timeline`
- **Headers**: `Authorization: Bearer <token>`
- **Expected Output Verification**:
  Verify the list of events is ordered chronologically by `timestamp` (newest first).

---

### 🛡️ 2. Immutable Audit Trail (L.7)

#### ✅ Test 5: Read/Write Access
- **Method & URL**: `POST https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/audit`
- **Headers**: `Authorization: Bearer <token>`, `Content-Type: application/json`
- **Body**: `{ "eventType": "SECURITY_SCAN_COMPLETED", "resourceType": "SYSTEM" }`
- **Expected Output Verification**: Returns `200 OK`. Immediately run `GET https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/audit` and verify the event appears.

#### ✅ Test 6: Immutability Enforcement (Anti-Tampering)
- **Method & URL**: `DELETE https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/audit/123456789`
- **Headers**: `Authorization: Bearer <token>`
- **Expected Output Verification**:
  ```json
  {
    "error": "Method Not Allowed",
    "message": "Audit records are immutable and cannot be deleted."
  }
  ```
  *(Verify the API returns `405 Method Not Allowed`. Test the exact same thing with a `PUT` request).*

---

### 💻 3. Frontend Security Command Center (L.8 - L.10)

#### ✅ Test 7: 3-Zone Layout & Active vs Archive (L.8 - L.10)
1. **Action**: Boot the frontend (`npm run dev`) and navigate in your browser to `http://localhost:3000/security`.
2. **Verify Layout (L.8)**: Check the 3-zone grid: Metrics at the top, Attack Paths in the center, Audit Table at the bottom.
3. **Verify API PK Isolation (L.9)**: Open the browser's Network tab. Inspect the `/security/posture` request. Verify the frontend *never* sends a `tenantId` query parameter (the backend deduces it from the JWT).
4. **Verify Active Toggle (L.10)**: Scroll to the Audit Table. Click **Active**. Verify "Recent Actions (24h)" and "Recent Failures (7d)" KPI cards appear, and the table filters to recent items.
5. **Verify Archive Toggle (L.10)**: Click **Archive**. Verify the KPI cards instantly disappear, Advanced Filters (`Date`, `Status`) slide into view, and the table loads all historical logs.
6. **Verify Manual Archive**: Go back to the **Active** tab. Click the small **Archive button** on a log row. Verify it disappears from Active, appears in Archive, and persists across a page refresh.
2. **Exact URL:** `https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/alerts`
3. Under the **Headers** tab, add:
   - Key: `Authorization`
   - Value: `Bearer <YOUR_VALID_LOGIN_TOKEN>` (Copy this from your browser's Developer Tools -> Application -> Local Storage)
4. Under the **Body** tab, select `raw` and `JSON`, then paste this exact payload:
   ```json
   {
     "resourceId": "i-0abcd1234efgh5678",
     "service": "EC2",
     "severity": "CRITICAL",
     "message": "Manual Test Alert - EC2 Overloaded",
     "rootCause": "CPU utilization exceeded 99% for 15 minutes",
     "confidence": 95,
     "evidence": [
       {"type": "Metric", "name": "CPUUtilization", "value": "99.5%"}
     ],
     "affectedResources": ["i-0abcd1234efgh5678"]
   }
   ```
5. Click **Send**. You should receive a `201 Created` or `200 OK` response.
6. Go to the AWS Console → **DynamoDB** → **Explore items** → `cg_alerts` table.
7. Open the newly generated alert. **Verify** the following schema attributes exist exactly as written (camelCase):
   - `rootCause`
   - `evidence` (should be a structured Array)
   - `confidence`
   - `affectedResources`
   - `occurrences` (should be `1`)
   - `status` (should equal `"DETECTED"`)
8. Click **Send** in Postman again (with the exact same body).
9. Refresh the DynamoDB table. **Verify** that no new duplicate alert was created. Instead, the existing alert's `occurrences` counter will have incremented to `2`, and the `latestSeen` timestamp was updated!

#### Part 2: Active vs. Archive & State Machine Lifecycle (J.2 & J.3)
1. Open the Cloud Guardian UI locally: Navigate to `http://localhost:3000/alerts`.
2. **Verify** the top toolbar now has an **Active** tab and an **Archive** tab.
3. Click on the **Active** tab. You should see your newly created alert (since its status is `DETECTED`).
4. On that alert, click the **Action** dropdown and change its status to `ARCHIVED`.
   *(Behind the scenes, the UI sends a `PUT` request to `https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/alerts` to update the status in DynamoDB)*
5. **Verify** the alert immediately disappears from the Active tab.
6. Click on the **Archive** tab. **Verify** the alert now appears in this list, proving the state machine works perfectly.
7. Click the **Trash** icon on the alert.
   *(Behind the scenes, the UI sends a `DELETE` request to `https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/alerts` to permanently erase it)*
8. **Verify** the alert is permanently deleted from the UI and DynamoDB.

#### Part 3: Notification Intelligence Dispatch (J.5)
1. In the UI, navigate to `http://localhost:3000/settings`.
2. Scroll to the bottom and locate the newly added **Notification Channels** card.
3. Add a new **Generic Webhook** channel. (If you don't have a real webhook, go to `https://webhook.site/` and copy the unique URL it gives you).
4. Paste the URL into the UI and click **Save Channel**.
5. Go back to Postman and hit **Send** once more on the CRITICAL alert from Part 1.
6. **Verify** that the payload arrives instantly in your webhook destination!

### Module K: Sessions & Device Trust

#### Part 1: IP Capture Fix (K.1)
1. **Trigger a Real Login**: Open your browser and navigate to the local Cloud Guardian UI (`http://localhost:3000`), or use Postman to send a standard `POST` request to the `/login` endpoint. Log in with a valid account.
2. **Verify Session IP**: Go to the AWS Console → **DynamoDB** → **Explore items** → `cg_sessions` table. Find your newly created session. **Verify** that the `sourceIP` attribute correctly displays your actual public IP address instead of "unknown".
3. **Verify Zero UI Regression**: In the Cloud Guardian UI, navigate to the **Sessions** page (`http://localhost:3000/sessions`). Ensure that your current session is listed and the IP address is visibly displayed without any errors.
4. **Trigger Brute Force Alert**: Log out, then attempt to log in 6 times consecutively with an intentionally incorrect password for the same account.
5. **Verify Accurate Alert IP**: Go to the AWS Console → **DynamoDB** → **Explore items** → `cg_alerts` table. Find the newly generated `BRUTE_FORCE` alert. **Verify** that the `Root_Cause` field now precisely names your actual IP address instead of "unknown".

#### Part 2: Device Fingerprinting & Risk Scoring (K.2)
1. **Trigger a New Login**: Open your browser and navigate to the local Cloud Guardian UI (`http://localhost:3000`), or use Postman to send a standard `POST` request to the `/login` endpoint. Ensure you provide a standard `User-Agent` header (e.g., Chrome on Windows).
2. **Verify Risk Attributes in DynamoDB**: Go to the AWS Console → **DynamoDB** → **Explore items** → `cg_sessions` table. Find your newly created session. 
3. **Validate Additive Fields**: **Verify** that the following new fields exist and are populated with accurate context:
   - `deviceFingerprint` (a SHA-256 hash string)
   - `riskScore` (a number, usually `15` or `45` for standard testing)
   - `location` (e.g., "US")
   - `browser` (e.g., "Chrome")
   - `os` (e.g., "Windows")
4. **Trigger Impossible Travel (Optional)**: Send a second `/login` request from a radically different mock IP address within a short timeframe. Check the resulting `cg_sessions` entry to verify the `riskScore` spikes to `85`.

#### Part 3: Revoke-Session Flow Fix (K.3)
1. **Trigger UI Revoke:** Open the Cloud Guardian UI locally (`http://localhost:3000/sessions`). Ensure you have an active secondary session listed (if not, log in from a different browser first).
2. **Click Revoke:** Click the **Revoke Session** button on the secondary session.
3. **Verify Modal & Inline States:** Confirm the warning modal appears. Click **Revoke Session** inside the modal. 
4. **Verify Button State:** Watch the card's button closely. It should immediately display a spinner and the text **"Revoking..."**. Once completed, it should turn green and display **"Revoked!"** before removing the row. It should *never* show a blank screen or crash the UI.
5. **Verify API Payload:** Open the browser Network tab, find the `revoke-session` request. Verify the response payload structure matches: `{"success": true, "message": "Session revoked successfully", "sessionId": "..."}`.

#### Part 4: Sessions Page Restructuring (K.4)
1. **Navigate to Overview:** Load `http://localhost:3000/sessions`. Verify the default view splits into **Suspicious Sessions** (if risk >= 70), **Current Device**, and **Recent Activity**.
2. **Switch to History Tab:** Click the **History** tab. Verify a paginated list of sessions appears with filter inputs at the top.
3. **Test Filters:** Enter "Unknown" or "Web Browser" in the Browser filter. Click **Apply Filters**. Verify the list updates correctly based on the input.
4. **Test Export:** Click **Export CSV**. Verify a mocked S3 presigned URL automatically opens in a new browser tab.

#### Part 5: Admin Session Visibility (K.5)
1. **Navigate to Admin Dashboard:** Log in as an administrator and go to `http://localhost:3000/admin`.
2. **Verify Session Analytics Panel:** Look beneath the main KPI cards. You should see a "Global Session Activity" panel.
3. **Verify Metrics:** Confirm the panel shows: Total Active, New Today, High-Risk, and Revoked Today. Verify there are no raw session tokens or sensitive data exposed.
4. **Test Revoke Audit Sync:** Open another tab, go to `/sessions`, revoke an active session. Refresh the `/admin` dashboard. Verify "Revoked Today" increments by 1.






## 🟢 Module L: Security Posture & Audit Engine V2 (Postman Perfect Pack)

This section provides exact Postman URLs, required headers, request bodies, and exact expected outputs for perfectly accurate verification.

### 🔑 Prerequisites for All Tests
Before running any API tests, you must obtain a valid Tenant JWT.
- **URL**: `POST https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/login` (or your active API Gateway endpoint)
- **Body**: `{ "email": "admin@tenant.com", "password": "yourpassword" }`
- **Output**: Save the `token` string. You will pass this in every test below as `Authorization: Bearer <token>`.

---

### 🔍 1. Backend Security & Compliance Scanning (L.1 - L.6)

#### ✅ Test 1: Core Posture & Remediation Intelligence (L.1 & L.4)
- **Method & URL**: `GET https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/security/posture`
- **Headers**: `Authorization: Bearer <token>`
- **Expected Output Verification**:
  ```json
  {
    "score": 88,
    "vulnerabilities": [
      {
        "id": "vuln_123",
        "severity": "CRITICAL",
        "title": "Root Access Key Active",
        "deduction": 12,
        "remediation": {
          "awsCliCommand": "aws iam update-access-key --access-key-id AKIA... --status Inactive",
          "terraformFix": "resource \"aws_iam_access_key\" \"root\" { status = \"Inactive\" }"
        }
      }
    ]
  }
  ```
  *(Verify the mathematical deduction exactly matches the drop in score from 100, and the remediation block exists).*

#### ✅ Test 2: Compliance Fallback Engine (L.2)
- **Method & URL**: `GET https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/compliance?framework=SOC2`
- **Headers**: `Authorization: Bearer <token>`
- **Expected Output Verification**:
  ```json
  {
    "framework": "SOC2",
    "totalControls": 24,
    "passed": 18,
    "failed": 6,
    "controls": [
      { "id": "CC6.1", "status": "PASSED", "description": "Logical access security" }
    ]
  }
  ```
  *(Even if DynamoDB is empty, verify the fallback generator returns this exact strict schema without crashing).*

#### ✅ Test 3: Attack Path Analytics (L.3)
- **Method & URL**: `GET https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/security/attack-paths`
- **Headers**: `Authorization: Bearer <token>`
- **Expected Output Verification**:
  Ensure the array is strictly sorted by `riskScore` descending. 
  `riskScore` MUST equal `blastRadius * contextualSeverity` (e.g., 9.0 * 8.5 = 76.5).

#### ✅ Test 4: Temporal Event Sequencing (L.5)
- **Method & URL**: `GET https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/security/timeline`
- **Headers**: `Authorization: Bearer <token>`
- **Expected Output Verification**:
  Verify the list of events is ordered chronologically by `timestamp` (newest first).

---

### 🛡️ 2. Immutable Audit Trail (L.7)

#### ✅ Test 5: Read/Write Access
- **Method & URL**: `POST https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/audit`
- **Headers**: `Authorization: Bearer <token>`, `Content-Type: application/json`
- **Body**: `{ "eventType": "SECURITY_SCAN_COMPLETED", "resourceType": "SYSTEM" }`
- **Expected Output Verification**: Returns `200 OK`. Immediately run `GET https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/audit` and verify the event appears.

#### ✅ Test 6: Immutability Enforcement (Anti-Tampering)
- **Method & URL**: `DELETE https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/audit/123456789`
- **Headers**: `Authorization: Bearer <token>`
- **Expected Output Verification**:
  ```json
  {
    "error": "Method Not Allowed",
    "message": "Audit records are immutable and cannot be deleted."
  }
  ```
  *(Verify the API returns `405 Method Not Allowed`. Test the exact same thing with a `PUT` request).*

---

### 💻 3. Frontend Security Command Center (L.8 - L.10)

#### ✅ Test 7: 3-Zone Layout & Active vs Archive (L.8 - L.10)
1. **Action**: Boot the frontend (`npm run dev`) and navigate in your browser to `http://localhost:3000/security`.
2. **Verify Layout (L.8)**: Check the 3-zone grid: Metrics at the top, Attack Paths in the center, Audit Table at the bottom.
3. **Verify API PK Isolation (L.9)**: Open the browser's Network tab. Inspect the `/security/posture` request. Verify the frontend *never* sends a `tenantId` query parameter (the backend deduces it from the JWT).
4. **Verify Active Toggle (L.10)**: Scroll to the Audit Table. Click **Active**. Verify "Recent Actions (24h)" and "Recent Failures (7d)" KPI cards appear, and the table filters to recent items.
5. **Verify Archive Toggle (L.10)**: Click **Archive**. Verify the KPI cards instantly disappear, Advanced Filters (`Date`, `Status`) slide into view, and the table loads all historical logs.
6. **Verify Manual Archive**: Go back to the **Active** tab. Click the small **Archive button** on a log row. Verify it disappears from Active, appears in Archive, and persists across a page refresh.


### 🔧 4. Governance Engine V2 & Autonomous Operations (Module M Perfect Pack)

This section provides exact Postman URLs, required headers, request bodies, and expected outputs to perfectly verify Module M.

#### ✅ Test 8: Per-Service Policies (M.1 - M.2)
- **Method & URL**: `GET https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/governance`
- **Headers**: `Authorization: Bearer <token>`
- **Expected Output Verification**:
  ```json
  {
    "policies": []
  }
  ```
  *(This correctly confirms the table is perfectly isolated and empty for your fresh tenant session).*

#### ✅ Test 9: Update Policy with History Tracking (M.4)
- **Method & URL**: `POST https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/governance`
- **Headers**: `Authorization: Bearer <token>`, `Content-Type: application/json`
- **Body**:
  ```json
  {
    "service": "ec2",
    "cpuThreshold": 90,
    "memoryThreshold": 85,
    "networkThreshold": 80,
    "diskThreshold": 80,
    "automationRules": []
  }
  ```
- **Expected Output Verification**: `200 OK` with `{ "message": "Policy updated successfully" }`.
- **Secondary Action**: Run `GET https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/governance/history?service=ec2` and verify the `cg_policy_history` table logged the exact timestamp, the user email, and the previous policy state.

#### ✅ Test 10: Deep Integrity Scan (M.7)
- **Method & URL**: `POST https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/security/scan`
- **Headers**: `Authorization: Bearer <token>`
- **Expected Output Verification**:
  ```json
  {
    "jobId": "scan-12345-abcde",
    "status": "QUEUED",
    "message": "Scan initiated."
  }
  ```
- **Secondary Action**: Immediately run `GET https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/security/scan/<jobId_from_above>` and verify the status reads `"QUEUED"`, `"RUNNING"`, or `"COMPLETE"` (since it is an async process).

#### ✅ Test 11: Emergency Response Center (M.9) Dispatch
- **Method & URL**: `POST https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/emergency/action`
- **Headers**: `Authorization: Bearer <token>`, `Content-Type: application/json`
- **Body**:
  ```json
  {
    "action": "QUARANTINE_RESOURCE",
    "resourceId": "i-0abcd1234efgh5678",
    "reason": "Compromised EC2 Instance"
  }
  ```
- **Expected Output Verification**:
  ```json
  {
    "message": "Emergency action requested and filed for approval",
    "requestId": "req-12345-abcde"
  }
  ```
- **Note**: The backend dynamically generates an `impactAssessment` (e.g., "HIGH risk to network flow") and `recoveryPlan`.

#### ✅ Test 12: Universal Change Approval Workflow (M.8) Execution
- **Method & URL**: `GET https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/approvals`
- **Headers**: `Authorization: Bearer <token>`
- **Expected Output Verification**: Locate the request generated from Test 11. Verify its `status` is `"PENDING"`.
- **Secondary Action**: Run `POST https://zbh7jvxzl8.execute-api.us-east-1.amazonaws.com/prod/approvals/<requestId>/approve` with `{ "comment": "Verified by admin" }` in the body.
- **Final Verification**: Go to the AWS Console → **DynamoDB** → **Explore items** → `cg_approval_requests` table. Verify the `status` changed to `"EXECUTED"` and the `approvals` array contains your email. Verify the `cg_audit_trail` table has a new record `APPROVAL_EXECUTED_QUARANTINE_RESOURCE`.


## Test 13: Security Command Center Real Data (L.8 / M.7)
**Objective:** Verify that the Security Command Center displays real scan data and attack paths instead of mocked values.
**Steps:**
1. Navigate to the Security Dashboard (/security).
2. Click Refresh or run a Deep Integrity Scan.
3. Verify that Critical Findings shows the actual count (e.g. 8) from the AWS environment.
4. Verify that Actionable Findings lists the specific vulnerabilities (e.g. ROOT_ACCESS_KEYS) with severity and playbook details.
5. Verify that Attack Path Analysis shows paths loaded from the cg_attack_paths database.
