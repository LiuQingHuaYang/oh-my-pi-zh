from pathlib import Path
from tempfile import TemporaryDirectory
import json, unittest
from unittest.mock import patch
import patch_copilot_auto as feature

class CopilotOverlayVersionTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.manifest = self.root / "packages/coding-agent/package.json"
        self.manifest.parent.mkdir(parents=True)
    def set_version(self, version):
        self.manifest.write_text(json.dumps({"version": version}), encoding="utf-8")
    def test_unrelated_version_skips_without_git(self):
        self.set_version("19.10.0")
        with patch.object(feature, "_git") as git:
            self.assertFalse(feature.apply_copilot_auto_overlay(self.root))
            git.assert_not_called()
    def test_same_version_at_wrong_commit_fails_closed(self):
        self.set_version(feature.UPSTREAM_VERSION)
        with patch.object(feature, "_git") as git:
            git.return_value.returncode = 0
            git.return_value.stdout = "0000000000000000000000000000000000000000\n"
            with self.assertRaisesRegex(feature.CopilotOverlayError, feature.UPSTREAM_COMMIT):
                feature.apply_copilot_auto_overlay(self.root)
    def test_context_drift_before_apply_fails_closed(self):
        from subprocess import CompletedProcess
        self.set_version(feature.UPSTREAM_VERSION)
        with patch.object(feature, "_git") as git:
            git.side_effect = [
                CompletedProcess([], 0, stdout=feature.UPSTREAM_COMMIT),
                CompletedProcess([], 1, stderr="not already applied"),
                CompletedProcess([], 1, stderr="patch does not apply"),
            ]
            with self.assertRaisesRegex(feature.CopilotOverlayError, "patch does not apply"):
                feature.apply_copilot_auto_overlay(self.root)
            self.assertEqual(git.call_count, 3)

if __name__ == "__main__":
    unittest.main()
