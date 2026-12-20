"""Build the demo layers and check the grouping reports and tar contents."""

import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import tarfile


def emitted_groups(report):
    """Follow the policy plan's group-to-layer links in archive order."""
    groups = report["groups"]
    indices = [layer["group_index"] for layer in report["layers"]]
    # Every demo binary has a describer. Each emitted layer must have an owner.
    assert all(i is not None and 0 <= i < len(groups) for i in indices), indices
    assert len(set(indices)) == len(indices), indices
    inverse = {group: layer for layer, group in enumerate(indices)}
    for i, group in enumerate(groups):
        # The plan also lists groups that emit no files. Their index is null.
        assert group["layer_index"] == inverse.get(i), group
    return [groups[i] for i in indices]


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
        groups = emitted_groups(report)
        assert [layer["archive"] for layer in report["layers"]] == files, path
        if language == "dotnet":
            assert [g["display_name"] for g in groups] == [
                "@@//resources:greetings", "@@//resources:settings", "@@//dotnet:publish",
            ]
        assert [i for i, group in enumerate(groups) if group["executable"]] == [len(groups) - 1]
        result[language, name.removesuffix(".layer")] = report, list(map(Path, files))
    return result


def check(layers, language, variant):
    target = f"greeter_{variant}"
    report, archives = layers[language, target]
    groups = emitted_groups(report)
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
        for group, path in zip(emitted_groups(report), archives):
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
    resources = {f"resources/{name}.json": f"@@//resources:{name}" for name in ("greetings", "settings")}
    shell = {**resources, "go/greet": "@@//go:greeter"}
    for language, expected in (("go", resources), ("shell", shell)):
        report, archives = layers[language, "greeter_image"]
        owners = {name: [] for name in expected}
        for group, path in zip(emitted_groups(report), archives):
            with tarfile.open(path) as archive:
                for member in archive:
                    for name in expected:
                        if member.name.endswith("/_main/" + name):
                            owners[name].append(group["display_name"])
        assert owners == {name: [owner] for name, owner in expected.items()}, owners
        print(f"{language}: one copy of each file, {expected}")


def check_chain(layers):
    """Compare the same Python payload with each of the three binary roots."""
    # Humanize is reachable only through the leaf. The rest of these groups
    # reach the outer Python binary both directly and through the Go bridge.
    common = {
        "rules_python#runtime": "/bin/python3.12",
        "rules_python#pypi/bottle": "/site-packages/bottle.py",
        "rules_python#pypi/humanize": "/site-packages/humanize/__init__.py",
        "@@//mixed:shared": "/_main/mixed/shared.py",
        "@@//resources:greetings": "/_main/resources/greetings.json",
        "@@//resources:settings": "/_main/resources/settings.json",
    }
    digests = {}
    expected = dict(common)
    for stage, filename in [("leaf", "leaf.py"), ("bridge", "relay"), ("root", "root.py")]:
        report, archives = layers["mixed", stage + "_image"]
        executable = "@@//mixed:" + stage
        expected[executable] = "/_main/mixed/" + filename
        names = [g["display_name"] for g in emitted_groups(report)]
        assert sorted(names) == sorted(expected) and names[-1] == executable, (stage, names)
        assert not report["excluded"]
        paths = {}
        for name, path in zip(names, archives, strict=True):
            if name in common:
                with path.open("rb") as stream:
                    digest = hashlib.file_digest(stream, "sha256").digest()
                assert digests.setdefault(name, digest) == digest, (stage, name)
            with tarfile.open(path) as archive:
                for member in archive:
                    if member.isdir():
                        continue
                    assert member.name not in paths, (stage, member.name, paths.get(member.name), name)
                    paths[member.name] = name
        for name, suffix in expected.items():
            owners = [owner for path, owner in paths.items() if path.endswith(suffix)]
            assert owners == [name], (stage, suffix, owners)
        print(f"mixed/{stage}: {len(names)} groups, six common layers, no duplicate paths")
    check_reuse(layers, ("mixed", "leaf_image"), ("mixed/pairs", "java_with_python_image"), list(common))


