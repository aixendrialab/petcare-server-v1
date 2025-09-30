#!/usr/bin/env python3
"""
HTTP integration runner that executes a YAML plan against a *real* running server.

Usage:
  python tests/http_runner.py --spec tests/specs/pet_app_full.yaml --env .env
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, Optional, List, Iterable

import httpx
import jmespath
import yaml
from dotenv import load_dotenv

# Optional DB reset (only if 'reset.sql' is present in the spec and DATABASE_URL/TEST_DATABASE_URL is set)
try:
    import psycopg
except Exception:  # pragma: no cover
    psycopg = None

# ---------------------------------------------------------------------------

VAR_PATTERN = re.compile(r"{{\s*([a-zA-Z_][a-zA-Z0-9_.-]*)\s*}}")

@dataclass
class RunnerCtx:
    base_url: str
    headers: Dict[str, str] = field(default_factory=dict)
    vars: Dict[str, Any] = field(default_factory=dict)

# ----------------------- utilities -----------------------------------------

def _substitute(obj: Any, vars: Dict[str, Any]) -> Any:
    """Recursively substitute {{var}} in strings within dict/list/str."""
    if isinstance(obj, str):
        def repl(m):
            key = m.group(1)
            if key not in vars:
                raise KeyError(f"Missing variable '{key}' for template substitution")
            return str(vars[key])
        return VAR_PATTERN.sub(repl, obj)
    if isinstance(obj, list):
        return [_substitute(x, vars) for x in obj]
    if isinstance(obj, dict):
        return {k: _substitute(v, vars) for k, v in obj.items()}
    return obj

def _json_equals(a, b) -> bool:
    # Deep, order-insensitive for dicts; order-sensitive for lists
    if isinstance(a, dict) and isinstance(b, dict):
        if set(a.keys()) != set(b.keys()):
            return False
        return all(_json_equals(a[k], b[k]) for k in a.keys())
    if isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            return False
        return all(_json_equals(x, y) for x, y in zip(a, b))
    return a == b

def _json_contains(superset, subset) -> bool:
    # Deep subset check: 'subset' structure/values must be present in 'superset'
    if isinstance(subset, dict):
        if not isinstance(superset, dict):
            return False
        for k, v in subset.items():
            if k not in superset or not _json_contains(superset[k], v):
                return False
        return True
    if isinstance(subset, list):
        # By default: same length & order (you can tune as needed)
        if not isinstance(superset, list) or len(subset) != len(superset):
            if not isinstance(superset, list):
                return False
            if len(subset) > len(superset):
                return False
            # allow subset length <= superset and check each subset item at same index
            return all(_json_contains(superset[i], subset[i]) for i in range(len(subset)))
        return all(_json_contains(x, y) for x, y in zip(superset, subset))
    return superset == subset

def _assert_json(json_obj: Any, checks: List[dict]) -> None:
    """JMESPath assertions block: [{jmes: 'path', equals|exists|not_exists: ...}, ...]"""
    for i, check in enumerate(checks, 1):
        expr = check.get("jmes")
        if not expr:
            raise AssertionError(f"check #{i} missing 'jmes'")
        value = jmespath.search(expr, json_obj)
        if check.get("exists") is True and value is None:
            raise AssertionError(f"check #{i}: expected '{expr}' to exist")
        if check.get("not_exists") is True and value is not None:
            raise AssertionError(f"check #{i}: expected '{expr}' to be absent")
        if "equals" in check and value != check["equals"]:
            raise AssertionError(f"check #{i}: '{expr}' value {value!r} != {check['equals']!r}")

def _save_vars_from_json(json_obj: Any, save: dict, out_vars: Dict[str, Any]) -> None:
    for name, expr in save.items():
        out_vars[name] = jmespath.search(expr, json_obj)

def _maybe_reset_db(spec_dir: Path, reset_sql_path: Optional[str]) -> None:
    if not reset_sql_path:
        return
    if psycopg is None:
        raise RuntimeError("psycopg is not installed but 'reset.sql' was provided in the spec.")
    db_url = os.getenv("TEST_DATABASE_URL") or os.getenv("DATABASE_URL")
    if not db_url:
        raise RuntimeError("DATABASE_URL/TEST_DATABASE_URL not set for DB reset.")
    sql_file = (spec_dir / reset_sql_path).resolve() if not Path(reset_sql_path).is_absolute() else Path(reset_sql_path)
    if not sql_file.exists():
        raise FileNotFoundError(f"reset.sql not found: {sql_file}")
    print(f"↻ Reset DB using {sql_file}")
    sql = sql_file.read_text(encoding="utf-8")
    # Run as a single script
    with psycopg.connect(db_url) as conn:
        with conn.cursor() as cur:
            cur.execute(sql)
        conn.commit()

# ----------------------- core runner ---------------------------------------

def run_spec(spec_path: str, env_path: Optional[str]) -> None:
    spec_file = Path(spec_path).resolve()
    spec_dir = spec_file.parent

    if env_path and os.path.exists(env_path):
        load_dotenv(env_path)

    with open(spec_file, "r", encoding="utf-8") as f:
        spec = yaml.safe_load(f)

    base_url = spec.get("base_url") or os.getenv("PUBLIC_BASE") or "http://127.0.0.1:8000"
    timeout_s = float(spec.get("timeout_s", 10))
    default_headers = {k: str(v) for k, v in (spec.get("default_headers") or {}).items()}

    ctx = RunnerCtx(base_url=base_url, headers=default_headers, vars={})

    # Seed vars from env first, then spec.vars overrides
    ctx.vars.update(os.environ)
    for k, v in (spec.get("vars") or {}).items():
        ctx.vars[k] = v

    # Optional DB reset
    reset_sql = (spec.get("reset") or {}).get("sql")
    if reset_sql:
        _maybe_reset_db(spec_dir, reset_sql)

    client = httpx.Client(timeout=timeout_s, follow_redirects=True)

    try:
        # Optional auth flow (can be a single dict or a list of steps)
        if "auth" in spec and spec["auth"]:
            print("🔐 auth flow")
            auth_steps = spec["auth"]
            if isinstance(auth_steps, dict):
                auth_steps = [auth_steps]
            for step in auth_steps:
                _exec_step(client, ctx, step)

        # Main steps
        steps: Iterable[dict] = spec.get("steps", [])
        for idx, step in enumerate(steps, 1):
            title = step.get("name") or f"{step.get('method','GET')} {step.get('path','')}"
            print(f"▶ step {idx}: {title}")
            _exec_step(client, ctx, step)

        print("\n✅ ALL STEPS PASSED")

    finally:
        client.close()

def _exec_step(client: httpx.Client, ctx: RunnerCtx, raw_step: dict) -> None:
    # 1) substitute variables in the whole step
    step = _substitute(raw_step, ctx.vars)

    method = step.get("method", "GET").upper()
    path = step["path"]
    url = path if str(path).startswith("http") else f"{ctx.base_url}{path}"
    body = step.get("json")
    expect_codes = set(int(x) for x in (step.get("expect") or [200]))

    # 2) headers (global + per-step)
    headers = dict(ctx.headers)
    for k, v in (step.get("headers") or {}).items():
        headers[k] = str(v)

    # 3) sleep/delay (optional)
    if "sleep_s" in step:
        time.sleep(float(step["sleep_s"]))

    # 4) send request
    resp = client.request(method, url, headers=headers, json=body)

    # 5) status code check
    if resp.status_code not in expect_codes:
        snippet = resp.text[:1800]
        raise AssertionError(f"{method} {url} -> HTTP {resp.status_code} (expected {sorted(expect_codes)}):\n{snippet}")

    # 6) parse json when appropriate
    resp_json: Optional[Any] = None
    ctype = resp.headers.get("content-type", "")
    if "application/json" in ctype or step.get("parse_json", True):
        try:
            resp_json = resp.json()
        except json.JSONDecodeError:
            resp_json = None

    # 7) variable capture
    if resp_json is not None and "save" in step:
        _save_vars_from_json(resp_json, step["save"], ctx.vars)

    # 8) exact / subset JSON expectations
    if resp_json is not None and "expect_json" in step:
        expected = _substitute(step["expect_json"], ctx.vars)
        if not _json_equals(resp_json, expected):
            raise AssertionError(
                "expected exact JSON:\n"
                + json.dumps(expected, indent=2)
                + "\nbut got:\n"
                + json.dumps(resp_json, indent=2)
            )

    if resp_json is not None and "expect_json_subset" in step:
        expected_subset = _substitute(step["expect_json_subset"], ctx.vars)
        if not _json_contains(resp_json, expected_subset):
            raise AssertionError(
                "expected JSON to contain subset:\n"
                + json.dumps(expected_subset, indent=2)
                + "\nbut got:\n"
                + json.dumps(resp_json, indent=2)
            )

    # 9) JMESPath assertions
    if resp_json is not None and "assert" in step:
        _assert_json(resp_json, step["assert"])

    # 10) capture Bearer token automatically if asked
    if resp_json is not None and step.get("capture_token", False):
        token = jmespath.search("token || access_token", resp_json)
        if token:
            ctx.headers["Authorization"] = f"Bearer {token}"
            ctx.vars["Authorization"] = ctx.headers["Authorization"]

    # 11) optional pretty print
    if step.get("print", False):
        try:
            print(json.dumps(resp_json if resp_json is not None else resp.text, indent=2))
        except Exception:
            print(resp.text)

# ----------------------- cli -----------------------------------------------

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True, help="YAML test plan path")
    ap.add_argument("--env", default=None, help="Path to .env (optional)")
    args = ap.parse_args()
    try:
        run_spec(args.spec, args.env)
    except Exception as e:
        print(f"\n❌ FAILED: {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
