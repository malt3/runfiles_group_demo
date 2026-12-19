"""Exercise RC selection and rewritten Git history without network access."""

from io import BytesIO
import unittest
from unittest.mock import patch

import scan_producers as scan


class ProducerScanTest(unittest.TestCase):
    def test_select_exact_rc(self):
        self.assertEqual(scan.branch_for("1.0.0-rc.2"), "runfiles-group-1.0.0-rc2")
        self.assertEqual(scan.branch_for("1.0.0-rc.12"), "runfiles-group-1.0.0-rc12")
        with self.assertRaises(ValueError):
            scan.branch_for("1.0.0")

    def scan_zig(self, tip, version):
        pin = dict(module_name="rules_zig", remote="https://github.com/malt3/rules_zig.git", commit="a" * 40)
        branch = "runfiles-group-1.0.0-rc2"
        ref = "refs/heads/" + branch
        module = f'bazel_dep(name = "rules_runfiles_group", version = "{version}")'
        with patch("scan_producers.subprocess.run") as git, patch("scan_producers.urlopen") as fetch:
            git.return_value.returncode = 0
            git.return_value.stdout = f"{tip}\t{ref}\n"
            fetch.return_value = BytesIO(module.encode())
            result = scan.check(pin, "1.0.0-rc.2", branch)
            self.assertEqual(git.call_args.args[0][-1], ref)
            self.assertIn(f"/{tip}/MODULE.bazel", fetch.call_args.args[0])
            return result

    def test_compare_full_sha_without_ancestry_assumptions(self):
        self.assertEqual(self.scan_zig("a" * 40, "1.0.0-rc.2")[0], 0)
        self.assertEqual(self.scan_zig("a" * 39 + "b", "1.0.0-rc.2")[0], 1)

    def test_reject_mismatched_core(self):
        with self.assertRaisesRegex(ValueError, "pins 1.0.0-rc.1"):
            self.scan_zig("b" * 40, "1.0.0-rc.1")
