"""Track the identity groups across every hop, from the leaf to the root."""

load("@rules_runfiles_group//runfiles_group:identity_packager.bzl", "runfiles_groups_identity_aspect")
load("//mixed:identity.bzl", "groups")

def _report_impl(ctx):
    stages = []
    previous = {}
    for binary in reversed(ctx.attr.stages):
        current = {name: files for name, files in groups(ctx, binary).items() if files}
        changes = {}
        for name, before in previous.items():
            after = current.get(name, {})
            if after != before:
                changes[name] = {
                    "added": sorted([entry for entry in after if entry not in before]),
                    "removed": sorted([entry for entry in before if entry not in after]),
                }
        stages.append({
            "target": str(binary.label),
            "added": sorted([name for name in current if name not in previous]),
            "changed": changes,
            "total": len(current),
        })
        previous = current
    out = ctx.actions.declare_file(ctx.label.name + ".json")
    ctx.actions.write(out, json.encode_indent(stages) + "\n")
    return [DefaultInfo(files = depset([out]))]

chain_report = rule(
    implementation = _report_impl,
    attrs = {"stages": attr.label_list(aspects = [runfiles_groups_identity_aspect])},
)
