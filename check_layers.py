"""Check the grouping reports and tar contents after the README's layer build."""

import json
from pathlib import Path
import tarfile


def check(language, variant):
    directory = Path("bazel-bin") / language
    target = f"greeter_{variant}.layer"
    report = json.loads((directory / f"{target}.runfiles_groups.json").read_text())
    groups = report["groups"]
    assert [i for i, group in enumerate(groups) if group["executable"]] == [len(groups) - 1]
    if variant == "image":
        if language == "python":
            # The first entry claims Bottle before the entire hub matches.
            outputs = {g["display_name"]: [m["name"] for m in g["members"]] for g in groups}
            assert outputs["bottle"] == ["rules_python#pypi/bottle"], outputs
            assert outputs["other_wheels"] == ["rules_python#pypi/humanize"], outputs
        return

    resources = {}
    for index, group in enumerate(groups):
        with tarfile.open(directory / f"{target}_{index}.tgz") as archive:
            for member in archive:
                path = Path(member.name)
                if path.parent.name == "resources" and path.name in ("settings.json", "greetings.json"):
                    resources.setdefault(path.name, []).append(group["bucket"])

    assert len(resources["settings.json"]) == 1, resources
    if variant == "without_translations":
        assert "greetings.json" not in resources, resources
        assert [entry["bucket"] for entry in report["excluded"]] == ["@@//packaging:translations"]
        assert report["excluded"][0]["members"] == [{"type": "label", "name": "@@//resources:greetings"}]
    else:
        assert not report["excluded"]
        assert resources["greetings.json"] == ["@@//packaging:translations"], resources
        assert resources["settings.json"] != resources["greetings.json"], resources
        if variant == "two_layers":
            assert [g["display_name"] for g in groups] == ["translations", "rest"], groups
    print(f"{language}/{target}: {len(groups)} groups, {', '.join(sorted(resources))}")


if __name__ == "__main__":
    for language in ("java", "python"):
        for variant in ("image", "protected", "two_layers", "without_translations"):
            check(language, variant)
