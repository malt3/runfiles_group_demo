"""Probe each directed data edge with a minimal consumer and a real greeter."""

load("@rules_cc//cc:cc_binary.bzl", "cc_binary")
load("@rules_dotnet//dotnet:defs.bzl", "csharp_binary", "publish_binary")
load("@rules_go//go:go_binary.bzl", "go_binary")
load("@rules_java//java:java_binary.bzl", "java_binary")
load("@rules_js//js:defs.bzl", "js_binary")
load("@rules_kotlin//kotlin:jvm.bzl", "kt_jvm_binary")
load("@rules_python//python:py_binary.bzl", "py_binary")
load("@rules_runfiles_group//runfiles_group:identity_packager.bzl", "runfiles_groups_identity_aspect")
load("@rules_runfiles_group//runfiles_group:runfiles_group_analysis_test.bzl", "runfiles_group_analysis_test")
load("@rules_rust//rust:defs.bzl", "rust_binary")
load("@rules_shell//shell:sh_binary.bzl", "sh_binary")
load("@rules_swift//swift:swift_binary.bzl", "swift_binary")
load("@rules_zig//zig:defs.bzl", "zig_binary")
load("//mixed:identity.bzl", "entries", "groups")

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

_Coverage = provider(fields = {"issues": "Runfiles coverage and group identity issues."})

def _report_impl(ctx):
    issues = []
    leaves = {name: groups(ctx, binary) for name, binary in ctx.attr.leaves.items()}
    report = {}
    for pair, binary in ctx.attr.consumers.items():
        root, leaf = pair.split("_with_")
        actual = groups(ctx, binary)
        present = entries(binary[DefaultInfo].default_runfiles)
        statuses = {}
        for group, members in leaves[leaf].items():
            if not members:
                continue
            retained = actual.get(group, {})
            if not all([entry in present for entry in members]):
                statuses[group] = "absent"
            elif retained == members:
                statuses[group] = "kept"
            else:
                statuses[group] = "regrouped"

        # A projection can cover every file while collapsing the entire leaf.
        if root == "java" and leaf in ("dotnet", "kotlin", "python"):
            changed = [name for name, status in statuses.items() if status != "kept"]
            if changed:
                issues.append("{}: expected intact groups, changed {}".format(pair, changed))

        # Check the entire root separately. Even with every leaf group intact,
        # a data edge can also install outputs absent from the leaf's runfiles.
        covered = {entry: True for members in actual.values() for entry in members}
        missing = sorted([entry[1] for entry in present if entry not in covered])
        extra = sorted([entry[1] for entry in covered if entry not in present])
        if missing or extra:
            issues.append("{}: {} missing and {} extra. Examples: {}".format(
                pair,
                len(missing),
                len(extra),
                (missing + extra)[:3],
            ))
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

# Leave a report to inspect even when a coverage test fails.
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
