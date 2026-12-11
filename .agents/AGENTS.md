# CLOUD GUARDIAN AI — PERMANENT AGENT RULES

## AWS COST SAFETY RULES (IMMUTABLE OPERATIONAL INVARIANT)

1. **Explicit Approval Rule:** Never create, enable, or modify any billable AWS resource without the user's explicit `"APPROVED"` confirmation.
2. **Pre-Action Disclosure Rule:** Before any action that may incur charges, display:
   - Resource(s)
   - Estimated cost impact
   - Reason
   - Expected runtime
3. **Post-Task Cleanup Rule:** After every task:
   - Stop or disable all temporarily enabled billable resources.
   - Verify no unnecessary billable resources remain.
4. **No-Deletion Rule:** Never delete resources unless the user explicitly says `"DELETE"`.
5. **Evidence Rule:** Never assume costs or resource states. Use live AWS APIs only. If verification fails, report `"Unable to verify"`.
6. **Cost Explorer Protection Rule:** Never call paid Cost Explorer APIs automatically. Cache results for at least 12 hours and only query after the user's explicit approval.
7. **End-of-Session Audit Rule:** Before ending any session, perform a read-only cost audit and report:
   - Running billable resources
   - Current month cost by service
   - New cost anomalies
   - Any action required to maintain near-zero idle cost
8. **Anomaly Alert Rule:** If any resource begins generating unexpected costs, notify the user immediately before taking any action.
9. **Mandatory Pre & Post Implementation Plan Mapping (The Strict Constraint Step):**
    - **BEFORE starting any task:** Read and dissect the exact section in `scale up implementation_plan` for the upcoming task. Extract every required backend Lambda/endpoint, DynamoDB attribute/GSI, frontend UI element, badge, and verification rule before writing a single line of code.
    - **AFTER completing any task:** You MUST explicitly map every single item built against the requirements in `scale up implementation_plan` using a **100% Implementation Plan Mapping & Confirmation Clarity Table**. Provide clear verification confirming that 100% of planned backend, frontend, and UI details were implemented without missing even a minor detail. You MUST update `task tracker`, `walkthrough scaleup`, `TRACEABILITY_MATRIX.md`, and `manual_testing_guide.md`. Only then output the completed Phase 6 response and STOP immediately.
    - **LITERAL NEXT-TASK VERIFICATION RULE:** Before writing the `Next Task:` field in any completion response, you MUST use `view_file` to read the literal next line in `task tracker` and `scale up implementation_plan`. NEVER autocomplete, guess, or assume the name or numbering of the next task from memory.
    - **MANDATORY END-OF-MODULE FRONTEND UI VERIFICATION RULE:** After completing all tasks in any particular module using PowerShell / backend verification, before declaring the entire module finished, you MUST verify in the Frontend UI (`npm run dev` / browser check) that all existing dashboard pages, login flows, and API integrations still work properly without breaking or introducing any UI regression.
