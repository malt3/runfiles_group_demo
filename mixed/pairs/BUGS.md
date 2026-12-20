# Cross-language runfiles on RC3

All [110 data edges](https://malt3.github.io/runfiles_group_demo/#pairs)
cover the root's runfiles. [Java RC3](https://github.com/malt3/rules_java/commit/883edaf6d4a2411f4de02dacb37b886798d54d59)
fixes both previous coverage defects and [keeps the Python groups separate](#java-preserves-the-python-leaf).

Tested on Linux amd64 with Bazel 9.3.3, `rules_runfiles_group@1.0.0-rc.3`,
`rules_img@99.0.0-dev.20261220.1.6232b6a` and
[eleven pinned RC3 forks](../../MODULE.bazel).

## Differences by consuming ruleset

Each row covers ten foreign dependencies. The first number counts pairs
that keep every nonempty group **and** cover the root's runfiles. Each
other pair is listed once. An intact group has the same name and logical
entries, including symlinks and empty files.

| Root ruleset | Intact | Other data edges |
| --- | ---: | --- |
| `rules_cc`, `rules_js`, `rules_rust` | 10 each | None. These roots serve as controls for both .NET and Kotlin. |
| `rules_dotnet` | 0 | All ten consume partial inputs. See the publish behavior below. |
| `rules_go`, `rules_python`, `rules_shell`, `rules_swift`, `rules_zig` | 8 each | Regroup the .NET publish and Kotlin greeter. |
| `rules_java` | 10 | Preserves all groups and assigns extra .NET and Kotlin outputs to their own groups. |
| `rules_kotlin` | 9 | Regroups the .NET publish. |

### Regrouping with full coverage

In all 11 regrouped pairs, only the group named after the dependency changes.
Compare `//mixed/pairs:go_with_dotnet` with `//mixed/pairs:cc_with_dotnet`,
or replace `dotnet` with `kotlin` in both labels.

- For `//dotnet:publish`, two of three groups stay intact. Both JSON groups
  survive. The membership of `@@//dotnet:publish` changes.
- For `//kotlin:greeter`, seven of eight groups stay intact. The membership of
  `@@//kotlin:greeter` changes. The Java runtime and libraries stay separate.

The Go and Python archives contain the extra publish outputs and Kotlin
metadata. Changes to a group can affect layer reuse even when coverage
passes. Check the **root** before diagnosing the dependency.

### Partial inputs for .NET roots

The [.NET probe](pairs.bzl) puts the dependency in a C# binary's `data`
and tests its self-contained publish. The [C# rule](https://github.com/malt3/rules_dotnet/blob/0bccff74b366b96fd1ccbaf851c7b09054b536a5/dotnet/private/rules/csharp/binary.bzl#L48)
reads `ctx.files.data`. The [publish projection](https://github.com/malt3/rules_dotnet/blob/0bccff74b366b96fd1ccbaf851c7b09054b536a5/dotnet/private/rules/publish_binary/data_groups.bzl#L52-L72)
tracks the files that travel on that edge. A dependency's full runfiles
tree can include other files and links.

For example, `//mixed/pairs:dotnet_with_go` keeps the Go executable group
but omits the two JSON groups. Eight pairs keep just the executable group.
`dotnet_with_python` and `dotnet_with_kotlin` keep zero complete groups.
An incomplete group can still contribute some files. All ten publishes
have complete coverage of their own runfiles. This analysis alone cannot
tell whether the nested binaries can run.

### Recheck the matrix

From the demo root, list all 21 exceptions with the exact target, missing
and extra entry counts, and each changed group's status. Inspect the
[full matrix](https://malt3.github.io/runfiles_group_demo/#pairs) for controls.

```bash
bazel build --config=swift //mixed/pairs:report
jq -c 'to_entries[] | .key as $root | .value | to_entries[] |
  .key as $leaf | .value |
  (.groups | with_entries(select(.value != "kept"))) as $changed |
  select(.missing > 0 or .extra > 0 or ($changed | length) > 0) |
  {target: ("//mixed/pairs:" + $root + "_with_" + $leaf), missing, extra, changed: $changed}
' bazel-bin/mixed/pairs/report.json
```

## Java preserves the Python leaf

The initial [Java RC3 commit](https://github.com/malt3/rules_java/commit/9cc7258f6eeb58953544b55d49be0080c4a58c4d)
combined all seven groups of `//mixed:leaf` into one layer under
`//mixed/pairs:java_with_python`. Coverage passed, but the interpreter,
Bottle, Humanize, shared library and two JSON files lost their independent
layers. The [updated comparison](https://github.com/malt3/rules_java/blob/6721120d40276f5b8adaac492f296398ee675492/java/bazel/rules/runfiles_group_support.bzl#L128-L167)
restores all seven groups. Both runs used the same [Python pin](https://github.com/malt3/rules_python/commit/5171f737ca5c7c8e34378201472637d3cf3fdd41).
The coverage test now checks group identity for all three Java regressions.

```bash
bazel build --config=swift //mixed/pairs:report
jq '.java.python, .go.python' bazel-bin/mixed/pairs/report.json
bazel build --config=producers --output_groups=+runfiles_groups \
  //mixed:leaf_image.layer //mixed/pairs:java_with_python_image.layer
jq -r '.groups[].display_name' bazel-bin/mixed/{leaf,pairs/java_with_python}_image.layer.runfiles_groups.json
```

The two runfiles objects compare unequal even though their 1,756 file
paths match and neither has links or empty entries. The original Java
describer treated this as a partial input and projected the whole tree
into a single group. Check the objects and file paths separately.

```bash
bazel cquery --config=producers 'config(//mixed:leaf, target)' --output=starlark --starlark:expr='(target.default_runfiles == target.data_runfiles, sorted([f.path for f in target.default_runfiles.files.to_list()]) == sorted([f.path for f in target.data_runfiles.files.to_list()]), len(target.data_runfiles.files.to_list()))'
# (False, True, 1756)
```

## Java coverage fixes on RC3

The [two former failures](https://github.com/malt3/runfiles_group_demo/blob/efd962dc9de141dbc4d3364a78988d301e00fa9d/mixed/pairs/BUGS.md#java-drops-default-outputs-on-data-edges)
now run in `//mixed/pairs:java_test`. Java assigns extra default outputs
to a separate `rules_java#outputs/…` group. All three .NET groups and
all eight Kotlin groups survive unchanged.

- `java_with_dotnet` packages all 201 publish files. The nested greeter
  prints `Hello` and exits 0. Previously it exited 154 without `greeter.dll`.
- `java_with_kotlin` now packages `greeter.jdeps` as well as `greeter.jar`.

```bash
bazel test --config=producers //mixed/pairs:java_test
bazel build --config=producers --output_groups=+runfiles_groups \
  //mixed/pairs:java_with_{dotnet,kotlin}_image.layer
jq -r '.groups[].display_name' bazel-bin/mixed/pairs/java_with_{dotnet,kotlin}_image.layer.runfiles_groups.json
```

### Shared Java and Kotlin libraries

The [Kotlin RC3 update](https://github.com/malt3/rules_kotlin/commit/e50d8d09f48fa58b52cda39ce7240a14eeb14111)
gives the Error Prone annotations JAR its own group in `//kotlin:greeter`.
This brings the greeter from seven to eight groups. The ten Kotlin
dependency comparisons keep the same coverage and classifications.
The Java greeter, Java inventory and Kotlin greeter share four identical
compressed layers for the JDK, model, Gson and annotations. Verify the
digests with `python3 check_layers.py --producer-report /tmp/producers.json`.

### Java library reuse and the layer budget

The Java greeter now has nine nonempty groups, including the Error Prone
annotations JAR. With the previous budget of eight, the automatic policy
combined the model JAR and greeter. Inventory and Kotlin still had separate
model layers. The shared budget of nine keeps the model reusable across
all three images. This is an image policy effect.

## Eleven-stage chain

In the [deep image](https://malt3.github.io/runfiles_group_demo/#deep),
all ten edges retain the .NET apphost and its two JSON groups. Java adds
a group with 200 sibling outputs. The Kotlin and Java stages share one JDK.
The only change to an inherited group occurs at Zig → Kotlin. Zig adds
`mixed/deep/kotlin.jdeps` to `@@//mixed/deep:kotlin`. No entry is removed.
The difference matches the Zig → Kotlin pair and preserves coverage.

Run the [chain checks](../../README.md#run-all-eleven-languages-in-one-image)
and inspect the exact change with
`jq '.[] | select(.changed != {})' bazel-bin/mixed/deep/report.json`.

## Python through Go on RC3

[Python RC3](https://github.com/malt3/rules_python/commit/5171f737ca5c7c8e34378201472637d3cf3fdd41)
resolves both Python coverage gaps and the
[RC2 overlap regression](https://github.com/malt3/runfiles_group_demo/blob/da00164f50d12368923a80351731af4f7b7518f5/mixed/pairs/BUGS.md#python-regression-through-go).
The Python consumer keeps two of three .NET groups and seven of eight Kotlin
groups unchanged. Only the executable group in each dependency changes
membership. Both cases now run in the regular Python test.

The [nested example](https://malt3.github.io/runfiles_group_demo/#mixed)
retains 7, 8 and 9 application layers from leaf to bridge to root. All three
share six compressed layers per platform, including the Python runtime
and the leaf-only Humanize wheel. The outer root keeps the Python leaf
separate from the Go bridge. The amd64 chain runs without duplicate paths.

```bash
bazel test --config=producers --build_tests_only //mixed:all //mixed/pairs:python_test
python3 check_layers.py
```
