# Missing outputs on cross-language data edges

Reproduced on Linux amd64 with Bazel 9.3.3, `rules_runfiles_group@1.0.0-rc.2`
and `rules_img@99.0.0-dev.20261219.3.1292044`. See the [pins](../../MODULE.bazel)
and [pairwise results](https://malt3.github.io/runfiles_group_demo/#pairs).

**Java and Python both forward every standalone group of the dependency, yet
leave some of the root binary's runfiles unclaimed.** The missing paths are
default outputs of the dependency that the root adds on its `data` edge. The
identity packager finds the gaps before any image policy or layer budget applies.

| Root | Sole data dependency | Ungrouped files per root | Effect on grouped image layers |
| --- | --- | ---: | --- |
| `java_binary`, `py_binary` | [Self-contained .NET publish](../../dotnet/BUILD.bazel) | 200 | The nested greeter cannot start. |
| `java_binary`, `py_binary` | [Kotlin JVM binary](../../kotlin/BUILD.bazel) | 1 | The dependency metadata file `kotlin/greeter.jdeps` is absent. |
| `go_binary` | Either target above | 0 | Both sets of outputs are covered. |

## Reproduce the four failures

Run these commands in Bash at the demo root. The first command runs four
strict checks and should fail on the affected revisions. Use an individual
label to test one fix. The second command builds the six sets of archives,
including the Go controls.

```bash
bazel test --config=producers --keep_going --test_output=errors \
  //mixed/pairs:{java,python}_with_{dotnet,kotlin}_strict_test
bazel build --config=producers --output_groups=+runfiles_groups \
  //mixed/pairs:{java,python,go}_with_{dotnet,kotlin}_image.layer
```

To inspect one case, read the exact archives returned by Bazel. Change
`python` to `java` or `go` to compare the results.

```bash
target=//mixed/pairs:python_with_dotnet_image.layer
bazel cquery --config=producers "config($target, target)" --output=files |
  while read -r archive; do tar tzf "$archive"; done |
  grep '/dotnet/publish/publish/linux-x64/'
```

### .NET runtime failure

Java and Python each ship only the apphost in that directory. The Go control
ships 201 files there. Running `dotnet/publish/publish/linux-x64/greeter`
relative to each image's working directory on the Debian base gave exit 154
for Java and Python. The apphost reported that `greeter.dll` did not exist.
The Go control printed `Hello` and exited 0. Other missing files include
`greeter.runtimeconfig.json`, `greeter.deps.json` and `translations.dll`.

The [.NET publish rule](https://github.com/malt3/rules_dotnet/blob/2a1c70822ac71a5738a81488bb200f1b8896cd2e/dotnet/private/rules/publish_binary/publish_binary.bzl#L364-L398)
separates sibling outputs in `DefaultInfo.files` from its runfiles. The
standalone publish and the two nested cases exercise different edges.

### Kotlin coverage failure

The Java and Python layers include `kotlin/greeter.jar` and omit
`kotlin/greeter.jdeps`. Both paths occur in the Go layers. The missing file
is build metadata. This check establishes a mismatch with Bazel's runfiles.
It does not establish a Kotlin startup failure. See the
[Kotlin handling of extra data outputs](https://github.com/malt3/rules_kotlin/blob/a8367dd729c23bcb66435c7ad145feebf71267e2/kotlin/internal/jvm/runfiles_groups.bzl#L89-L112).

## Where to investigate

- [rules_python](https://github.com/malt3/rules_python/blob/68b2c4b06fe352613b5ac2d627194a3ef1d30e38/python/private/runfiles_groups.bzl#L362-L394)
  forwards described foreign targets in `_library_edges()._project`. The
  fallback separately accounts for default outputs and data runfiles.
- [rules_java](https://github.com/malt3/rules_java/blob/16f7ee2724fd121fc9bb3906be6a4b6f790c332c/java/bazel/rules/runfiles_group_support.bzl#L119-L122)
  uses `merge_from("data", fallback = "synthesize")`. A dependency with a
  describer takes the forwarding path, so the fallback cannot fill this gap.
- [rules_go](https://github.com/malt3/rules_go/blob/934eff38041059721e819615b169ad7b81e262b0/go/private/rules/runfiles_group/describers.bzl#L43-L99)
  provides a working comparison. It checks which runfiles the edge installs
  and adds default outputs that the forwarded groups do not already cover.

A fix should preserve the forwarded groups and claim only the extra files
that the consuming rule actually installs. Check for overlap as well as
completeness. Once a strict test passes, remove that pair from `_GAPS` in
[pairs.bzl](pairs.bzl) so it runs with the other passing pairs.
