import json
import unittest
import partial as p


class SmokeTest(unittest.TestCase):
    def test_rejected_for_promotion(self):
        data = p.frozen(p.INPUT.read_bytes())
        with self.assertRaises(ValueError):
            p.d.validate(data)
        del data["scope"]
        with self.assertRaises(ValueError):
            p.d.validate(data)

    def test_changed_input_rejected(self):
        for name, key, value in [
            ("rules_kotlin", "sha", "a"*40),
            ("rules_kotlin", "branch", "runfiles-group-iteration-4"),
            ("rules_go", "branch", "runfiles-group-iteration-3"),
            ("rules_go", "sha", "b"*40),
        ]:
            data = p.frozen(p.INPUT.read_bytes())
            data["producers"][name][key] = value
            with self.assertRaises(ValueError):
                p.frozen((json.dumps(data, indent=2) + "\n").encode())
