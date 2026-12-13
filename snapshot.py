"""Run python3 snapshot.py ../runfiles_group_demo to refresh the Pages data."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tarfile


def digest(path):
    with path.open("rb") as f:
        return "sha256:" + hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text())


def label(members):
    if len(members) > 1:
        return "Greeter + libraries"
    name = members[0]
    if name == "rules_java#java_runtime":
        return "Java runtime"
    if name.startswith("@@//resources:"):
        return name.split(":")[1] + ".json"
    if name.endswith(":com_google_code_gson_gson"):
        return "Gson"
    return name.split(":")[-1].capitalize()


def snapshot(root, target):
    index = root / "bazel-bin/java" / (target + "_index.json")
    report = read(index.parent / (target + ".layer.runfiles_groups.json"))
    paths = {digest(p): p for p in (root / "bazel-out").glob(
        "*/bin/java/" + target + ".manifest_manifest.json"
    )}
    images = {}
    for item in read(index)["manifests"]:
        platform = item["platform"]
        path = paths[item["digest"]]
        manifest = read(path)
        layers = manifest["layers"]
        rows = [{"title": "Debian", "digest": layers[0]["digest"], "size": layers[0]["size"]}]
        for i, (layer, group) in enumerate(zip(layers[1:], report["groups"], strict=True)):
            archive = path.parent / f"{target}.layer_{i}.tgz"
            assert digest(archive) == layer["digest"]
            members = [m["name"] for m in group["members"]]
            with tarfile.open(archive) as tar:
                files = [m.name for m in tar if m.isfile() or m.issym()]
            for resource in ("settings", "greetings"):
                present = any(f.endswith(f"/resources/{resource}.json") for f in files)
                assert present == ("@@//resources:" + resource in members)
            rows.append(dict(title=label(members), size=layer["size"], digest=layer["digest"],
                             members=members, bucket=group["bucket"], files=len(files)))
        images[platform["os"] + "/" + platform["architecture"]] = dict(
            manifest=item["digest"], config=manifest["config"], layers=rows,
        )
    return images


root = Path(sys.argv[1]).resolve()
targets = ["greeter_protected", "greeter_without_translations"]
subprocess.run(["bazel", "build", *["//java:" + t for t in targets],
                *["//java:" + t + ".layer" for t in targets],
                "--output_groups=+runfiles_groups"], cwd=root, check=True)
data = [snapshot(root, t) for t in targets]
for platform, left in data[0].items():
    right = data[1][platform]
    assert any(l["title"] == "greetings.json" for l in left["layers"])
    assert all(l["title"] != "greetings.json" for l in right["layers"])
    assert any(l["title"] == "settings.json" for l in right["layers"])
Path(__file__).with_name("snapshot.js").write_text(
    "const images = " + json.dumps(data, indent=2) + ";\n"
)
