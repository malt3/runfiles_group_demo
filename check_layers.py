"""Build the demo layers and check the grouping reports and tar contents."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile


def build_layers(targets, flags):
    subprocess.run(["bazel", "build", *flags, "--output_groups=+runfiles_groups", *targets], check=True)
    # rules_img can reuse an archive from a dependency in another configuration.
    # Read Bazel's ordered outputs. Numbered archives can be stale or absent.
    expression = (
        "json.encode([target.label.package, target.label.name, "
        "target.output_groups.runfiles_groups.to_list()[0].path, "
        "[f.path for f in target.files.to_list()]])"
    )
    lines = subprocess.check_output(
        ["bazel", "cquery", *flags, f"config(set({' '.join(targets)}), target)", "--output=starlark",
         "--starlark:expr=" + expression],
        text=True,
    )
    result = {}
    for line in lines.splitlines():
        language, name, path, files = json.loads(line)
        report = json.loads(Path(path).read_text())
        groups = report["groups"]
        if language == "dotnet":
            # This publish has no NuGet or runtime data. The apphost's sibling
            # files ship with the executable. rules_img skips empty groups.
            assert [g["display_name"] for g in groups] == [
                "rules_dotnet#runtime", "rules_dotnet#third_party",
                "rules_dotnet#first_party", "@@//dotnet:publish",
            ]
            groups = report["groups"] = groups[2:]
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


def check_reuse(layers, left, right, shared, changed=()):
    """Compare actual compressed layers from two services with different entrypoints."""
    def digests(target):
        report, archives = layers[target]
        result = {}
        for group, path in zip(report["groups"], archives):
            key = group["display_name"]
            if key in shared or key in changed or group["executable"]:
                with path.open("rb") as stream:
                    result[key if not group["executable"] else "entrypoint"] = hashlib.file_digest(
                        stream, "sha256"
                    ).digest()
        return result

    a, b = digests(left), digests(right)
    for key in shared:
        assert a[key] == b[key], (left, right, key)
    for key in (*changed, "entrypoint"):
        assert a[key] != b[key], (left, right, key)
    print(f"//{':'.join(left)} and //{':'.join(right)} share {', '.join(shared)}")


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


PRODUCERS = ("cc", "dotnet", "go", "java", "js", "kotlin", "python", "rust", "shell", "swift", "zig")


def producer_report(layers):
    """Locate each data file in the default greeter archives, once per binary."""
    result = {}
    for language in PRODUCERS:
        report, archives = layers[language, "greeter_image"]
        resources = {"greetings": [], "settings": []}
        for group, path in zip(report["groups"], archives, strict=True):
            with tarfile.open(path) as archive:
                for member in archive:
                    for name in resources:
                        if member.name.endswith(f"/_main/resources/{name}.json"):
                            resources[name].append(group["display_name"])
        assert all(len(owners) == 1 for owners in resources.values()), (language, resources)
        owners = {name: values[0] for name, values in resources.items()}
        print(f"{language}: {len(archives)} layers, {owners}")
        result[language] = dict(layers=len(archives), **owners)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--producer-report", type=Path, metavar="FILE",
                        help="also test every producer and write the host layer comparison as JSON")
    args = parser.parse_args()
    flags = ["--config=producers"] if args.producer_report else []
    languages = ("java", "python")
    variants = ("image", "protected", "two_layers", "without_translations")
    targets = [f"//{lang}:greeter_{v}.layer" for lang in languages for v in variants]
    targets.extend(f"//{lang}:inventory_image.layer" for lang in languages)
    targets.extend(["//go:greeter_image.layer", "//shell:greeter_image.layer"])
    layers = {}
    if args.producer_report:
        # Only Swift needs the SDK sysroot. Keep the other toolchains unchanged.
        swift_flags = ["--config=swift"]
        subprocess.run(["bazel", "test", *swift_flags, "//swift:groups_test"], check=True)
        layers.update(build_layers(["//swift:greeter_image.layer"], swift_flags))
        others = [p for p in PRODUCERS if p != "swift"]
        subprocess.run(["bazel", "test", *flags, *[f"//{p}:groups_test" for p in others]], check=True)
        targets.extend(f"//{p}:greeter_image.layer" for p in others if f"//{p}:greeter_image.layer" not in targets)
    layers.update(build_layers(targets, flags))
    for language in languages:
        for variant in variants:
            check(layers, language, variant)
    java = ("java", "greeter_image")
    jvm_layers = ["rules_java#java_runtime", "@@//java/com/example/model:model"]
    check_reuse(layers, ("python", "greeter_image"), ("python", "inventory_image"),
                ["rules_python#runtime", "bottle"], ["other_wheels"])
    check_reuse(layers, java, ("java", "inventory_image"), jvm_layers)
    check_diamond(layers)
    if args.producer_report:
        check_reuse(layers, java, ("kotlin", "greeter_image"), jvm_layers)
        args.producer_report.write_text(json.dumps(producer_report(layers), indent=2) + "\n")
