import json
import unittest
from unittest.mock import patch

import demo_round as d
from check_layers import emitted_groups


class RoundTest(unittest.TestCase):
    def setUp(self):
        self.data = dict(iteration=1, producer_core_baseline="1.0.0-rc.3",
                         registry_commit="1"*40, registry_url=d.REG+"1"*40,
                         demo_main="2"*40, demo_pages="3"*40,
                         rules_runfiles_group="99.0.0-dev.20261220.2.1234567",
                         rules_img="99.0.0-dev.20261220.2.abcdef0",
                         producers={n: dict(branch="runfiles-group-iteration-1", sha="4"*40) for n in d.NAMES})

    def check_producers(self, declaration, tip="4"*40):
        from io import BytesIO
        from subprocess import CompletedProcess
        source = d.render(d.MODULE.read_text(), d.RC.read_text(), self.data)[d.MODULE]
        ref = "refs/heads/runfiles-group-iteration-1"
        module = f'bazel_dep(name = "rules_runfiles_group", version = "{declaration}")'
        result = CompletedProcess([], 0, stdout=f"{tip}\t{ref}\n")
        with patch("scan_producers.subprocess.run", return_value=result), \
             patch("scan_producers.urlopen", side_effect=lambda *a, **kw: BytesIO(module.encode())), \
             patch("builtins.print"):
            d.verify(self.data, source)

    def graph(self, core, image, digest="expected"):
        graph = f"rules_runfiles_group@{core}\nrules_img@{image}"
        lock = json.dumps({"registryFileHashes": {"index": digest}})
        with patch.object(d, "output", return_value=graph), patch.object(d.Path, "read_text", return_value=lock):
            d.resolution(self.data, {"index": "expected"})

    def test_rc3_declarations_dev_root(self):
        d.validate(self.data)
        self.check_producers("1.0.0-rc.3")
        self.graph(self.data[d.CORE], self.data[d.IMG])

    def test_wrong_declaration(self):
        with self.assertRaisesRegex(ValueError, "expected 1.0.0-rc.3"):
            self.check_producers(self.data[d.CORE])

    def test_wrong_tip(self):
        with self.assertRaisesRegex(ValueError, "changed"):
            self.check_producers("1.0.0-rc.3", "5"*40)

    def test_wrong_graph_or_hash(self):
        core, image = self.data[d.CORE], self.data[d.IMG]
        for args in [("1.0.0-rc.3", image), (core, "1.0.0"), (core, image, "wrong")]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                self.graph(*args)

    def test_missing_baseline(self):
        del self.data["producer_core_baseline"]
        with self.assertRaises(ValueError):
            d.validate(self.data)

    @patch("builtins.print")
    def test_numbered_iteration(self, _print):
        for n in (1, 12):
            self.data["iteration"] = n
            for pin in self.data["producers"].values():
                pin["branch"] = f"runfiles-group-iteration-{n}"
            d.validate(self.data)
            source = d.render(d.MODULE.read_text(), d.RC.read_text(), self.data)[d.MODULE]
            with patch.object(d, "check", return_value=(0, "current")) as check:
                d.verify(self.data, source)
                self.assertEqual(check.call_count, 11)
                self.assertEqual({call.args[2] for call in check.call_args_list},
                                 {f"runfiles-group-iteration-{n}"})

    def test_wrong_branch_or_number(self):
        for branch in ("runfiles-group-iteration-2", "runfiles-group-1.0.0-rc3", "main"):
            self.data["producers"]["rules_java"]["branch"] = branch
            with self.assertRaisesRegex(ValueError, "rules_java"):
                d.validate(self.data)
        for invalid in (True, 0, -1, "1", 1.5):
            self.data["iteration"] = invalid
            with self.assertRaisesRegex(ValueError, "positive iteration"):
                d.validate(self.data)

    def test_short_sha(self):
        self.data["producers"]["rules_cc"]["sha"] = "abcdef0"
        with self.assertRaises(ValueError):
            d.validate(self.data)

    def test_duplicate(self):
        with self.assertRaises(ValueError):
            d.read('{"a":1,"a":2}')

    def test_mixed(self):
        self.data[d.IMG] = self.data[d.IMG].replace(".2.", ".3.")
        with self.assertRaises(ValueError):
            d.validate(self.data)

    def test_incomplete(self):
        del self.data["producers"]["rules_dotnet"]
        with self.assertRaises(ValueError):
            d.validate(self.data)

    def test_floating(self):
        self.data["registry_url"] = d.REG + "main"
        with self.assertRaises(ValueError):
            d.validate(self.data)

    def test_repeat_and_rewrite(self):
        d.validate(self.data)
        result = d.render(d.MODULE.read_text(), d.RC.read_text(), self.data)
        self.assertEqual(result, d.render(result[d.MODULE], result[d.RC], self.data))
        self.assertEqual(d.core_version(result[d.MODULE]), self.data[d.CORE])
        self.assertTrue(all(p["commit"] == "4"*40 for p in d.pins(result[d.MODULE]).values()))
        with patch.object(d, "check", return_value=(1, "rewritten")):
            with self.assertRaisesRegex(ValueError, "rewritten"):
                d.verify(self.data, result[d.MODULE])

    def test_page_tracks_reviewed_commits(self):
        source = d.render(d.MODULE.read_text(), d.RC.read_text(), self.data)[d.MODULE]
        names = {name.removeprefix("rules_") for name in d.NAMES}
        site = dict(versions={k: self.data[k] for k in d.PAIR},
                    producers={n: dict(commit="4"*40) for n in names},
                    pairs={n: dict.fromkeys(names - {n}) for n in names},
                    deep=dict(stages=list(names)))

        def verify():
            html = '<script id="snapshot" type="application/json">' + json.dumps(site) + "</script>"
            d.check_page(html, source)

        verify()
        site["producers"]["java"]["commit"] = "5"*40
        with self.assertRaisesRegex(ValueError, "stale snapshot"):
            verify()

    def test_emission_order(self):
        groups = [dict(layer_index=i) for i in (1, None, 0)]
        report = dict(groups=groups, layers=[dict(group_index=i) for i in (2, 0)])
        self.assertEqual(emitted_groups(report), [groups[2], groups[0]])
        groups[2]["layer_index"] = 1
        with self.assertRaises(AssertionError):
            emitted_groups(report)
