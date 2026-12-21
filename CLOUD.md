# Reviewed demo round

The current staging workflow is manual-only, read-only and restricted to
`cloud/demo-rounds`. It takes its inputs from the frozen
[rules_img candidate 5 mixed smoke handoff](.github/validation/img-5-mixed-4-kotlin-3.json) with ten iteration-4 forks and iteration-3 Kotlin. This exact file is accepted only by the staging smoke check. It cannot be promoted. It ignores all
repository variables. The one-time staging push trigger was removed after
[hosted validation](https://github.com/malt3/runfiles_group_demo/actions/runs/50665772102).
The loader checks Docker's image ID against the original manifest config digest
and runs the container without networking. No deployment job is installed.

## Handoff

For a future approved update, use one reviewed JSON object. This template covers all eleven producers.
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
The hosted job samples disk use every two seconds. The cold iteration 2
build used 20.51 GiB above baseline with at least 67.70 GiB available.

## Cutover boundary

Before installing a manual entry point on main, obtain installation approval.
The minimal change is the workflow_dispatch registration for demo.yml on main
with contents read permission and no writer, deployment or schedule. Dispatch
the staging ref only. Recheck the frozen base before use. Installing a workflow
changes main, so the tested handoff must be refreshed after installation.

A future scheduled writer needs separate approval. Bind it to a specific
reviewed handoff, revalidate both branch bases and every producer tip before
writing, and keep the exact Docker check. The earlier promotion script is
inactive. Do not run it as part of validation.
