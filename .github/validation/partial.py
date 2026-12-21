"""One frozen mixed smoke test. No reviewed.json, promotion or workflow outputs."""
import base64
import hashlib
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import demo_round as d

INPUT = Path(__file__).with_name("img-5-mixed-4-kotlin-3.json")
FROZEN = "91d0c1aeb5a58d6a197e0145c374615d0379f45edb0598b5c0b059318c75031e"
SOURCES = {
    d.CORE: ("5af316bb79e8d4539c892a8e1c862708e3454607", "18b3a57b66436684f868a1c0e2b5434fe7981265",
             "sha256-5C1ygB/cBa6DMxERJOoSReqRHydFY852tnTEixFux3I="),
    d.IMG: ("629092239b9e6be12635b148581a59cb8c01bcd8", "26f51833e09040d48a1ca7ac3a32b55b77fc7f9f",
            "sha256-WcMqLBChNGag+xfAHX1pOnpX9Qxs/xcltOMpX4LpGuQ="),
}


def frozen(raw):
    d.require(hashlib.sha256(raw).hexdigest() == FROZEN, "unreviewed smoke inputs")
    data = d.read(raw)
    d.require(data["scope"] == "partial-smoke-only-kotlin-3" and data["iteration"] == 4, "scope")
    d.require(data["producers"].keys() == d.NAMES, "producer set")
    for name, pin in data["producers"].items():
        iteration = 3 if name == "rules_kotlin" else 4
        d.require(pin["branch"] == f"runfiles-group-iteration-{iteration}", name)
    d.require(data["producers"]["rules_kotlin"]["sha"] == "ba854065b372a86cb59e53dddd481d37c0d29970", "Kotlin")
    return data


def registry(data):
    # This exact index adds only rules_img, retaining the previous immutable core.
    with tempfile.TemporaryDirectory() as root:
        subprocess.run(["git", "clone", "-q", "--no-checkout", "--single-branch", "-b", "main",
                        "https://github.com/malt3/registry.git", root], check=True)
        latest = d.output("git", "-C", root, "log", "-1", "--format=%H", "--", "modules")
        d.require(latest == data["registry_commit"] and data["registry_url"] == d.REG + latest, "index moved")
    hashes = {}
    for name, (revision, archive, integrity) in SOURCES.items():
        version = data[name]
        base = f"{data['registry_url']}/modules/{name}/{version}/"
        d.require(d.get(base + "revision.txt").decode().strip() == revision, name)
        module = d.get(base + "MODULE.bazel")
        (decl,) = d.declarations(module, "module")
        d.require((decl["name"], decl["version"]) == (name, version), name)
        if name == d.IMG:
            d.require(d.core_version(module) == data[d.CORE], "image core mismatch")
        source = d.get(base + "source.json")
        prefix = f"{name}-{version}"
        url = f"{d.REG}{archive}/archives/{prefix}.tar.gz"
        d.require(d.read(source) == dict(url=url, integrity=integrity, strip_prefix=prefix), "source")
        digest = base64.b64encode(hashlib.sha256(d.get(url)).digest()).decode()
        d.require("sha256-" + digest == integrity, "archive integrity")
        print(name, revision, integrity)
        for file, blob in (("MODULE.bazel", module), ("source.json", source)):
            hashes[base + file] = hashlib.sha256(blob).hexdigest()
    return hashes


def main():
    data = frozen(INPUT.read_bytes())
    hashes = registry(data)
    changes = d.render(d.MODULE.read_text(), d.RC.read_text(), data)
    d.verify(data, changes[d.MODULE])
    if sys.argv[1:] == ["--check-only"]:
        return
    d.require(sys.argv[1:] == ["--smoke"] and os.getenv("GITHUB_EVENT_NAME") == "workflow_dispatch"
              and os.getenv("GITHUB_REF") == "refs/heads/cloud/demo-rounds"
              and os.getenv("GITHUB_REPOSITORY") == "malt3/runfiles_group_demo", "staging only")
    d.require(not d.output("git", "status", "--porcelain"), "dirty checkout")
    d.require(not Path("MODULE.bazel.lock").exists() and not Path(".bazelrc.local").exists(), "clean resolution")
    d.require(d.output("git", "-C", "../site", "rev-parse", "HEAD") == data["demo_pages"], "stale Pages")
    for path, value in changes.items():
        path.write_text(value)
    d.resolution(data, hashes)
    subprocess.run([sys.executable, "../site/snapshot.py", "."], check=True)
    d.check_page(Path("../site/index.html").read_text(), changes[d.MODULE])
    d.require(all(path.read_text() == value for path, value in changes.items()), "inputs changed")


if __name__ == "__main__":
    main()
