#!/usr/bin/env bash
set -euo pipefail
input=.github/validation/img-5-mixed-4-kotlin-3.json
base=$(jq -er .demo_main "$input")
[[ "$(git ls-remote origin refs/heads/main | cut -f1)" == "$base" ]]
git merge-base --is-ancestor "$base" HEAD
git diff --exit-code "$base" HEAD -- . ':!.github' ':!CLOUD.md' ':!README.md' ':!demo_round.py' ':!test_demo_round.py' ':!scan_producers.py'
echo 'rules_img candidate 5 mixed smoke only: ten iteration-4 forks and iteration-3 Kotlin'
PYTHONPATH=.:.github/validation python3 -B -m unittest test_demo_round test_scan_producers test_partial
PYTHONPATH=. python3 -Bu .github/validation/partial.py --smoke
git diff -- MODULE.bazel .bazelrc
python3 - <<'PY'
import json
from pathlib import Path
page = Path("../site/index.html").read_text()
site = json.loads(page.split('<script id="snapshot" type="application/json">')[1].split('</script>')[0])
print(site['versions'], sum(map(len, site['pairs'].values())), "pairs", len(site['deep']['stages']), "stages", len(site['examples']), "rendered examples")
PY
# Only add a loader to the disposable working tree, after checking the images.
expected=$(jq -er .config.digest bazel-bin/mixed/deep/image_manifest.json)
config=bazel-bin/mixed/deep/image_config.json
[[ "sha256:$(sha256sum "$config" | cut -d' ' -f1)" == "$expected" ]]
base64 -w 120 "$config" | sed 's/^/OCI_CONFIG_BASE64 /'
jq -c '.rootfs.diff_ids' "$config" > "$RUNNER_TEMP/built-diffids.json"
bazel --version
docker version --format 'Docker client {{.Client.Version}}, server {{.Server.Version}}'
sed -i '1i load("@rules_img//img:load.bzl", "image_load")' mixed/deep/BUILD.bazel
echo 'image_load(name = "validate_load", image = ":image", tag = "demo-validation:img-5-mixed-4-kotlin-3")' >> mixed/deep/BUILD.bazel
bazel run --config=swift //mixed/deep:validate_load
actual=$(docker image inspect demo-validation:img-5-mixed-4-kotlin-3 --format '{{.Id}}')
echo "Expected $expected, Docker loaded $actual"
[[ "$actual" == "$expected" ]]
docker image inspect "$actual" --format '{{json .RootFS.Layers}}' | jq -c '.' > "$RUNNER_TEMP/loaded-diffids.json"
diff -u "$RUNNER_TEMP/built-diffids.json" "$RUNNER_TEMP/loaded-diffids.json"
echo "Ordered Docker DiffIDs match the built config"
output=$(docker run --rm --network none "$actual")
echo "$output"
[[ "$output" == $'Shell\nPython\nGo\nJavaScript\nRust\nC++\nSwift\nZig\nKotlin\nJava\nHello' ]]
