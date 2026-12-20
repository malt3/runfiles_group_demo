# Runfiles grouping demo

Compare how eleven Bazel rulesets package `greetings.json` and `settings.json`.
Change the grouping policy for a binary, follow a shared dependency through
two paths, or compare the layers of two services.

Use Bazelisk with the pinned Bazel 9.3.3. See [MODULE.bazel](MODULE.bazel)
for the exact core, image and eleven fork revisions. The RC3 baseline uses
the Bazel Central Registry and the [development registry](https://bazel-contrib.github.io/rules_runfiles_group/).
Reviewed dev rounds put the frozen [paired registry](https://github.com/malt3/registry)
first for both snapshots. Other dependencies still use the existing fallbacks.
Treat both RC and dev builds as experiments. No sibling checkouts are required.

[Compare all producers](https://malt3.github.io/runfiles_group_demo/#producers)
or [explore the image graph](https://malt3.github.io/runfiles_group_demo/#policies).

## Run all eleven languages in one image

[Inspect every stage](https://malt3.github.io/runfiles_group_demo/#deep)
or run the [chain](mixed/deep/BUILD.bazel) on Linux amd64 with the
[Swift toolchain setup](#compare-the-default-greeters).

```text
Shell → Python → Go → JavaScript → Rust → C++ → Swift → Zig → Kotlin → Java → .NET
```

Each arrow is a single Bazel `data` edge. Each relay prints its language
and starts the next executable. Only the .NET greeter reads the two JSON
files and prints `Hello`. It sits at the leaf because
[.NET takes only direct data outputs](mixed/pairs/BUGS.md#partial-inputs-for-net-roots).

```bash
bazel run --config=swift //mixed/deep:shell
bazel test --config=swift --build_tests_only //mixed/deep:all
bazel build --config=swift //mixed/deep:{image,report}
jq '.[]' bazel-bin/mixed/deep/report.json
```

Read the report from leaf to root. Java keeps the three .NET groups
and gives the other 200 publish files a separate group. Kotlin shares
the Java runtime. Zig adds `kotlin.jdeps` to the Kotlin group. Every
other edge forwards all inherited groups unchanged.

The final image has 19 application layers plus Debian. The full check
compares group membership at every hop, checks the archives for duplicate
paths and verifies their digests against the OCI manifest. It also checks
that the image sets `PWD` to its logical working directory. This lets nested
launchers find the `.runfiles` directory through the `_main` symlink.

```bash
python3 check_layers.py --producer-report /tmp/producers.json --deep-report /tmp/deep.json
```

## Follow Python through a Go binary

[Compare the three images](https://malt3.github.io/runfiles_group_demo/#mixed)
or run the [example](mixed/BUILD.bazel) locally.

```text
Python root ──data──▶ Go bridge ──data──▶ Python leaf ──deps──▶ Humanize
     │                                        │
     └──────────deps──▶ shared ◀────deps───────┘
                          ├── Bottle
                          ├── greetings.json
                          └── settings.json
```

```bash
bazel run //mixed:root
bazel test //mixed:all --build_tests_only
bazel build //mixed:{leaf,bridge,root}_image
python3 check_layers.py
```

The Python leaf, Go bridge and Python root have 7, 8 and 9 application
layers respectively. All three reuse the same six compressed layers on
each platform. These are the interpreter, Bottle, Humanize, the shared
library and the two JSON files. Only the leaf depends on Humanize, so
its group must pass through Go to reach the root. The Python binaries
keep separate launchers and virtual environments.

The tests run the chain and check group names, coverage and overlap. The archive check
also rejects repeated paths, compares SHA-256 digests and checks group
ownership. The automatic policy and a budget of 16 leave the groups separate.

[Python RC3](mixed/pairs/BUGS.md#python-through-go-on-rc3) keeps the leaf and
Humanize separate and resolves the runtime overlap seen on the last RC2 branch tip.

## Compare data edges across rulesets

The [pair matrix](https://malt3.github.io/runfiles_group_demo/#pairs)
uses a minimal root binary with one other language's binary in `data`.
The dependency is the demo greeter, the published app for .NET, or the
Python leaf above. [The probe](mixed/pairs/pairs.bzl) analyzes all 110
directed pairs on Linux amd64 without building 110 images.

```bash
bazel build --config=swift //mixed/pairs:report
cat bazel-bin/mixed/pairs/report.json
bazel test --config=swift --build_tests_only //mixed/pairs:all
```

A group counts as kept when its name and logical entries match the standalone
group exactly, including symlinks and empty files. A consumer can regroup
entries or consume only a subset. Coverage is a separate check against the
root's actual runfiles.

All 110 pairs pass strict coverage checks on RC3. Of these, 89 preserve all
groups, 11 regroup files and 10 .NET roots take partial inputs. Java now
covers the .NET and Kotlin outputs and keeps all seven Python groups.
See the [ruleset comparison](mixed/pairs/BUGS.md#differences-by-consuming-ruleset)
and [Java → Python reproducer](mixed/pairs/BUGS.md#java-preserves-the-python-leaf).

## Compare the default greeters

Every package below has a `greeter_image` target and a `groups_test` that requires
a real describer. The test compares the groups with Bazel's runfiles and rejects
overlapping ownership. The images use the same Debian base and layer budget.

| Package | Rule | What to compare |
| --- | --- | --- |
| [cc](cc/BUILD.bazel) | `cc_binary` | The two resources keep their filegroup labels across data edges. |
| [dotnet](dotnet/BUILD.bazel) | `publish_binary` | A self-contained Linux publish preserves the resource labels from the C# library and the app. |
| [go](go/BUILD.bazel) | `go_binary` | Compare the two reusable resource layers with the shell image below. |
| [java](java/BUILD.bazel) | `java_binary` | Compare the runtime, model JAR, Gson and Error Prone annotations with Kotlin. |
| [js](js/BUILD.bazel) | `js_binary` | The Node runtime, entry point and two JSON files have distinct groups. |
| [kotlin](kotlin/BUILD.bazel) | `kt_jvm_binary` | The Kotlin standard library has its own layer alongside four layers shared with Java. |
| [python](python/BUILD.bazel) | `py_binary` | The default policy isolates Bottle from the other wheels. |
| [rust](rust/BUILD.bazel) | `rust_binary` | Each JSON file retains its filegroup label. |
| [shell](shell/BUILD.bazel) | `sh_binary` | Two libraries reach one Go binary through the same data dependency. |
| [swift](swift/BUILD.bazel) | `swift_binary` | The static Swift standard library travels with the executable. |
| [zig](zig/BUILD.bazel) | `zig_binary` | The linker and a data alias reach the same shared library. Both paths share one copy. |

Use Linux x86-64 with Python 3.11 or later, Clang and LLD at `/usr/bin/ld.lld`.
The first build downloads the language SDKs and builds Cargo Bazel and the
Kotlin compiler tools from source. The Swift SDK needs `libncurses.so.6` at
build time. The Swift configuration uses the SDK sysroot to link against a
glibc version compatible with Debian. If your compiler needs a custom library
path, set `build:swift --action_env=LD_LIBRARY_PATH=/path/to/libs` in a local
`.bazelrc.local` file.

```bash
python3 check_layers.py --producer-report /tmp/producers.json
bazel build --config=producers //{cc,dotnet,js,kotlin,rust,zig}:greeter_image
bazel build --config=swift //swift:greeter_image
```

The report lists application layers in order, with their compressed sizes and
SHA-256 digests. The check verifies that all eleven producers
isolate the two JSON files and share the same two blobs. Select a layer count in
the [comparison](https://malt3.github.io/runfiles_group_demo/#producers) to see
which images reuse each blob.

The .NET publish includes its runtime files beside the apphost. Empty runfiles
groups produce no layer. The seven images in the build commands target the
host. Go, Java, Python and shell also demonstrate multi-platform indexes.

## Trace a shared library through two paths

The [Zig greeter](zig/BUILD.bazel) links `//zig:dictionary` through `deps` and
ships the library through `data` via the alias `//zig:plugin`. The greeter uses
the library to look up the locale in settings and the translation for that
locale. The layer check verifies that the linker path and the original path
both belong to `//zig:dictionary`. A hard link lets them share one file.

## Check producer revisions

```bash
python3 scan_producers.py
python3 -B -m unittest test_scan_producers
```

For [reviewed cloud updates](CLOUD.md), the read-only scanner checks the explicit
`runfiles-group-iteration-N` branches and full SHAs in `reviewed.json`
against the reviewed producer baseline. The demo resolves the dev pair separately. All eleven producers must use the same positive N. A mismatch
stops the check. The following RC behavior applies to the baseline only.

The read-only scan converts `rules_runfiles_group@1.0.0-rc.3` to the exact
branch `runfiles-group-1.0.0-rc3` in each `malt3` fork. It checks the core
dependency at the remote tip and compares all 40 SHA characters with the
override. A force-push can change the tip in either direction. Each new RC
uses its own branch so older reviews stay reproducible.

Exit status 0 means the pins match, 1 means a matching branch changed, and
2 means at least one branch or core version could not be verified.

## Check the layers

Run the following command from the repository root with Python 3.11 or later.
The check follows each report's `layers` list in archive order and checks
the paths against Bazel's outputs. A layer can come from a dependency in
another configuration. Its filename can differ from the image name.

```bash
python3 check_layers.py
```

The check compares the compressed layer digests of the greeter and inventory
services. Java reuses its runtime, model library, Gson and Error Prone
annotations. The full producer check verifies the same four layers in
Kotlin. Python reuses its runtime and Bottle, while adding Tabulate changes
the layer with the other wheels.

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

The shell image contains one copy of the Go executable. Each JSON file
keeps its own layer with the same digest as in the standalone Go image.
The check scans the archives to verify that each file appears exactly once.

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
The zero-based `layer_index` points to an entry in `layers`. A null index
means the group emitted no layer. Each emitted layer links back to its
group through `group_index`. To list the actual archives with their owners,
build the deep image layer and query its report.

```bash
bazel build --config=swift --output_groups=+runfiles_groups //mixed/deep:image.layer
jq -r '.groups as $groups | .layers[] |
  [$groups[.group_index].display_name, .archive] | @tsv' \
  bazel-bin/mixed/deep/image.layer.runfiles_groups.json
```

Inspect the full policy reports for the two Python examples as follows.

```bash
python3 -m json.tool bazel-bin/python/greeter_two_layers.layer.runfiles_groups.json
python3 -m json.tool bazel-bin/python/greeter_without_translations.layer.runfiles_groups.json
```

## Compare the images

Each target below exists in both `//java` and `//python`. The images share
the same Debian base, Linux amd64 and arm64 platforms, and a budget of nine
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