PRODUCERS = ("cc", "dotnet", "go", "java", "js", "kotlin", "python", "rust", "shell", "swift", "zig")


def check_deep(layers):
    """Match the eleven descriptions to the final image and its actual archives."""
    directory = Path("bazel-bin/mixed/deep")
    stages = json.loads((directory / "report.json").read_text())
    expected = {"@@//mixed/deep:" + p for p in PRODUCERS if p != "dotnet"} | {"@@//dotnet:publish"}
    assert len(stages) == len(expected) and {s["target"] for s in stages} == expected, stages
    inherited = set()
    for stage in stages:
        assert stage["target"] in stage["added"], stage
        # Zig installs Kotlin's extra default output in the existing Kotlin group.
        changes = {}
        if stage["target"] == "@@//mixed/deep:zig":
            changes["@@//mixed/deep:kotlin"] = {"added": [["file", "mixed/deep/kotlin.jdeps"]], "removed": []}
        assert stage["changed"] == changes, stage
        inherited.update(stage["added"])
        assert len(inherited) == stage["total"], stage

    report, archives = layers["mixed/deep", "image"]
    names = [group["display_name"] for group in emitted_groups(report)]
    assert not report["excluded"] and names[-1] == stages[-1]["target"]
    assert len(names) == len(inherited) and set(names) == inherited, names
    # Nested launchers need the logical .runfiles path even through the _main link.
    config = json.loads((directory / "image_config.json").read_text())["config"]
    assert ".runfiles/" in config["WorkingDir"]
    assert "PWD=" + config["WorkingDir"] in config["Env"]
    manifest = json.loads((directory / "image_manifest.json").read_text())
    owners = {}
    blobs = {}
    for name, path, layer in zip(names, archives, manifest["layers"][1:], strict=True):
        with path.open("rb") as stream:
            digest = "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()
        assert digest == layer["digest"] and path.stat().st_size == layer["size"], name
        blobs[name] = dict(digest=digest, size=layer["size"])
        with tarfile.open(path) as archive:
            for member in archive:
                if member.isdir():
                    continue
                assert member.name not in owners, (member.name, owners.get(member.name), name)
                owners[member.name] = name

    publish = "/_main/dotnet/publish/publish/linux-x64/"
    outputs = [owner for path, owner in owners.items() if publish in path]
    assert outputs.count("@@//dotnet:publish") == 1
    assert outputs.count("rules_java#outputs/@@//dotnet:publish") == 200
    for resource in ("greetings", "settings"):
        matches = [owner for path, owner in owners.items() if path.endswith(f"/resources/{resource}.json")]
        assert matches == ["@@//resources:" + resource], matches
    print(f"Deep chain: {len(stages)} binaries, {len(names)} layers, {len(owners)} distinct paths")
    return dict(stages=stages, blobs=blobs)


