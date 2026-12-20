import json
import unittest
from unittest.mock import patch

import demo_round as d
from check_layers import emitted_groups


class RoundTest(unittest.TestCase):
    def setUp(self):
        self.data = dict(registry_commit="1"*40, registry_url=d.REG+"1"*40,
                         demo_main="2"*40, demo_pages="3"*40,
                         rules_runfiles_group="99.0.0-dev.20261220.2.1234567",
                         rules_img="99.0.0-dev.20261220.2.abcdef0",
                         producers={n: dict(branch="review/test", sha="4"*40) for n in d.NAMES})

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
