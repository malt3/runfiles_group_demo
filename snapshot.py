"""Run python3 snapshot.py ../runfiles_group_demo to refresh the Pages data."""

import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tarfile
import tempfile


def digest(path):
    with path.open("rb") as f:
        return "sha256:" + hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text())


def label(members, display_name):
    if display_name == "@@//go:greeter":
        return "Go greeter"
    if display_name.startswith("@@//shell:"):
        return "Shell entrypoint" if display_name.endswith(":greeter") else display_name.split(":")[1]
    if display_name.startswith("@@//mixed:"):
        return {
            "root": "Python root", "bridge": "Go bridge",
            "leaf": "Python leaf", "shared": "Shared Python library",
        }[display_name.split(":")[1]]
    if display_name.startswith("rules_python#pypi/"):
        return display_name.split("/")[-1].capitalize()
    if display_name == "rules_python#runtime":
        return "Python runtime"
    if display_name in ("bottle", "other_wheels"):
        return " + ".join(m.split("/")[-1].capitalize() for m in members)
    if display_name == "rest":
        return "Python app, runtime and packages"
    if len(members) > 1:
        return "Greeter + libraries"
    name = members[0]
    if name == "rules_java#java_runtime":
        return "Java runtime"
    if name.startswith("@@//resources:"):
        return name.split(":")[1] + ".json"
    if name.endswith(":com_google_errorprone_error_prone_annotations"):
        return "Error Prone annotations"
    if name.endswith(":com_google_code_gson_gson"):
        return "Gson"
    return name.split(":")[-1].capitalize()


def snapshot(root, archives, comparison, name, target, policy, description):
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
        rows = [{"title": "Debian", "desc": "The Debian base layer for this platform.", "digest": layers[0]["digest"], "size": layers[0]["size"]}]
        resources = []
        for layer, group in zip(layers[1:], emitted_groups(report), strict=True):
            archive = archives[layer["digest"]]
            assert archive.stat().st_size == layer["size"]
            members = [m["name"] for m in group["members"]]
            with tarfile.open(archive) as tar:
                files = [m.name for m in tar if m.isfile() or m.issym() or m.islnk()]
            for resource in ("settings", "greetings"):
                owner = "@@//resources:" + resource
                count = sum(f.endswith(f"/resources/{resource}.json") for f in files)
                assert count == int(owner in members), (target, resource, members)
                if count:
                    resources.append(resource)
            rows.append(dict(title=label(members, group["display_name"]), size=layer["size"], digest=layer["digest"],
                             members=members, bucket=group["bucket"], files=len(files), listing=files[:5]))
        config = path.parent / (target + ".manifest_config.json")
        assert digest(config) == manifest["config"]["digest"]
        runtime = read(config)["config"]
        workdir = runtime["WorkingDir"]
        assert "PWD=" + workdir in runtime["Env"], (target, platform, workdir)
        images[platform["os"] + "/" + platform["architecture"]] = dict(
            manifest=item["digest"], config=manifest["config"], layers=rows,
            entrypoint=runtime["Entrypoint"], workdir=workdir,
        )
        expected = [] if target == "inventory_image" else ["settings"]
        if expected and policy != "without_translations":
            expected.append("greetings")
        assert sorted(resources) == sorted(expected), (target, resources)
    assert set(images) == {"linux/amd64", "linux/arm64"}
    return dict(comparison=comparison, name=name, target=f"//{language}:{target}", policy=policy,
                description=description, index=digest(index), platforms=images)


root = Path(sys.argv[1]).resolve()
emitted_groups = runpy.run_path(str(root / "check_layers.py"))["emitted_groups"]
declarations = runpy.run_path(str(root / "scan_producers.py"))["declarations"]
module = (root / "MODULE.bazel").read_text()
deps = {dep["name"]: dep.get("version") for dep in declarations(module, "bazel_dep")}
pins = {pin["module_name"]: pin for pin in declarations(module, "git_override")}
versions = {name: deps[name] for name in ("rules_runfiles_group", "rules_img")}

with tempfile.TemporaryDirectory() as directory:
    report = Path(directory) / "producers.json"
    chain = Path(directory) / "deep.json"
    subprocess.run([sys.executable, "check_layers.py", "--producer-report", report, "--deep-report", chain],
                   cwd=root, check=True)
    deep = read(chain)
    producers = read(report)
    for language, producer in producers.items():
        name = "rules_" + language
        pin = pins[name]
        assert pin["remote"] == f"https://github.com/malt3/{name}.git"
        producer["commit"] = pin["commit"]
    pairs = read(root / "bazel-bin/mixed/pairs/report.json")
    assert pairs.keys() == producers.keys()
    for name, row in pairs.items():
        assert set(row) == producers.keys() - {name}

