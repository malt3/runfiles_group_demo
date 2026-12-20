# Cross-language runfiles on RC3

Two of the [110 data edges](https://malt3.github.io/runfiles_group_demo/#pairs)
leave files in the root's default runfiles without a group. Both roots are
Java binaries. The identity packager detects the gaps before image grouping
policies or layer budgets apply.

Tested on Linux amd64 with Bazel 9.3.3, `rules_runfiles_group@1.0.0-rc.3`,
`rules_img@99.0.0-dev.20261219.4.221c6af` and the
[Java Git override](https://github.com/malt3/rules_java/commit/16f7ee2724fd121fc9bb3906be6a4b6f790c332c).
The [module](../../MODULE.bazel) pins Java at the previous registry commit and the other
ten forks at their RC3 tips.

## Java drops default outputs on data edges

| Data dependency | Standalone groups kept | Missing from Java image | Python and Go controls |
| --- | ---: | --- | --- |
| [Self-contained .NET publish](../../dotnet/BUILD.bazel) | 3 of 3 | 200 of 201 publish files | All 201 files present |
| [Kotlin binary](../../kotlin/BUILD.bazel) | 7 of 7 | `kotlin/greeter.jdeps` | Both the JAR and the metadata present |

**.NET startup fails.** Only the apphost survives in the publish directory.
Running `dotnet/publish/publish/linux-x64/greeter` from the image working
directory on the Debian base exits 154 because `greeter.dll` is missing.
The same command prints `Hello` and exits 0 under Python and Go.

**Kotlin loses build metadata.** The JAR survives. The missing `.jdeps`
file proves a coverage mismatch. We have no evidence of a Kotlin startup failure.

The extra files are default outputs installed by the consumer in addition
to the dependency's own runfiles. Inspect the
[Java data merge](https://github.com/malt3/rules_java/blob/16f7ee2724fd121fc9bb3906be6a4b6f790c332c/java/bazel/rules/runfiles_group_support.bzl#L118-L122).
It uses `fallback = "synthesize"` and the dependency already has a describer.
Compare the [Go data handler](https://github.com/malt3/rules_go/blob/1dbffb2d899ea67674572f5927931dd2d9d676a0/go/private/rules/runfiles_group/describers.bzl#L43-L76)
and [Python edge planning](https://github.com/malt3/rules_python/blob/5171f737ca5c7c8e34378201472637d3cf3fdd41/python/private/runfiles_groups.bzl#L567-L585).
Preserve the forwarded groups and claim only the additional outputs that
Java actually installs.

### Reproduce the Java failures

Run from the demo root in Bash. Both manual tests should fail on these pins.
The regular coverage test checks the exact missing counts and flags fixes
as well as regressions. Remove a resolved pair from `_GAPS` in
[pairs.bzl](pairs.bzl) to include it in the regular Java test.

```bash
bazel test --config=producers --keep_going --test_output=errors \
  //mixed/pairs:java_with_{dotnet,kotlin}_strict_test
bazel build --config=producers --output_groups=+runfiles_groups \
  //mixed/pairs:{java,python,go}_with_{dotnet,kotlin}_image.layer
```

Count the publish files in Bazel's actual layer archives. Expect 1 for Java
and 201 each for Python and Go.

```bash
for root in java python go; do
  target=//mixed/pairs:${root}_with_dotnet_image.layer
  echo "$target"
  bazel cquery --config=producers "config($target, target)" --output=files |
    while read -r archive; do tar tzf "$archive"; done |
    grep -c '/dotnet/publish/publish/linux-x64/'
done
```

## Python through Go on RC3

[Python RC3](https://github.com/malt3/rules_python/commit/5171f737ca5c7c8e34378201472637d3cf3fdd41)
resolves both Python coverage gaps and the
[RC2 overlap regression](https://github.com/malt3/runfiles_group_demo/blob/da00164f50d12368923a80351731af4f7b7518f5/mixed/pairs/BUGS.md#python-regression-through-go).
The Python consumer keeps two of three .NET groups and six of seven Kotlin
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
