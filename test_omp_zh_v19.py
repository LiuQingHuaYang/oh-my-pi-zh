"""Run with python -B -m unittest test_omp_zh_v19 (no checkout/dependencies required)."""
from pathlib import Path
import tempfile
import unittest

from patch_omp_zh_v19 import apply_v19, checked, fields, welcome_lines
import translations_v19 as zh


class TranslationTests(unittest.TestCase):
    def test_placeholders(self):
        for catalog in (zh.WELCOME_TIPS, zh.LAUNCH_HELP, zh.COMMAND_HELP, zh.SLASH_DESCRIPTIONS,
                        zh.KEY_DESCRIPTIONS, zh.SETTING_LABELS, zh.SETTING_DESCRIPTIONS):
            for source, target in catalog.items():
                self.assertEqual(checked(source, target), target)
        for token in ("${name}", "{key:ctrl+r}", "{file}"):
            with self.assertRaises(ValueError):
                checked("Test " + token, "测试")

    def test_literal_and_key_scope(self):
        source = 'value: "View", label: "View", description: "View", mylabel: "View"'
        self.assertEqual(fields(source, {"label": zh.SETTING_LABELS}), source.replace('label: "View"', 'label: "仅查看"', 1))
        source = 'description: `Set thinking level: ${CLI_THINKING_LEVELS.join(", ")}`'
        self.assertEqual(fields(source, {"description": zh.LAUNCH_HELP}),
                         'description: `设置思考强度：${CLI_THINKING_LEVELS.join(", ")}`')

    def test_tips_keep_whole_lines(self):
        tip = next(source for source in zh.WELCOME_TIPS if "{key:ctrl+r}" in source)
        text = f"{tip}\r\nother {tip}\r\n"
        self.assertEqual(welcome_lines(text), zh.WELCOME_TIPS[tip] + f"\r\nother {tip}\r\n")

    def test_layout_and_idempotence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "packages/coding-agent/src"

            def put(name, text):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(text.encode())
                return path

            config = put("config/settings-defs.ts", 'group: "Theme", label: "View", value: "View"\r\n')
            keys = put("config/keybindings/tui-keybindings.ts",
                       'id: "interrupt", description: "Interrupt current operation"')
            slash = put("slash-commands/builtin-git.ts",
                        'name: "commit", description: "Commit only the changes this agent and its subagents made"')
            self.assertEqual(apply_v19(tmp), 0)  # not a v19 layout yet
            page = put("ui/overlays/settings/pages.ts", 'appearance: { label: "Appearance" }')
            frame = put("ui/overlays/settings/settings.tsx",
                        'const PREVIEW_ROLE = "omp.prefs.preview.status";\n'
                        'const item = { label: def.group, heading: true };\n'
                        'const section = { id: slugify(group), title: group };\n')
            self.assertEqual(apply_v19(tmp), 5)
            self.assertEqual(apply_v19(tmp), 0)
            self.assertEqual(config.read_bytes(), 'group: "Theme", label: "仅查看", value: "View"\r\n'.encode())
            self.assertIn('id: "interrupt", description: "中断当前操作"', keys.read_text("utf-8"))
            self.assertIn('name: "commit", description: "仅提交', slash.read_text("utf-8"))
            self.assertIn('appearance: { label: "外观" }', page.read_text("utf-8"))
            # The heading's raw label feeds slugify(run.name) on section focus.
            self.assertIn('label: def.group, heading: true', frame.read_text("utf-8"))
            self.assertIn('id: slugify(group), title: ZH_GROUP_TITLES[group] ?? group', frame.read_text("utf-8"))
            self.assertIn('"Theme": "主题"', frame.read_text("utf-8"))


if __name__ == "__main__":
    unittest.main()
