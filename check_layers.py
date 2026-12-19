"""Build the demo layers and check the grouping reports and tar contents."""

import hashlib
import json
from pathlib import Path
import subprocess
import tarfile


def query_layers(targets):
    # rules_img can reuse an archive from a dependency in another configuration.
    # Read Bazel's ordered outputs. Numbered archives can be stale or absent.
    expression = (
        "json.encode([target.label.package, target.label.name, "
        "target.output_groups.runfiles_groups.to_list()[0].path, "
        "[f.path for f in target.files.to_list()]])"
    )
    lines = subprocess.check_output(
        ["bazel", "cquery", f"config(set({' '.join(targets)}), target)", "--output=starlark",
         "--starlark:expr=" + expression],
        text=True,
    )
    result = {}
    for line in lines.splitlines():
        language, name, path, files = json.loads(line)
        report = json.loads(Path(path).read_text())
        groups = report["groups"]
        assert len(groups) == len(files), (path, files)
        assert [i for i, group in enumerate(groups) if group["executable"]] == [len(groups) - 1]
        result[language, name.removesuffix(".layer")] = report, list(map(Path, files))
    return result


def check(layers, language, variant):
    target = f"greeter_{variant}"
    report, archives = layers[language, target]
    groups = report["groups"]
    if variant == "image":
        if language == "python":
            # The first entry claims Bottle before the entire hub matches.
            outputs = {g["display_name"]: [m["name"] for m in g["members"]] for g in groups}
            assert outputs["bottle"] == ["rules_python#pypi/bottle"], outputs
            assert outputs["other_wheels"] == ["rules_python#pypi/humanize"], outputs
        return

    resources = {}
    for group, archive_path in zip(groups, archives):
        with tarfile.open(archive_path) as archive:
            for member in archive:
                path = Path(member.name)
                if path.parent.name == "resources" and path.name in ("settings.json", "greetings.json"):
                    resources.setdefault(path.name, []).append(group["bucket"])

    assert len(resources["settings.json"]) == 1, resources
    if variant == "without_translations":
        assert "greetings.json" not in resources, resources
        assert [entry["bucket"] for entry in report["excluded"]] == ["@@//packaging:translations"]
        assert report["excluded"][0]["members"] == [{"type": "label", "name": "@@//resources:greetings"}]
    else:
        assert not report["excluded"]
        assert resources["greetings.json"] == ["@@//packaging:translations"], resources
        assert resources["settings.json"] != resources["greetings.json"], resources
        if variant == "two_layers":
            assert [g["display_name"] for g in groups] == ["translations", "rest"], groups
    print(f"{language}/{target}: {len(groups)} groups, {', '.join(sorted(resources))}")


def check_reuse(layers, language, shared, changed=()):
    """Compare actual compressed layers from two services with different entrypoints."""
    def digests(name):
        report, archives = layers[language, name]
        result = {}
        for group, path in zip(report["groups"], archives):
            key = group["display_name"]
            if key in shared or key in changed or group["executable"]:
                with path.open("rb") as stream:
                    result[key if not group["executable"] else "entrypoint"] = hashlib.file_digest(
                        stream, "sha256"
                    ).digest()
        return result

    greeter = digests("greeter_image")
    inventory = digests("inventory_image")
    for key in shared:
        assert greeter[key] == inventory[key], (language, key)
    for key in (*changed, "entrypoint"):
        assert greeter[key] != inventory[key], (language, key)
    print(f"{language}: greeter and inventory share {', '.join(shared)}")


def check_diamond(layers):
    """The shell libraries reach the same Go executable and resources twice."""
    for language, owner in (("go", "rules_go#data"), ("shell", "@@//go:greeter")):
        report, archives = layers[language, "greeter_image"]
        expected = ["resources/greetings.json", "resources/settings.json"]
        if language == "shell":
            expected.append("go/greet")
        owners = {name: [] for name in expected}
        for group, path in zip(report["groups"], archives):
            with tarfile.open(path) as archive:
                for member in archive:
                    for name in expected:
                        if member.name.endswith("/_main/" + name):
                            owners[name].append(group["display_name"])
        assert all(names == [owner] for names in owners.values()), owners
        print(f"{language}: {owner} owns one copy of each of {', '.join(expected)}")


if __name__ == "__main__":
    languages = ("java", "python")
    variants = ("image", "protected", "two_layers", "without_translations")
    targets = [f"//{lang}:greeter_{v}.layer" for lang in languages for v in variants]
    targets.extend(f"//{lang}:inventory_image.layer" for lang in languages)
    targets.extend(["//go:greeter_image.layer", "//shell:greeter_image.layer"])
    subprocess.run(["bazel", "build", "--output_groups=+runfiles_groups", *targets], check=True)
    layers = query_layers(targets)
    for language in languages:
        for variant in variants:
            check(layers, language, variant)
    check_reuse(layers, "python", ["rules_python#runtime", "bottle"], ["other_wheels"])
    check_reuse(layers, "java", ["rules_java#java_runtime", "@@//java/com/example/model:model"])
    check_diamond(layers)
