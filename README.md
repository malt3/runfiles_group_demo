# Runfiles grouping demo

Build the same Python or Java greeter with different image layouts. Each service
has two sample data files, `greetings.json` and `settings.json`. The examples
change which layers contain these files without changing the binary.

Use Bazelisk to run the pinned Bazel 9.3.3. The [development registry](https://bazel-contrib.github.io/rules_runfiles_group/)
in [`.bazelrc`](.bazelrc) supplies the pinned rules and prebuilt image tool.
No local ruleset checkouts are required.

## Try a bucket, then leave it out

Run these commands from the repository root in Bash. The first builds the
application layers and their JSON reports for the host platform. The second
reads the reports and checks the contents of the layer archives.

```bash
bazel build //{python,java}:greeter_{protected,two_layers,without_translations}.layer \
    --output_groups=+runfiles_groups
python3 check_layers.py
```

The [packaging policies](packaging/BUILD.bazel) reuse one bucket across both
languages. The [filegroups](resources/BUILD.bazel) give the two data dependencies
distinct target labels, even when a producer puts plain files in the binary group.

```starlark
runfiles_group_bucket(
    name = "translations",
    include = ["//resources/..."],
    exclude = ["//resources:settings"],
    require_match = True,
)

runfiles_group_policy(
    name = "two_layers",
    buckets = [
        ":translations",
        "@rules_runfiles_group//runfiles_group:match_all",
    ],
)

runfiles_group_policy(
    name = "without_translations",
    exclude_buckets = [":translations"],
)
```

* **`exclude` on the bucket** leaves settings available to the rest of the policy.
  In `two_layers`, greetings get a dedicated layer and `match_all` collects
  everything else, including settings, into a second layer.
* **`exclude_buckets` on the policy** omits greetings from the package.
  Settings stay in the image. The sample data is optional. For required files,
  make sure the deployment supplies them separately.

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
| `greeter_image` | The workspace default protects Python distributions in up to two groups. Other groups merge automatically by weight. |
| `greeter_auto` | Explicit `:auto` bypasses the workspace default. |
| `greeter_protected` | Application code and translations have separate protected buckets. |
| `greeter_by_repo` | `grouping.by_repo` groups labels in the main and Maven repositories, preserving rank and affinity boundaries. |
| `greeter_two_layers` | Translations and the remainder form two application layers. |
| `greeter_without_translations` | Only settings remain from the two sample data files. |

```bash
bazel build //{python,java}:greeter_{image,auto,protected,by_repo,two_layers,without_translations}
```

[The image declarations](packaging/images.bzl) pass a policy label to
`image_from_binary` with `use_runfiles_groups = True`. The default images omit
that label, so you can change their policy on the command line.

```bash
bazel build //python:greeter_image.layer --output_groups=runfiles_groups \
    --@rules_runfiles_group//runfiles_group:default_policy=//packaging:without_translations
```

## Reuse a selection

The [shared bucket](packaging/shared/BUILD.bazel) selects named groups with
`rules_python#pypi/*`, including Bottle and Humanize. The default policy
composes it through `deps` and sets `max_groups = 2` to opt into weight-aware
merging. To isolate a few large distributions in another project, replace
the wildcard with names such as `rules_python#pypi/torch` and
`rules_python#pypi/jax`.

Label patterns such as `//java/...` and `//python:__subpackages__` select
existing groups in a package tree. They resolve where the bucket is declared
and do not add dependencies to the binary.
