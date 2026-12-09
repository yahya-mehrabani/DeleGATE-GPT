#!/usr/bin/env python3
"""Collect a redacted, read-only DeleGATE Codespaces host diagnostic report.

This script does not invoke agent CLIs, access environment variable values,
read credentials, make network requests, install packages, or modify the repo.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path
from datetime import datetime, timezone


def run(argv: list[str], timeout: int = 5) -> dict:
    executable = shutil.which(argv[0])
    if not executable:
        return {"available": False}
    try:
        proc = subprocess.run(
            [executable, *argv[1:]],
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            timeout=timeout,
            check=False,
            env={"PATH": os.environ.get("PATH", ""), "LANG": "C", "LC_ALL": "C"},
        )
        output = proc.stdout.strip()
        return {
            "available": True,
            "exit_code": proc.returncode,
            "output": output[:1200],
            "stderr_present": bool(proc.stderr.strip()),
            "timed_out": False,
        }
    except subprocess.TimeoutExpired:
        return {"available": True, "timed_out": True}
    except OSError as exc:
        return {"available": True, "error_type": type(exc).__name__}


def read_text(path: str, limit: int = 1200) -> str | None:
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")[:limit].strip()
    except OSError:
        return None


def proc_status() -> dict:
    raw = read_text("/proc/self/status", 20000)
    if raw is None:
        return {"available": False}
    wanted = {"Seccomp", "NoNewPrivs", "CapEff", "NSpid"}
    values = {}
    for line in raw.splitlines():
        key, sep, value = line.partition(":")
        if sep and key in wanted:
            values[key] = value.strip()
    return {"available": True, **values}


def namespace_comparison() -> dict:
    result = {}
    for name in ("user", "mnt", "pid", "net"):
        current = Path(f"/proc/self/ns/{name}")
        init = Path(f"/proc/1/ns/{name}")
        try:
            result[name] = os.readlink(current) != os.readlink(init)
        except OSError:
            result[name] = None
    return result


def git_report(root: Path) -> dict:
    if not (root / ".git").exists() and not (root / ".git").is_file():
        return {"repository_detected": False}
    branch = run(["git", "-C", str(root), "branch", "--show-current"])
    head = run(["git", "-C", str(root), "rev-parse", "--short=12", "HEAD"])
    status = run(["git", "-C", str(root), "status", "--porcelain", "--untracked-files=all"])
    lines = status.get("output", "").splitlines()
    counts = {"modified_or_deleted": 0, "untracked": 0, "other": 0}
    for line in lines:
        if line.startswith("??"):
            counts["untracked"] += 1
        elif line[:2].strip():
            counts["modified_or_deleted"] += 1
        else:
            counts["other"] += 1
    return {
        "repository_detected": True,
        "root_basename": root.name,
        "branch": branch.get("output") if branch.get("exit_code") == 0 else None,
        "head": head.get("output") if head.get("exit_code") == 0 else None,
        "working_tree_counts_only": counts,
    }


def docker_report() -> dict:
    info = run(["docker", "info", "--format", "{{json .SecurityOptions}}"])
    if not info.get("available") or info.get("exit_code") != 0:
        return {"installed": bool(info.get("available")), "daemon_query": info}
    version = run(["docker", "version", "--format", "{{.Server.Version}}"])
    cgroup = run(["docker", "info", "--format", "{{.CgroupVersion}}"])
    driver = run(["docker", "info", "--format", "{{.CgroupDriver}}"])
    kernel = run(["docker", "info", "--format", "{{.KernelVersion}}"])
    return {
        "installed": True,
        "daemon_reachable": True,
        "server_version": version.get("output"),
        "security_options": info.get("output"),
        "cgroup_version": cgroup.get("output"),
        "cgroup_driver": driver.get("output"),
        "kernel_version": kernel.get("output"),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", help="Optional path for the JSON report (use /tmp outside the repo).")
    args = parser.parse_args()

    cwd = Path.cwd()
    root_result = run(["git", "-C", str(cwd), "rev-parse", "--show-toplevel"])
    repo_root = Path(root_result["output"]) if root_result.get("exit_code") == 0 else cwd

    os_release = read_text("/etc/os-release", 5000)
    os_fields = {}
    if os_release:
        for line in os_release.splitlines():
            key, sep, value = line.partition("=")
            if sep and key in {"ID", "VERSION_ID", "PRETTY_NAME"}:
                os_fields[key] = value.strip().strip('"')

    report = {
        "schema_version": 1,
        "collected_at_utc": datetime.now(timezone.utc).isoformat(),
        "collection_policy": {
            "read_only": True,
            "network_requests": False,
            "environment_values_collected": False,
            "credentials_collected": False,
            "agent_commands_executed": False,
            "repository_file_contents_collected": False,
        },
        "platform": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python": platform.python_version(),
            "os_release": os_fields,
            "wsl_hint": "microsoft" in (read_text("/proc/version", 1000) or "").lower(),
        },
        "process_security": proc_status(),
        "namespace_separation_from_pid1": namespace_comparison(),
        "kernel_settings": {
            "max_user_namespaces": read_text("/proc/sys/user/max_user_namespaces", 100),
            "unprivileged_userns_clone": read_text("/proc/sys/kernel/unprivileged_userns_clone", 100),
            "cgroup_controllers": read_text("/sys/fs/cgroup/cgroup.controllers", 1000),
            "cgroup_memory_max": read_text("/sys/fs/cgroup/memory.max", 100),
            "cgroup_cpu_max": read_text("/sys/fs/cgroup/cpu.max", 100),
            "cgroup_pids_max": read_text("/sys/fs/cgroup/pids.max", 100),
        },
        "repository": git_report(repo_root),
        "devcontainer_config_present": any(
            (repo_root / p).is_file()
            for p in (".devcontainer/devcontainer.json", "devcontainer.json")
        ),
        "tools": {
            "git": run(["git", "--version"]),
            "python": run([sys.executable, "--version"]),
            "docker_client": run(["docker", "--version"]),
            "docker": docker_report(),
            "podman": run(["podman", "--version"]),
            "claude_code": run(["claude", "--version"]),
            "codex_cli": run(["codex", "--version"]),
            "antigravity_cli": run(["agy", "--version"]),
        },
    }

    rendered = json.dumps(report, indent=2, sort_keys=True)
    if args.output:
        destination = Path(args.output).expanduser()
        destination.write_text(rendered + "\n", encoding="utf-8")
        print(f"Report written to: {destination}")
    print(rendered)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
