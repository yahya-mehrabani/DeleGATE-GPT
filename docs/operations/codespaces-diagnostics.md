# Codespaces host diagnostics

This is the next safe step before designing or enabling any real worker runtime.

## Run

Open the DeleGATE Codespace on branch `work/autonomous-roadmap-2026-12`, open a terminal at the repository root, and run:

```bash
python scripts/codespace-diagnostics.py --output /tmp/delegate-codespace-diagnostics.json
```

The script uses only the Python standard library. It is read-only and does not install packages, invoke an agent, make network requests, read environment variable values, inspect credential files, or change repository files. It reports only selected platform/kernel fields, namespace/cgroup indicators, selected tool versions, Docker daemon security metadata, and Git status counts (not filenames or diffs).

## Return the result

Copy the JSON printed in the terminal and paste it into the DeleGATE conversation. Alternatively attach `/tmp/delegate-codespace-diagnostics.json`. Before sharing, inspect it for anything your organization's policies prohibit disclosing. The script intentionally omits usernames, hostnames, full paths, environment values, tokens, repository file contents, and Git diff contents.

## Important interpretation rules

- A Docker daemon reachable from Codespaces is not proof that Docker is an acceptable security boundary.
- A namespace difference from PID 1 is only an observation, not an isolation certification.
- `Seccomp`, `NoNewPrivs`, capabilities and cgroup values describe the current diagnostic process/container; they do not prove the future worker process will inherit an adequate boundary.
- Missing commands or unreadable kernel settings are `Unknown`, not evidence of unsupported features.
- The script does not run hostile workloads, network probes, filesystem escape tests, credential canaries, or agent CLIs.
- Do not install Docker, change kernel settings, enable privileged mode, or run real coding agents as part of this diagnostic step.

## Next analysis

Once the report is reviewed, derive a target configuration profile and a threat-model-specific isolation test plan. Only then consider a disposable canary test. Real unattended dispatch remains denied.
