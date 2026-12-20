#!/usr/bin/env bash
set -euo pipefail
[[ "$GITHUB_EVENT_NAME" == schedule && "$GITHUB_REF" == refs/heads/main ]]
[[ "$GITHUB_REPOSITORY" == malt3/runfiles_group_demo ]]
api="repos/$GITHUB_REPOSITORY/pages"
gh api "$api" | jq -e '.build_type=="legacy" and .source.branch=="pages" and .source.path=="/"'
git fetch origin refs/heads/pages:refs/remotes/origin/pages
old_site=$(git rev-parse origin/pages)
[[ "$old_site" == "$(jq -er .demo_pages <<<"$DEMO_ROUND")" ]]
git worktree add --detach ../publish "$old_site"
git config user.name 'github-actions[bot]'
git config user.email '41898282+github-actions[bot]@users.noreply.github.com'

# Recreate edits on a fresh runner. Never execute code from the artifact.
python3 demo_round.py --apply
git add MODULE.bazel .bazelrc reviewed.json
git commit -m "Use reviewed $(jq -r .rules_img reviewed.json) and matching producers"
revision=$(git rev-parse HEAD)
python3 - "$GITHUB_SHA" "$revision" <<'PY'
from pathlib import Path
import sys
from demo_round import MODULE, check_page, replace
prefix = "https://github.com/malt3/runfiles_group_demo/blob/"
page = Path("tested/index.html").read_text()
check_page(page, MODULE.read_text())
Path("../publish/index.html").write_text(replace(page, prefix + sys.argv[1] + "/", prefix + sys.argv[2] + "/"))
PY
git -C ../publish commit -m "Render demo $revision" -- index.html
site=$(git -C ../publish rev-parse HEAD)
git push --atomic origin HEAD:refs/heads/main "$site:refs/heads/pages"

# A push with GITHUB_TOKEN alone is insufficient for branch-based Pages.
gh api -X POST "$api/builds"
for attempt in {1..60}; do
  sleep 10
  build=$(gh api "$api/builds/latest")
  [[ "$(jq -r .commit <<<"$build")" == "$site" ]] || continue
  case "$(jq -r .status <<<"$build")" in
    built)
      curl -fsSL --max-time 30 "https://malt3.github.io/runfiles_group_demo/?rev=$site" -o /tmp/live.html
      if cmp -s /tmp/live.html ../publish/index.html; then
        echo "Verified Pages at $site for demo $revision"
        exit 0
      fi ;;
    errored) echo "$build"; exit 1 ;;
  esac
done
echo "Pages verification timed out for $site" >&2
exit 1
