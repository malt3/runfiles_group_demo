# Reviewed demo round

Keep both repository variables `DEMO_SCHEDULE` and `DEMO_PROMOTE` unset until
the previous writer has been paused, any in-flight run has ended and Dot
has explicitly authorized cutover. The workflow has no push trigger.

## Handoff

Set **one** Actions repository variable, `DEMO_ROUND`, to the JSON object
below after Dot reviews the entire set. This template covers all eleven producers.
Replace every placeholder with the corresponding reviewed value. Never
derive a dev branch from a version or copy an unreviewed remote tip.

```json
{
  "iteration": 1,
  "producer_core_baseline": "1.0.0-rc.3",
  "demo_main": "<current demo main SHA>",
  "demo_pages": "<current demo pages SHA>",
  "registry_url": "https://raw.githubusercontent.com/malt3/registry/<index SHA>",
  "registry_commit": "<index SHA>",
  "rules_runfiles_group": "99.0.0-dev.YYYYMMDD.N.<core prefix>",
  "rules_img": "99.0.0-dev.YYYYMMDD.N.<image prefix>",
  "producers": {
    "rules_cc": {"branch": "runfiles-group-iteration-1", "sha": "<cc full SHA>"},
    "rules_dotnet": {"branch": "runfiles-group-iteration-1", "sha": "<dotnet full SHA>"},
    "rules_go": {"branch": "runfiles-group-iteration-1", "sha": "<go full SHA>"},
    "rules_java": {"branch": "runfiles-group-iteration-1", "sha": "<java full SHA>"},
    "rules_js": {"branch": "runfiles-group-iteration-1", "sha": "<js full SHA>"},
    "rules_kotlin": {"branch": "runfiles-group-iteration-1", "sha": "<kotlin full SHA>"},
    "rules_python": {"branch": "runfiles-group-iteration-1", "sha": "<python full SHA>"},
    "rules_rust": {"branch": "runfiles-group-iteration-1", "sha": "<rust full SHA>"},
    "rules_shell": {"branch": "runfiles-group-iteration-1", "sha": "<shell full SHA>"},
    "rules_swift": {"branch": "runfiles-group-iteration-1", "sha": "<swift full SHA>"},
    "rules_zig": {"branch": "runfiles-group-iteration-1", "sha": "<zig full SHA>"}
  }
}
```

For a later iteration set `iteration` to a positive integer N and all eleven
branches to `runfiles-group-iteration-N`. Select the reviewed pair independently
of N. Its two dev versions must share the registry date and sequence. Each
producer SHA must equal its branch tip and declare the exact shared
`producer_core_baseline` in its MODULE.bazel. Iteration 1 declares BCR
`1.0.0-rc.3` in every producer. Record the reviewed declaration for each
later round explicitly. Independently, the demo root must resolve both dev
versions from the frozen index with matching module and source hashes.
The scanner still follows the original RC convention on historic RC checkouts.

Keep the
existing .NET data restrictions and deep leaf. The updater changes no BUILD
targets or RC archives. All SHAs except version suffixes are full lowercase
commit IDs. Use the latest commit adding both registry module directories,
even when subsequent documentation commits move main. Both archives must
use one immutable archive commit. Each producer must explicitly depend on
the reviewed core. Any rewritten tip needs fresh review.

## Dry runs

In a clean checkout run `python3 -B demo_round.py` for tests and a read-only
scan. Without a handoff, RC drift returns 1 and unavailable RC inputs return 2.
For a reviewed JSON file run the following in a disposable checkout on Linux
amd64 with the prerequisites in README. It edits only the disposable trees.

```bash
git worktree add --detach ../site origin/pages
export DEMO_ROUND="$(cat ../round.json)"
python3 -B demo_round.py --apply --snapshot ../site
git diff -- MODULE.bazel .bazelrc
```

A fresh Bazel graph and lock hashes must select both exact versions from the
frozen registry. The existing pages snapshot.py runs check_layers.py, including
the mixed tests, 110 pairs, deep tests and image, producer archives and
group/layer index checks. It regenerates the embedded data from those builds.
Manual dispatch without a handoff checks the current pins and runs the
full baseline renderer in the disposable workspace. This path never uploads
a candidate or promotes changes. A dispatch with an unchanged handoff skips
the rebuild. For a cold capacity check, leave DEMO_ROUND unset and both
switches off. Check the initial and final disk logs and the job summary for
the free space before the build, lowest available space, peak used and
increase from baseline on each filesystem. Two-second samples can miss
brief peaks. The previous local build used about 21 GB overall. Verify
actual hosted capacity before enabling promotion.

Insufficient runner resources fail the job. Use a larger Linux x64 runner if
necessary. Never waive a failing check. Only a tested change produces an artifact.

## Cutover and recovery

1. After retirement confirmation and explicit approval, reconcile any newer
   demo changes and merge the review branch normally with the switches off.
2. Enter the reviewed handoff under Settings → Secrets and variables → Actions
   → Variables. In Actions → Reviewed demo round → Run workflow choose main.
   This dispatch is always read-only remotely. Inspect the diff and tested-site
   artifact. GitHub requires the workflow on the default branch for dispatch.
3. Set DEMO_SCHEDULE to `on` for hourly checks at minute 17 UTC. Set
   DEMO_PROMOTE to `on` only for approved writes. To change cadence edit the
   cron expression. Cancel any queued or running jobs before replacing or
   withdrawing a handoff. GitHub captures variables when queuing.
4. The scheduled write job revalidates the inputs on a fresh runner. It
   commits the regenerated pins and reviewed.json, relinks the rendered
   page to that commit and pushes both branches in one fast-forward-only
   atomic push. No-op rounds create no commits or builds. It requests
   POST /repos/malt3/runfiles_group_demo/pages/builds with the built-in
   token and checks both the built pages SHA and the public HTML bytes.
   Repository policy must permit contents and Pages writes and both
   fast-forwards. Keep Pages configured to publish from pages at /.
5. Turn off both switches and cancel in-flight runs to stop. A deployment
   error after the atomic push cannot roll back Git. Inspect both tips and
   the Pages build before retrying that build alone. Do not replay a stale
   round or force-push. Submit the next reviewed set with fresh base SHAs.
