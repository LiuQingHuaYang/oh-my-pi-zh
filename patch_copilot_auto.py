"""Apply the opt-in Copilot Auto integration to verified upstream releases only."""

import json
from pathlib import Path
import subprocess

UPSTREAM_COMMITS = {
    "19.9.0": "b07ddb6ca52430f54152e66b4212a3b8d524171b",
    "19.9.1": "a1f4b2567db4f911da9f62486a7c2030d35055d2",
}
PATCH = Path(__file__).resolve().with_name("features") / "copilot-auto-v19.9.0.patch"


class CopilotOverlayError(RuntimeError):
    """The pinned upstream source is not safe to build with the feature patch."""


def _git(root, *args):
    return subprocess.run(
        ["git", "-c", "core.safecrlf=false", *args],
        cwd=root, capture_output=True, encoding="utf-8", errors="replace", check=False,
    )


def apply_copilot_auto_overlay(repo):
    """False on unrelated versions or already-applied trees; true on first apply."""
    root = Path(repo).resolve()
    manifest = root / "packages" / "coding-agent" / "package.json"
    if not manifest.is_file():
        return False
    version = json.loads(manifest.read_text(encoding="utf-8"))["version"]
    expected = UPSTREAM_COMMITS.get(version)
    if expected is None:
        print(f"  [跳过] Copilot Auto 仅适配上游 {', '.join(UPSTREAM_COMMITS)}，检测到 {version}。")
        return False

    current = _git(root, "rev-parse", "--verify", "HEAD")
    if current.returncode or current.stdout.strip() != expected:
        actual = current.stdout.strip() if current.returncode == 0 else "无法读取上游版本"
        raise CopilotOverlayError(
            f"Copilot Auto {version} 补丁仅支持上游 {expected}，当前为 {actual}。"
            "请使用该官方发行版的源码，或先迁移并验证补丁。"
        )
    if not PATCH.is_file():
        raise CopilotOverlayError("缺少 features/copilot-auto-v19.9.0.patch；无法构建此版本。")

    reversed_check = _git(root, "apply", "--reverse", "--check", str(PATCH))
    if reversed_check.returncode == 0:
        print("  [OK] 已包含 Copilot Auto 功能。")
        return False

    verified = _git(root, "apply", "--check", str(PATCH))
    if verified.returncode:
        raise CopilotOverlayError(
            "Copilot Auto 补丁与当前源码不匹配；确认完整运行汉化步骤且未修改目标文件。\n"
            + verified.stderr.strip()
        )
    applied = _git(root, "apply", str(PATCH))
    if applied.returncode:
        raise CopilotOverlayError("应用 Copilot Auto 补丁失败：\n" + applied.stderr.strip())
    print("  [OK] GitHub Copilot Auto: native server routing via OMP.")
    return True
