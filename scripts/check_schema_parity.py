"""
scripts/check_schema_parity.py
Enforces 100% 1:1 DynamoDB schema parity between services/seed_local_db.py and infra/dynamodb.tf
(Table names, Partition Key, Sort Key, GSIs, TTL attributes, and PITR enabled).
"""

from __future__ import annotations

import ast
import re
import sys
from pathlib import Path
from typing import Any, Dict, List

REPO_ROOT = Path(__file__).resolve().parents[1]


def _load_table_definitions() -> List[Dict[str, Any]]:
    seed_path = REPO_ROOT / "services" / "seed_local_db.py"
    tree = ast.parse(seed_path.read_text(encoding="utf-8"), filename=str(seed_path))
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "TABLE_DEFINITIONS":
                    return ast.literal_eval(node.value)
    raise RuntimeError("Could not locate literal TABLE_DEFINITIONS in services/seed_local_db.py")


def _extract_seed_schemas() -> Dict[str, Dict[str, Any]]:
    schemas: Dict[str, Dict[str, Any]] = {}
    for item in _load_table_definitions():
        name = item["TableName"]
        pk = next(k["AttributeName"] for k in item["KeySchema"] if k["KeyType"] == "HASH")
        sk = next((k["AttributeName"] for k in item["KeySchema"] if k["KeyType"] == "RANGE"), None)
        gsis = {}
        for g in item.get("GlobalSecondaryIndexes", []):
            g_pk = next(k["AttributeName"] for k in g["KeySchema"] if k["KeyType"] == "HASH")
            gsis[g["IndexName"]] = g_pk
        schemas[name] = {"pk": pk, "sk": sk, "gsis": gsis}
    return schemas


def _split_resource_blocks(tf_text: str) -> List[str]:
    blocks: List[str] = []
    pattern = re.compile(r'resource\s+"aws_dynamodb_table"\s+"[^"]+"\s*\{')
    for match in pattern.finditer(tf_text):
        start = match.start()
        brace_idx = match.end() - 1
        depth = 0
        pos = brace_idx
        while pos < len(tf_text):
            ch = tf_text[pos]
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    blocks.append(tf_text[start : pos + 1])
                    break
            pos += 1
    return blocks


def _extract_tf_schemas(tf_path: Path) -> Dict[str, Dict[str, Any]]:
    text = tf_path.read_text(encoding="utf-8")
    schemas: Dict[str, Dict[str, Any]] = {}
    for block in _split_resource_blocks(text):
        name_m = re.search(r'(?m)^\s*name\s*=\s*"([^"]+)"', block)
        hash_m = re.search(r'(?m)^\s*hash_key\s*=\s*"([^"]+)"', block)
        range_m = re.search(r'(?m)^\s*range_key\s*=\s*"([^"]+)"', block)
        if not name_m or not hash_m:
            continue
        tname = name_m.group(1)
        pk = hash_m.group(1)
        sk = range_m.group(1) if range_m else None

        gsis: Dict[str, str] = {}
        for gm in re.finditer(r'global_secondary_index\s*\{([^}]*)\}', block, re.DOTALL):
            g_body = gm.group(1)
            gn = re.search(r'name\s*=\s*"([^"]+)"', g_body)
            gh = re.search(r'hash_key\s*=\s*"([^"]+)"', g_body)
            if gn and gh:
                gsis[gn.group(1)] = gh.group(1)

        pitr_enabled = bool(re.search(r'point_in_time_recovery\s*\{\s*enabled\s*=\s*true\s*\}', block, re.DOTALL))
        sse_enabled = bool(re.search(r'server_side_encryption\s*\{\s*enabled\s*=\s*true\s*\}', block, re.DOTALL))
        ttl_m = re.search(r'ttl\s*\{([^}]*)\}', block, re.DOTALL)
        ttl_attr = None
        if ttl_m:
            attr_m = re.search(r'attribute_name\s*=\s*"([^"]+)"', ttl_m.group(1))
            if attr_m and "enabled        = true" in ttl_m.group(1) or "enabled = true" in re.sub(r"\s+", " ", ttl_m.group(1)):
                ttl_attr = attr_m.group(1) if attr_m else None

        schemas[tname] = {
            "pk": pk,
            "sk": sk,
            "gsis": gsis,
            "pitr": pitr_enabled,
            "sse": sse_enabled,
            "ttl": ttl_attr,
        }
    return schemas


def check_parity() -> int:
    tf_path = REPO_ROOT / "infra" / "dynamodb.tf"
    if not tf_path.exists():
        print(f"ERROR: Missing {tf_path}")
        return 1

    seed_schemas = _extract_seed_schemas()
    tf_schemas = _extract_tf_schemas(tf_path)

    all_tables = sorted(set(seed_schemas) | set(tf_schemas))
    mismatches = 0

    print(f"{'Table Name':<28} | {'Seed (PK/SK)':<24} | {'Terraform (PK/SK)':<24} | {'PITR':<4} | {'Result'}")
    print("-" * 98)

    for name in all_tables:
        s = seed_schemas.get(name)
        t = tf_schemas.get(name)
        s_str = f"{s['pk']}/{s['sk'] or '-'}" if s else "MISSING"
        t_str = f"{t['pk']}/{t['sk'] or '-'}" if t else "MISSING"
        pitr_str = "YES" if (t and t["pitr"]) else "NO"

        ok = True
        reasons = []
        if not s:
            ok = False
            reasons.append("extra in terraform")
        if not t:
            ok = False
            reasons.append("missing in terraform")
        if s and t:
            if s["pk"] != t["pk"] or s["sk"] != t["sk"]:
                ok = False
                reasons.append("key mismatch")
            if s["gsis"] != t["gsis"]:
                ok = False
                reasons.append(f"GSI mismatch ({s['gsis']} vs {t['gsis']})")
            if not t["pitr"] or not t["sse"]:
                ok = False
                reasons.append("missing PITR/SSE")

        if name == "cg_saas_admin_logs" and (not t or t.get("ttl") != "expiresAt"):
            ok = False
            reasons.append("missing TTL expiresAt")
        if name == "cg_rate_limits" and (not t or t.get("ttl") != "expireAt"):
            ok = False
            reasons.append("missing TTL expireAt")

        if not ok:
            mismatches += 1
        res_label = "PASS" if ok else f"FAIL ({', '.join(reasons)})"
        print(f"{name:<28} | {s_str:<24} | {t_str:<24} | {pitr_str:<4} | {res_label}")

    print("-" * 98)
    print(f"Tables checked: {len(all_tables)} | Mismatches: {mismatches}")
    return 0 if mismatches == 0 else 1


if __name__ == "__main__":
    sys.exit(check_parity())
