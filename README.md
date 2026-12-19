# Runfiles grouping demo

Compare how Java, Python, Go and shell targets package `greetings.json` and
`settings.json`. Change the grouping policy for a binary, follow a shared
dependency through two paths, or compare the layers of two services.

Use Bazelisk with the pinned Bazel 9.3.3. [MODULE.bazel](MODULE.bazel) gets
`rules_runfiles_group` **1.0.0-rc.2** from the Bazel Central Registry.
This release candidate is for testing the new API. Wait for a stable release
before you depend on it in production.

[.bazelrc](.bazelrc) also selects the [development registry](https://bazel-contrib.github.io/rules_runfiles_group/)
for snapshots of `rules_img`, `rules_java` and `rules_jvm_external`. Git overrides
pin the [Go](https://github.com/malt3/rules_go/tree/runfiles-group-1.0.0-rc1),
[Python](https://github.com/malt3/rules_python/tree/malt3/runfiles-group-describers)
and [shell](https://github.com/malt3/rules_shell/tree/runfiles-group-1.0.0-rc1)
describers. You can build without sibling checkouts.

[Explore the image graph](https://malt3.github.io/runfiles_group_demo/) to
compare builds on Linux amd64 and arm64.

## Check the layers

Run the following command from the repository root with Python 3.11 or later.
It builds the host layers and reports, then asks Bazel for the actual archives.
Some come from dependencies and have no numbered file next to the image.

```bash
python3 check_layers.py
```

The check compares the compressed layer digests of the greeter and inventory
services. Java reuses the runtime and model library. Python reuses its runtime
and Bottle, while adding Tabulate changes the layer with the other wheels.

## Follow a diamond through a data dependency

```bash
bazel run //go:greeter
bazel run //shell:greeter
bazel build //go:greeter_image //shell:greeter_image
```

The [Go greeter](go/main.go) prints `Hello` using the configured locale.
The [shell greeter](shell/BUILD.bazel) calls it twice, printing `Hello` and
`Hallo`. The two libraries reach the same executable.

```text
//shell:greeter
    ├── deps → :default_locale ─┐
    └── deps → :german ─────────┴── deps → :common ── data → //go:greeter
```

In the standalone image, `rules_go#data` holds both JSON files. In the shell
image, the `//go:greeter` group contains the Go executable and both files.
The check scans the archives to verify each appears exactly once.

## Try a bucket, then leave it out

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
