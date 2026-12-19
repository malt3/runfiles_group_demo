"""Probe each directed data edge with a minimal consumer and a real greeter."""

load("@rules_cc//cc:cc_binary.bzl", "cc_binary")
load("@rules_dotnet//dotnet:defs.bzl", "csharp_binary", "publish_binary")
load("@rules_go//go:go_binary.bzl", "go_binary")
load("@rules_java//java:java_binary.bzl", "java_binary")
load("@rules_js//js:defs.bzl", "js_binary")
load("@rules_kotlin//kotlin:jvm.bzl", "kt_jvm_binary")
load("@rules_python//python:py_binary.bzl", "py_binary")
load("@rules_runfiles_group//runfiles_group:identity_packager.bzl", "RunfilesGroupIdentityInfo", "runfiles_groups_identity_aspect")
load("@rules_runfiles_group//runfiles_group:packager.bzl", "packager")
load("@rules_runfiles_group//runfiles_group:runfiles_group_analysis_test.bzl", "runfiles_group_analysis_test")
load("@rules_rust//rust:defs.bzl", "rust_binary")
load("@rules_shell//shell:sh_binary.bzl", "sh_binary")
load("@rules_swift//swift:swift_binary.bzl", "swift_binary")
load("@rules_zig//zig:defs.bzl", "zig_binary")

_LEAVES = {
    "cc": "//cc:greeter",
    "dotnet": "//dotnet:publish",
    "go": "//go:greeter",
    "java": "//java/com/example/greeter",
    "js": "//js:greeter",
    "kotlin": "//kotlin:greeter",
    "python": "//mixed:leaf",
    "rust": "//rust:greeter",
    "shell": "//shell:greeter",
    "swift": "//swift:greeter",
    "zig": "//zig:greeter",
}

# These consumers also install default outputs outside the leaf's runfiles.
# Keep strict reproducers available while the report measures the missing files.
_GAPS = {
    "java_with_dotnet": 200,
    "java_with_kotlin": 1,
    "python_with_dotnet": 200,
    "python_with_kotlin": 1,
}

def _consumer(language, name, data):
    if language == "cc":
        cc_binary(name = name, srcs = ["probe.cc"], data = data)
    elif language == "dotnet":
        csharp_binary(name = name + "_app", srcs = ["Probe.cs"], data = data, target_frameworks = ["net11.0"])
        publish_binary(name = name, binary = ":" + name + "_app", self_contained = True, target_framework = "net11.0")
    elif language == "go":
        go_binary(name = name, srcs = ["probe.go"], data = data, pure = "on")
    elif language == "java":
        java_binary(name = name, srcs = ["Probe.java"], data = data, main_class = "Probe")
    elif language == "js":
        js_binary(name = name, entry_point = "probe.js", data = data, copy_data_to_bin = False)
    elif language == "kotlin":
        kt_jvm_binary(name = name, srcs = ["Probe.kt"], data = data, main_class = "ProbeKt")
    elif language == "python":
        py_binary(name = name, srcs = ["probe.py"], data = data, main = "probe.py")
    elif language == "rust":
        rust_binary(name = name, srcs = ["probe.rs"], data = data, edition = "2021")
    elif language == "shell":
        sh_binary(name = name, srcs = ["probe.sh"], data = data)
    elif language == "swift":
        swift_binary(name = name, srcs = ["main.swift"], data = data)
    elif language == "zig":
        zig_binary(name = name, main = "probe.zig", data = data)
    else:
        fail("Unknown consumer: " + language)

def _entries(rf):
    # Compare paths, including the targets of runfiles links. A toolchain
    # transition can produce distinct File objects for the same logical path.
    result = {("file", f.short_path): True for f in rf.files.to_list()}
    for kind, links in [("link", rf.symlinks), ("root", rf.root_symlinks)]:
        for link in links.to_list():
            result[(kind, link.path, link.target_file.short_path)] = True
    for path in rf.empty_filenames.to_list():
        result[("empty", path)] = True
    return result

