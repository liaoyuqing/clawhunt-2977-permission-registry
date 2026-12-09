#!/usr/bin/env python
"""一键取证：逐条 AC 跑真实命令，写 reports/acN-*.log 与 reports/summary.json。

用法：
    python scripts/run_evidence.py        # 生成证据
    python scripts/run_evidence.py -v     # 同时打印每个用例的尾部输出

退出码：0 = 所有用例通过；1 = 有失败（summary.json 里逐条可见）。
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
REPORTS_DIR = REPO_ROOT / "reports"

TAIL_LINES = 25


@dataclass
class Command:
    argv: list[str]
    expected_rc: int = 0
    env: dict[str, str] = field(default_factory=dict)


@dataclass
class Case:
    case_id: str
    slug: str
    title: str
    commands: list[Command]

    @property
    def log_name(self) -> str:
        return f"{self.case_id}-{self.slug}.log"


def pytest_case(case_id: str, slug: str, title: str, test_file: str, extra: list[Command] | None = None) -> Case:
    return Case(
        case_id=case_id,
        slug=slug,
        title=title,
        commands=[Command(["-m", "pytest", test_file, "-q", "-s"]), *(extra or [])],
    )


CASES: list[Case] = [
    pytest_case(
        "ac1",
        "seed-36",
        "AC1 seed -> exactly 36 permissions, every code matches the naming regex",
        "tests/test_ac1_seed.py",
    ),
    pytest_case(
        "ac2",
        "lint-undeclared",
        "AC2 undeclared route -> lint exits non-zero and lists the route",
        "tests/test_ac2_lint.py",
        [
            Command(
                ["-m", "app.permissions.lint"],
                expected_rc=1,
                env={"PERMISSION_LINT_SELFTEST": "1"},
            ),
        ],
    ),
    pytest_case(
        "ac3",
        "drift-warning",
        "AC3 db-only permission -> WARNING in startup log, record kept",
        "tests/test_ac3_drift.py",
        [Command(["scripts/demo_drift_startup.py"])],
    ),
    pytest_case(
        "ac4",
        "readme-table",
        "AC4 README table has code/name/sensitive columns with 36 rows",
        "tests/test_ac4_readme.py",
        [Command(["scripts/gen_readme_table.py", "--check"])],
    ),
    pytest_case(
        "ac5",
        "authz",
        "Extra: require_permission returns 403 and sensitive codes need step-up",
        "tests/test_ac5_authz.py",
    ),
    Case(
        case_id="suite",
        slug="all-pytest",
        title="Full pytest suite (SQLite, no PostgreSQL needed)",
        commands=[Command(["-m", "pytest", "-q"])],
    ),
]


def build_env(overrides: dict[str, str]) -> dict[str, str]:
    env = dict(os.environ)
    env.pop("PERMISSION_LINT_SELFTEST", None)
    env["PYTHONPATH"] = str(REPO_ROOT)
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUTF8"] = "1"
    env.update(overrides)
    return env


def run_case(case: Case) -> dict[str, object]:
    chunks: list[str] = []
    command_records: list[dict[str, object]] = []
    ok = True
    for command in case.commands:
        argv = [sys.executable, *command.argv]
        printable = "python " + " ".join(command.argv)
        proc = subprocess.run(
            argv,
            cwd=str(REPO_ROOT),
            env=build_env(command.env),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if command.env:
            printable += "    # env " + " ".join(f"{k}={v}" for k, v in sorted(command.env.items()))
        matched = proc.returncode == command.expected_rc
        ok = ok and matched
        chunks.append(f"$ {printable}")
        if proc.stdout:
            chunks.append(proc.stdout.rstrip())
        if proc.stderr.strip():
            chunks.append("[stderr]");
            chunks.append(proc.stderr.rstrip())
        chunks.append(f"[exit_code={proc.returncode} expected={command.expected_rc} match={matched}]")
        chunks.append("")
        command_records.append(
            {
                "cmd": printable,
                "exit_code": proc.returncode,
                "expected_exit_code": command.expected_rc,
                "match": matched,
            }
        )
    log_path = REPORTS_DIR / case.log_name
    log_path.write_text("\n".join(chunks) + "\n", encoding="utf-8", newline="\n")

    machine_lines: list[str] = []
    for line in "\n".join(chunks).splitlines():
        stripped = line.strip()
        if "machine:" in stripped:
            machine_lines.append(stripped)

    return {
        "case": case.case_id,
        "slug": case.slug,
        "title": case.title,
        "ok": ok,
        "commands": command_records,
        "machine_lines": machine_lines,
        "log": str(log_path.relative_to(REPO_ROOT)).replace("\\", "/"),
        "log_tail": "\n".join([ln for ln in chunks if ln.strip()][-TAIL_LINES:]),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="run_evidence.py")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args(argv)

    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    records: list[dict[str, object]] = []
    failed = 0
    for case in CASES:
        record = run_case(case)
        records.append(record)
        if not record["ok"]:
            failed += 1
        status = "PASS" if record["ok"] else "FAIL"
        print(f"[{status}] {case.case_id} {case.title} -> {record['log']}")
        if args.verbose:
            print(record["log_tail"])
            print("-" * 70)

    summary_path = REPORTS_DIR / "summary.json"
    with summary_path.open("w", encoding="utf-8", newline="\n") as handle:
        for record in records:
            public = {k: record[k] for k in ("case", "slug", "title", "ok", "commands", "machine_lines", "log")}
            handle.write(json.dumps(public, ensure_ascii=False) + "\n")

    print(f"evidence.summary cases={len(records)} failed={failed} file=reports/summary.json")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