def producer_report(layers):
    """Locate each data file in the default greeter archives, once per binary."""
    result = {}
    for language in PRODUCERS:
        report, archives = layers[language, "greeter_image"]
        resources = {"greetings": [], "settings": []}
        blobs = []
        libraries = []
        for group, path in zip(emitted_groups(report), archives, strict=True):
            with path.open("rb") as stream:
                digest = "sha256:" + hashlib.file_digest(stream, "sha256").hexdigest()
            blobs.append(dict(group=group["display_name"], digest=digest, size=path.stat().st_size))
            with tarfile.open(path) as archive:
                for member in archive:
                    if language == "zig" and member.name.endswith("/libdictionary.so"):
                        assert group["display_name"] == "@@//zig:dictionary", group
                        libraries.append(member)
                    for name in resources:
                        if member.name.endswith(f"/_main/resources/{name}.json"):
                            resources[name].append(group["display_name"])
        assert all(len(owners) == 1 for owners in resources.values()), (language, resources)
        owners = {name: values[0] for name, values in resources.items()}
        print(f"{language}: {len(archives)} layers, {owners}")
        if language == "zig":
            # The linker and the data alias require two paths to one payload.
            assert len(libraries) == 2, libraries
            original, = [m for m in libraries if m.isfile()]
            link, = [m for m in libraries if m.islnk()]
            assert link.linkname == original.name and original.size > 0
            assert any("/_solib_" in m.name for m in libraries)
            assert any(m.name.endswith("/zig/libdictionary.so") for m in libraries)
        result[language] = dict(layers=len(archives), blobs=blobs, **owners)

    for name in ("greetings", "settings"):
        label = "@@//resources:" + name
        shared = {p: next(b["digest"] for b in row["blobs"] if b["group"] == label)
                  for p, row in result.items() if row[name] == label}
        assert shared.keys() == set(PRODUCERS) and len(set(shared.values())) == 1, shared
        print(f"{name}.json shares one blob across {', '.join(shared)}")
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--producer-report", type=Path, metavar="FILE",
                        help="also test every producer and write the host layer comparison as JSON")
    parser.add_argument("--deep-report", type=Path, metavar="FILE",
                        help="also save the eleven-stage comparison from --producer-report")
    args = parser.parse_args()
    if args.deep_report and not args.producer_report:
        parser.error("--deep-report requires --producer-report")
    flags = ["--config=producers"] if args.producer_report else []
    languages = ("java", "python")
    variants = ("image", "protected", "two_layers", "without_translations")
    targets = [f"//{lang}:greeter_{v}.layer" for lang in languages for v in variants]
    targets.extend(f"//{lang}:inventory_image.layer" for lang in languages)
    targets.extend(["//go:greeter_image.layer", "//shell:greeter_image.layer",
                    "//mixed/pairs:java_with_python_image.layer"])
    targets.extend(f"//mixed:{stage}_image.layer" for stage in ("leaf", "bridge", "root"))
    subprocess.run(["bazel", "test", *flags, "--build_tests_only", "//mixed:all"], check=True)
    layers = {}
    if args.producer_report:
        # Only Swift needs the SDK sysroot. Keep the other toolchains unchanged.
        swift_flags = ["--config=swift"]
        subprocess.run(["bazel", "build", *swift_flags, "//mixed/pairs:report",
                        "//mixed/deep:report", "//mixed/deep:image"], check=True)
        subprocess.run(["bazel", "test", *swift_flags, "--build_tests_only",
                        "//swift:groups_test", "//mixed/pairs:all", "//mixed/deep:all"], check=True)
        layers.update(build_layers(["//swift:greeter_image.layer", "//mixed/deep:image.layer"], swift_flags))
        deep = check_deep(layers)
        if args.deep_report:
            args.deep_report.write_text(json.dumps(deep, indent=2) + "\n")
        others = [p for p in PRODUCERS if p != "swift"]
        subprocess.run(["bazel", "test", *flags, *[f"//{p}:groups_test" for p in others]], check=True)
        targets.extend(f"//{p}:greeter_image.layer" for p in others if f"//{p}:greeter_image.layer" not in targets)
    layers.update(build_layers(targets, flags))
    for language in languages:
        for variant in variants:
            check(layers, language, variant)
    java = ("java", "greeter_image")
    jvm_layers = [
        "rules_java#java_runtime",
        "@@//java/com/example/model:model",
        "@@rules_jvm_external++maven+maven//:com_google_code_gson_gson",
        "@@rules_jvm_external++maven+maven//:com_google_errorprone_error_prone_annotations",
    ]
    check_reuse(layers, ("python", "greeter_image"), ("python", "inventory_image"),
                ["rules_python#runtime", "bottle"], ["other_wheels"])
    check_reuse(layers, java, ("java", "inventory_image"), jvm_layers)
    check_diamond(layers)
    check_chain(layers)
    if args.producer_report:
        check_reuse(layers, java, ("kotlin", "greeter_image"), jvm_layers)
        args.producer_report.write_text(json.dumps(producer_report(layers), indent=2) + "\n")
