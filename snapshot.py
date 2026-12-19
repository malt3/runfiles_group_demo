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


def label(members, display_name):
    if display_name == "rest":
        return "Python app, runtime and packages"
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


def snapshot(root, name, target, policy, description):
    language, target = target.split(":")
    index = root / "bazel-bin" / language / (target + "_index.json")
    report = read(index.parent / (target + ".layer.runfiles_groups.json"))
    paths = {digest(p): p for p in (root / "bazel-out").glob(
        f"*/bin/{language}/" + target + ".manifest_manifest.json"
    )}
    images = {}
    for item in read(index)["manifests"]:
        platform = item["platform"]
        path = paths[item["digest"]]
        manifest = read(path)
        layers = manifest["layers"]
        rows = [{"title": "Debian", "desc": "The base layer for all three images on this platform.", "digest": layers[0]["digest"], "size": layers[0]["size"]}]
        for i, (layer, group) in enumerate(zip(layers[1:], report["groups"], strict=True)):
            archive = path.parent / f"{target}.layer_{i}.tgz"
            assert digest(archive) == layer["digest"]
            members = [m["name"] for m in group["members"]]
            with tarfile.open(archive) as tar:
                files = [m.name for m in tar if m.isfile() or m.issym()]
            for resource in ("settings", "greetings"):
                present = any(f.endswith(f"/resources/{resource}.json") for f in files)
                assert present == ("@@//resources:" + resource in members)
            rows.append(dict(title=label(members, group["display_name"]), size=layer["size"], digest=layer["digest"],
                             members=members, bucket=group["bucket"], files=len(files), listing=files[:5]))
        images[platform["os"] + "/" + platform["architecture"]] = dict(
            manifest=item["digest"], config=manifest["config"], layers=rows,
            entrypoint=read(path.parent / (target + ".manifest_config.json"))["config"]["Entrypoint"],
        )
        assert any(l["title"] == "greetings.json" for l in rows) == (policy != "without_translations")
    return dict(name=name, target=f"//{language}:{target}", policy=policy,
                description=description, index=digest(index), platforms=images)


root = Path(sys.argv[1]).resolve()
examples = [
    ("Java · protected", "java:greeter_protected", "application",
     "One bucket combines the greeter and its libraries. A separate bucket protects greetings.json."),
    ("Java · excluded", "java:greeter_without_translations", "without_translations",
     "The drop attribute removes greetings.json. Settings stay in the image. The Java libraries fit the budget separately."),
    ("Python · two layers", "python:greeter_two_layers", "two_layers",
     "The translations bucket gets its own layer. The rest = \"one\" setting combines the Python greeter, interpreter, dependencies and settings in a second layer."),
]
targets = ["//" + example[1] for example in examples]
subprocess.run(["bazel", "build", *targets, *[t + ".layer" for t in targets],
                "--output_groups=+runfiles_groups"], cwd=root, check=True)
data = [snapshot(root, *example) for example in examples]
for platform in data[0]["platforms"]:
    layers = [item["platforms"][platform]["layers"] for item in data]
    assert len({rows[0]["digest"] for rows in layers}) == 1
    assert len({row["digest"] for rows in layers for row in rows if row["title"] == "greetings.json"}) == 1

# Publish the data and its renderer atomically, even with a warm browser cache.
page = Path(__file__).with_name("index.html")
start = '<script id="snapshot" type="application/json">'
before, rest = page.read_text().split(start)
_, after = rest.split("</script>", 1)
revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
prefix = "https://github.com/malt3/runfiles_group_demo/blob/"
left, link = before.split(prefix)
before = left + prefix + revision + "/" + link.split("/", 1)[1]
payload = json.dumps(data, indent=2).replace("<", r"\u003c")
page.write_text(before + start + "\n" + payload + "\n</script>" + after)
