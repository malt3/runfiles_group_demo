"""Compare the demo's Git pins with matching malt3 RC branches, without editing them."""

import ast
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import re
import subprocess
import sys
from urllib.request import urlopen


def declarations(source, function):
    # Read literal keyword arguments only. Never evaluate a fork's Starlark.
    for statement in ast.parse(source).body:
        if not isinstance(statement, ast.Expr):
            continue
        call = statement.value
        if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == function:
            yield {arg.arg: arg.value.value for arg in call.keywords if isinstance(arg.value, ast.Constant)}


def core_version(source):
    versions = [
        dep["version"] for dep in declarations(source, "bazel_dep")
        if dep.get("name") == "rules_runfiles_group"
    ]
    if len(versions) != 1:
        raise ValueError("expected one literal rules_runfiles_group version")
    return versions[0]


def branch_for(version):
    match = re.fullmatch(r"(\d+\.\d+\.\d+)-rc\.(\d+)", version)
    if not match:
        raise ValueError(f"no RC branch for {version!r}")
    return f"runfiles-group-{match[1]}-rc{match[2]}"


def check(pin, version, branch):
    name = pin["module_name"]
    remote = pin["remote"]
    ref = f"refs/heads/{branch}"
    result = subprocess.run(
        ["git", "ls-remote", "--exit-code", remote, ref],
        capture_output=True, text=True, timeout=45,
    )
    if result.returncode:
        raise ValueError(result.stderr.strip() or f"missing {ref}")
    sha, actual_ref = result.stdout.split()
    if actual_ref != ref or not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError(f"unexpected ref response {result.stdout!r}")
    url = f"https://raw.githubusercontent.com/malt3/{name}/{sha}/MODULE.bazel"
    with urlopen(url, timeout=30) as response:
        candidate = core_version(response.read())
    if candidate != version:
        raise ValueError(f"{sha} pins {candidate}, expected {version}")
    if pin["commit"] != sha:
        return 1, f"{name} changed {pin['commit']} -> {sha}"
    return 0, f"{name} current {sha}"


def main():
    source = Path(__file__).with_name("MODULE.bazel").read_text()
    version = core_version(source)
    if "-dev." in version:
        from demo_round import RECORD, read, validate, verify, render, RC, MODULE
        data = read(RECORD.read_text())
        validate(data)
        expected = render(source, RC.read_text(), data)
        if expected[MODULE] != source or expected[RC] != RC.read_text():
            raise ValueError("local pins differ from reviewed round")
        verify(data, source)
        return 0
    branch = branch_for(version)
    print(f"rules_runfiles_group@{version}  refs/heads/{branch}")
    pins = [
        pin for pin in declarations(source, "git_override")
        if pin.get("remote") == f"https://github.com/malt3/{pin['module_name']}.git"
    ]
    if not pins:
        raise ValueError("no malt3 producer pins found")
    status = 0
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs = [(pin["module_name"], pool.submit(check, pin, version, branch)) for pin in pins]
        for name, job in jobs:
            try:
                code, message = job.result()
            except (OSError, subprocess.TimeoutExpired, SyntaxError, ValueError, KeyError) as error:
                code, message = 2, f"{name} unavailable: {error}"
            print(message)
            status = max(status, code)
    return status


if __name__ == "__main__":
    sys.exit(main())