def _groups(ctx, binary):
    info = binary[RunfilesGroupIdentityInfo]
    if info.fallback != None:
        fail("Missing describer for " + str(binary.label))
    result = packager.finalize(ctx, info, packager.IDENTITY_OPS, aspect_hints = [])
    return {
        packager.name_str(g.name): _entries(packager.runfiles(ctx, g.handle))
        for g in result.groups
    }

_Coverage = provider(fields = {"issues": "Changes from the known coverage gaps."})

def _report_impl(ctx):
    issues = []
    leaves = {name: _groups(ctx, binary) for name, binary in ctx.attr.leaves.items()}
    report = {}
    for pair, binary in ctx.attr.consumers.items():
        root, leaf = pair.split("_with_")
        actual = _groups(ctx, binary)
        present = _entries(binary[DefaultInfo].default_runfiles)
        statuses = {}
        for group, entries in leaves[leaf].items():
            if not entries:
                continue
            retained = actual.get(group, {})
            if not all([entry in present for entry in entries]):
                statuses[group] = "absent"
            elif retained == entries:
                statuses[group] = "kept"
            else:
                statuses[group] = "regrouped"

        # Check the entire root separately. Even with every leaf group intact,
        # a data edge can also install outputs absent from the leaf's runfiles.
        covered = {entry: True for entries in actual.values() for entry in entries}
        missing = sorted([entry[1] for entry in present if entry not in covered])
        extra = sorted([entry[1] for entry in covered if entry not in present])
        if extra or len(missing) != _GAPS.get(pair, 0):
            issues.append("{}: expected {} missing, got {} missing and {} extra. Examples: {}".format(
                pair,
                _GAPS.get(pair, 0),
                len(missing),
                len(extra),
                (missing + extra)[:3],
            ))
        if missing:
            outputs = {f.short_path: True for f in ctx.attr.leaves[leaf][DefaultInfo].files.to_list()}
            if not all([path in outputs for path in missing]):
                issues.append("Unexpected ungrouped files for {}: {}".format(pair, missing[:5]))
        report.setdefault(root, {})[leaf] = {
            "groups": statuses,
            "missing": len(missing),
            "extra": len(extra),
            "examples": missing[:3],
        }
    out = ctx.actions.declare_file(ctx.label.name + ".json")
    ctx.actions.write(out, json.encode_indent(report) + "\n")
    return [DefaultInfo(files = depset([out])), _Coverage(issues = issues)]

_report = rule(
    implementation = _report_impl,
    attrs = {
        "consumers": attr.string_keyed_label_dict(aspects = [runfiles_groups_identity_aspect]),
        "leaves": attr.string_keyed_label_dict(aspects = [runfiles_groups_identity_aspect]),
    },
)

def _coverage_test_impl(ctx):
    issues = ctx.attr.report[_Coverage].issues
    return [AnalysisTestResultInfo(success = not issues, message = "\n".join(issues))]

# A changed baseline must still leave a report to inspect.
_coverage_test = rule(
    implementation = _coverage_test_impl,
    attrs = {"report": attr.label(providers = [_Coverage])},
    analysis_test = True,
)

def producer_pairs():
    """Exercise every foreign binary as the only data dependency of a root."""
    pairs = {}
    for root in _LEAVES:
        targets = []
        for leaf, label in _LEAVES.items():
            if root == leaf:
                continue
            name = root + "_with_" + leaf
            _consumer(root, name, [label])
            pairs[name] = ":" + name
            if name in _GAPS:
                runfiles_group_analysis_test(
                    name = name + "_strict_test",
                    size = "small",
                    binaries = [":" + name],
                    overlapping_group_behavior = "error",
                    require_describer = True,
                    tags = ["manual"],
                )
            else:
                targets.append(":" + name)
        runfiles_group_analysis_test(
            name = root + "_test",
            size = "small",
            binaries = targets,
            overlapping_group_behavior = "error",
            require_describer = True,
        )
    _report(name = "report", leaves = _LEAVES, consumers = pairs)
    _coverage_test(name = "coverage_test", size = "small", report = ":report")
