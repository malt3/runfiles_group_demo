# Runfiles grouping demo

Build the same Python or Java greeter with different image layouts. Each service
has two sample data files, `greetings.json` and `settings.json`. The examples
change which layers contain these files without changing the binary.

Use Bazelisk with the pinned Bazel 9.3.3. [MODULE.bazel](MODULE.bazel) gets
`rules_runfiles_group` **1.0.0-rc.1** from the Bazel Central Registry.
This release candidate is for testing the new API. Wait for a stable release
before you depend on it in production.

[.bazelrc](.bazelrc) also selects the [development registry](https://bazel-contrib.github.io/rules_runfiles_group/)
for snapshots of `rules_img`, `rules_java`, `rules_python`, and
`rules_jvm_external`. You can build the examples without sibling checkouts.

[Explore the image graph](https://malt3.github.io/runfiles_group_demo/) to see
which layers the Java and Python images share.

## Try a bucket, then leave it out

Run these commands from the repository root in Bash. The first builds the
application layers and their JSON reports for the host platform. The second
reads the reports and checks the contents of the layer archives.

```bash
bazel build //{python,java}:greeter_{image,protected,two_layers,without_translations}.layer \
    --output_groups=+runfiles_groups
python3 check_layers.py
```

The [packaging policies](packaging/BUILD.bazel) reuse one bucket across both
languages. The [filegroups](resources/BUILD.bazel) give the two data dependencies
distinct target labels, even when a producer puts plain files in the binary group.

```starlark
runfiles_group_bucket(
    name = "translations",
    patterns = ["//resources/...", "-//resources:settings"],
)

runfiles_group_policy(
    name = "two_layers",
    groups = {"translations": ":translations"},
    rest = "one",
    require_match = True,
)

runfiles_group_policy(
    name = "without_translations",
    drop = ":translations",
    require_match = True,
)
```

The negative pattern leaves settings with the application. The first policy
puts greetings into one layer and everything else into another. The second
omits greetings entirely. A deployment that needs them must supply them separately.

Compare `groups` and `excluded` in the reports. Each group's `members` lists the
original identities, and `bucket` identifies the bucket that created it.

```bash
python3 -m json.tool bazel-bin/python/greeter_two_layers.layer.runfiles_groups.json
python3 -m json.tool bazel-bin/python/greeter_without_translations.layer.runfiles_groups.json
```

## Compare the images

Each target below exists in both `//java` and `//python`. The images share
the same Debian base, Linux amd64 and arm64 platforms, and a budget of eight
application layers. The budget is a soft target. Protected groups stay separate.

| Target | What to look for |
| --- | --- |
| `greeter_image` | The workspace default isolates Bottle and groups the remaining wheels. Other groups merge automatically by weight. |
| `greeter_auto` | Explicit `:auto` bypasses the workspace default. |
| `greeter_protected` | Application code and translations have separate protected buckets. |
| `greeter_by_repo` | `rest = "by_repo"` groups labels by repository, preserving rank and affinity boundaries. |
| `greeter_two_layers` | Translations and the remainder form two application layers. |
| `greeter_without_translations` | Only settings remain from the two sample data files. |

```bash
bazel build //{python,java}:greeter_{image,auto,protected,by_repo,two_layers,without_translations}
```

[The image declarations](packaging/images.bzl) pass a `policy` label to
`image_from_binary` with `use_runfiles_groups = True`. The default images omit
that label, so you can change their policy on the command line.

```bash
bazel build //python:greeter_image.layer --output_groups=runfiles_groups \
    --@rules_runfiles_group//runfiles_group:default_policy=//packaging:without_translations
```

## Reuse a selection

The Python extension publishes a bucket per wheel and another for the entire
hub. The [shared bucket](packaging/shared/BUILD.bazel) includes the hub's public
label. First match wins, so Bottle goes into its own layer even though the hub
also includes it. Only wheels in the binary can match.

```starlark
runfiles_group_policy(
    name = "default",
    groups = {
        "bottle": "@pypi//bottle:runfiles_group",
        "other_wheels": "//packaging/shared:python_distributions",
    },
)
```