examples = [
    ("mixed", "Leaf · Python", "mixed:leaf_image", "auto",
     "The Python leaf uses Humanize and a library that imports Bottle and reads two JSON files."),
    ("mixed", "Bridge · Go", "mixed:bridge_image", "auto",
     "The Go binary carries the Python leaf as data and launches it. Humanize remains a separate wheel layer."),
    ("mixed", "Root · Python", "mixed:root_image", "auto",
     "The outer Python binary uses the shared library directly and invokes Go. Both paths share the same Python runtime, Bottle, library and data."),
    ("policies", "Java · protected", "java:greeter_protected", "application",
     "One bucket combines the greeter and its libraries. A separate bucket protects greetings.json."),
    ("policies", "Java · excluded", "java:greeter_without_translations", "without_translations",
     "The drop attribute removes greetings.json. Settings stay in the image. The Java libraries fit the budget separately."),
    ("policies", "Python · two layers", "python:greeter_two_layers", "two_layers",
     "The translations bucket gets its own layer. The rest = \"one\" setting combines the Python greeter, interpreter, dependencies and settings in a second layer."),
    ("diamond", "Go · standalone", "go:greeter_image", "default",
     "The Go binary reads two files. Each has its own layer, shared with Java and Python."),
    ("diamond", "Shell · diamond", "shell:greeter_image", "default",
     "Two shell libraries depend on the same helper. The Go binary appears once. Each JSON file retains its standalone layer."),
    ("python", "Python · greeter", "python:greeter_image", "default",
     "Bottle has a dedicated layer. Humanize is the only remaining wheel."),
    ("python", "Python · inventory", "python:inventory_image", "default",
     "Adding Tabulate changes the other wheels layer. The interpreter and Bottle stay identical."),
    ("java", "Java · greeter", "java:greeter_image", "default",
     "The greeter adds two JSON files to the libraries it shares with inventory."),
    ("java", "Java · inventory", "java:inventory_image", "default",
     "Inventory reuses the Java runtime, Gson, Error Prone annotations and the same model, service and utility libraries."),
]
targets = ["//" + example[2] for example in examples]
subprocess.run(["bazel", "build", "--config=producers", *targets, *[t + ".layer" for t in targets],
                "--output_groups=+runfiles_groups"], cwd=root, check=True)
# Some layers are built once by the aspect on a dependency, possibly in a
# different configuration. Match the actual outputs to each OCI descriptor.
query = f'filter("[.]layer$", deps(set({" ".join(targets)}), 2))'
files = subprocess.check_output(["bazel", "cquery", "--config=producers", query, "--output=files"], cwd=root, text=True)
archives = {digest(root / f): root / f for f in set(files.splitlines())}
data = [snapshot(root, archives, *example) for example in examples]
for platform in data[0]["platforms"]:
    layers = [item["platforms"][platform]["layers"] for item in data]
    assert len({rows[0]["digest"] for rows in layers}) == 1
    assert len({row["digest"] for rows in layers for row in rows if row["title"] == "greetings.json"}) == 1

    leaf, bridge, root_image = [
        {row["title"]: row["digest"] for row in item["platforms"][platform]["layers"][1:]}
        for item in data if item["comparison"] == "mixed"
    ]
    assert [len(leaf), len(bridge), len(root_image)] == [7, 8, 9]
    for title in ("Python runtime", "Bottle", "Humanize", "Shared Python library", "greetings.json", "settings.json"):
        assert leaf[title] == bridge[title] == root_image[title], (platform, title)
    assert bridge["Python leaf"] == root_image["Python leaf"]

    for comparison, shared in [
        ("diamond", {"greetings.json", "settings.json"}),
        ("python", {"Bottle", "Python runtime"}),
        ("java", {"Java runtime", "Gson", "Error Prone annotations", "Model", "Service", "Util"}),
    ]:
        first, second = [
            {row["title"]: row["digest"] for row in item["platforms"][platform]["layers"]}
            for item in data if item["comparison"] == comparison
        ]
        for title in shared:
            assert first[title] == second[title], (platform, title)
        if comparison != "diamond":
            assert first["Greeter"] != second["Inventory"]

# Publish the data and its renderer atomically, even with a warm browser cache.
page = Path(__file__).with_name("index.html")
start = '<script id="snapshot" type="application/json">'
before, rest = page.read_text().split(start)
_, after = rest.split("</script>", 1)
revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
prefix = "https://github.com/malt3/runfiles_group_demo/blob/"
left, link = before.split(prefix)
before = left + prefix + revision + "/" + link.split("/", 1)[1]
payload = json.dumps(dict(versions=versions, examples=data, producers=producers, pairs=pairs, deep=deep), indent=2).replace("<", r"\u003c")
page.write_text(before + start + "\n" + payload + "\n</script>" + after)
