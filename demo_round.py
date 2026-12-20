"""Check a Dot handoff in a disposable checkout. Never commit or publish."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
from urllib.request import urlopen

from scan_producers import check, core_version, declarations

CORE, IMG = PAIR = ("rules_runfiles_group", "rules_img")
NAMES = {"rules_" + s for s in "cc dotnet go java js kotlin python rust shell swift zig".split()}
REG = "https://raw.githubusercontent.com/malt3/registry/"
SHA = r"[a-f0-9]{40}"
DEV = r"99\.0\.0-dev\.([0-9]{8}\.[1-9][0-9]*)\.([a-f0-9]{7,40})"
MODULE = Path("MODULE.bazel")
RC = Path(".bazelrc")
RECORD = Path("reviewed.json")


def require(ok, why):
    if not ok:
        raise ValueError(why)


def unique(items):
    result = dict(items)
    require(len(items) == len(result), "duplicate key")
    return result


def read(raw):
    return json.loads(raw, object_pairs_hook=unique)


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def validate(data):
    require(data.keys() == {"registry_url", "registry_commit", *PAIR, "producers",
                            "demo_main", "demo_pages", "iteration", "producer_core_baseline"}, "wrong handoff fields")
    for k in ("registry_commit", "demo_main", "demo_pages"):
        require(re.fullmatch(SHA, data[k]), k)
    require(data["registry_url"] == REG + data["registry_commit"], "registry URL")
    rounds = set()
    for name in PAIR:
        match = re.fullmatch(DEV, data[name])
        require(match, name)
        rounds.add(match[1])
    require(len(rounds) == 1, "mixed rounds")
    require(data["producers"].keys() == NAMES, "expected all 11 producers")
    require(re.fullmatch(r"[0-9]+[.][0-9]+[.][0-9]+(?:-[A-Za-z0-9.-]+)?",
                         data["producer_core_baseline"]), "invalid producer baseline")
    iteration = data["iteration"]
    require(type(iteration) is int and iteration > 0, "expected a positive iteration number")
    branch = f"runfiles-group-iteration-{iteration}"
    for name, pin in data["producers"].items():
        require(pin.keys() == {"branch", "sha"} and re.fullmatch(SHA, pin["sha"]), name)
        require(pin["branch"] == branch, f"{name} must use {branch}")


def get(url):
    with urlopen(url, timeout=60) as response:
        return response.read()


def registry(data):
    # Documentation-only changes to main do not invalidate a frozen index.
    with tempfile.TemporaryDirectory() as root:
        subprocess.run(["git", "clone", "--quiet", "--no-checkout", "--single-branch",
                        "-b", "main", "https://github.com/malt3/registry.git", root], check=True)
        latest = output("git", "-C", root, "log", "-1", "--format=%H", "--", "modules")
        require(latest == data["registry_commit"], "registry index moved")
        added = output("git", "-C", root, "diff", "--name-only", "--diff-filter=A",
                       latest + "^", latest).splitlines()
        for name in PAIR:
            for file in ("revision.txt", "MODULE.bazel", "source.json"):
                require(f"modules/{name}/{data[name]}/{file}" in added, "not one atomic index")
    hashes = {}
    archives = set()
    for name in PAIR:
        version = data[name]
        base = f"{data['registry_url']}/modules/{name}/{version}/"
        revision = get(base + "revision.txt").decode().strip()
        require(re.fullmatch(SHA, revision) and revision.startswith(version.split(".")[-1]), name)
        module = get(base + "MODULE.bazel")
        (decl,) = declarations(module, "module")
        require((decl["name"], decl["version"]) == (name, version), name)
        if name == IMG:
            require(core_version(module) == data[CORE], "image depends on another core")
        source = get(base + "source.json")
        spec = read(source)
        prefix = f"{name}-{version}"
        match = re.fullmatch(re.escape(REG) + f"({SHA})/archives/" + re.escape(prefix + ".tar.gz"),
                             spec["url"])
        require(match and spec == dict(url=spec["url"], integrity=spec["integrity"],
                                       strip_prefix=prefix), "unexpected source")
        archives.add(match[1])
        digest = base64.b64encode(hashlib.sha256(get(spec["url"])).digest()).decode()
        require(spec["integrity"] == "sha256-" + digest, "archive integrity")
        for file, blob in (("MODULE.bazel", module), ("source.json", source)):
            hashes[base + file] = hashlib.sha256(blob).hexdigest()
    require(len(archives) == 1, "split archive commits")
    return hashes


def pins(source):
    result = unique([(p["module_name"], p) for p in declarations(source, "git_override")])
    require(result.keys() == NAMES, "unexpected overrides")
    for name, p in result.items():
        require(p["remote"] == f"https://github.com/malt3/{name}.git"
                and re.fullmatch(SHA, p["commit"]), name)
    return result


def replace(text, old, new):
    require(text.count(old) == 1, f"expected exactly one {old}")
    return text.replace(old, new)


def render(source, rc, data):
    for name in PAIR:
        (old,) = [p["version"] for p in declarations(source, "bazel_dep") if p["name"] == name]
        source = replace(source, f'bazel_dep(name = "{name}", version = "{old}")',
                         f'bazel_dep(name = "{name}", version = "{data[name]}")')
    for name, p in pins(source).items():
        start = f'module_name = "{name}",\n    commit = "'
        source = replace(source, start + p["commit"] + '"', start + data["producers"][name]["sha"] + '"')
    lines = [line for line in rc.splitlines() if line.startswith("common --registry=" + REG)]
    require(len(lines) <= 1, "duplicate registry")
    if lines:
        rc = replace(rc, lines[0] + "\n", "")
    require(rc.startswith("common --registry=https://bcr.bazel.build "), "unexpected fallback")
    return {MODULE: source, RC: "common --registry=" + data["registry_url"] + "\n" + rc}


def verify(data, source):
    def one(item):
        name, p = item
        pin = data["producers"][name]
        code, message = check(p, data["producer_core_baseline"], pin["branch"])
        require(code == 0 and p["commit"] == pin["sha"], message)
        return message
    with ThreadPoolExecutor(max_workers=5) as pool:
        for message in pool.map(one, pins(source).items()):
            print(message)


def resolution(data, hashes):
    graph = output("bazel", "mod", "graph", "--extension_info=hidden", "--include_unused=false")
    for name in PAIR:
        versions = set(re.findall(r"\b" + name + r"@([\w.+-]+)", graph))
        require(versions == {data[name]}, (name, versions))
    locked = read(Path("MODULE.bazel.lock").read_text())["registryFileHashes"]
    require(hashes.items() <= locked.items(), "unexpected registry resolution")


def check_page(html, source):
    """Bind the rendered data to the exact MODULE being promoted."""
    marker = '<script id="snapshot" type="application/json">'
    _, payload = html.split(marker)
    site = read(payload.split("</script>", 1)[0])
    versions = {p["name"]: p["version"] for p in declarations(source, "bazel_dep")
                if p["name"] in PAIR}
    require(site["versions"] == versions, "stale snapshot versions")
    expected = {name.removeprefix("rules_"): p["commit"] for name, p in pins(source).items()}
    actual = {name: item["commit"] for name, item in site["producers"].items()}
    require(actual == expected, "stale snapshot producers")
    require(site["pairs"].keys() == expected.keys(), "missing roots")
    for root, leaves in site["pairs"].items():
        require(leaves.keys() == expected.keys() - {root}, "missing pair")
    require(len(site["deep"]["stages"]) == len(expected), "incomplete chain")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--apply", action="store_true", help="edit disposable checkout")
    parser.add_argument("--snapshot", type=Path, help="path to checked out pages directory")
    args = parser.parse_args()
    subprocess.run([sys.executable, "-B", "-m", "unittest", "test_scan_producers", "test_demo_round"],
                   check=True)
    raw = os.getenv("DEMO_ROUND", "")
    source = MODULE.read_text()
    pins(source)
    if not raw:
        print("No handoff. Keeping current pins.")
        if args.apply:
            raise ValueError("missing handoff")
        scan = subprocess.run([sys.executable, "-B", "scan_producers.py"])
        if scan.returncode:
            raise SystemExit(scan.returncode)
        return
    data = read(raw)
    validate(data)
    changes = render(source, RC.read_text(), data)
    if all(path.read_text() == value for path, value in changes.items()):
        verify(data, source)
        print("No pin changes.")
        return
    require(output("git", "rev-parse", "HEAD") == data["demo_main"], "stale main")
    require(not output("git", "status", "--porcelain", "--untracked-files=no"), "dirty checkout")
    hashes = registry(data)
    verify(data, changes[MODULE])
    if not args.apply:
        print("Verified proposed changes. Use --apply in a disposable checkout to build.")
        return
    changes[RECORD] = json.dumps(data, sort_keys=True, indent=2) + "\n"
    if args.snapshot:
        require(not Path("MODULE.bazel.lock").exists() and not Path(".bazelrc.local").exists(),
                "need clean resolution")
        require(output("git", "-C", args.snapshot, "rev-parse", "HEAD") == data["demo_pages"],
                "stale Pages")
    for path, value in changes.items():
        path.write_text(value)
    if args.snapshot:
        resolution(data, hashes)
        subprocess.run([sys.executable, args.snapshot / "snapshot.py", "."], check=True)
        check_page((args.snapshot / "index.html").read_text(), changes[MODULE])
        require(all(path.read_text() == value for path, value in changes.items()), "inputs changed")
    if os.getenv("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as out:
            print("changed=true", file=out)


if __name__ == "__main__":
    main()
