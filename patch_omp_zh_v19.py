"""Scoped display-only overlays for OMP's v19 layout, after the legacy dictionaries."""

import json
import re
from pathlib import Path

import patch_omp_zh_v2 as legacy
import translations_v18 as v18
import translations_v19 as zh


_FIELD = re.compile(
    r'''\b(?P<field>label|description|warning|lead):\s*(?P<literal>"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|`(?:[^`\\]|\\.)*`)'''
)
_TOKEN = re.compile(r'\$?\{[^{}]*\}')


def checked(source, target):
    """Do not silently drop/reorder template parameters or welcome key hints."""
    if _TOKEN.findall(source) != _TOKEN.findall(target):
        raise ValueError(f"占位符不一致: {source!r} -> {target!r}")
    return target


def fields(text, catalogs):
    def replace(match):
        literal = match["literal"]
        quote, source = literal[0], literal[1:-1]
        target = catalogs.get(match["field"], {}).get(source)
        if target is None:
            return match[0]
        if quote in target:
            raise ValueError(f"字符串定界符冲突: {literal}")
        return match[0][:-len(literal)] + quote + checked(source, target) + quote

    return _FIELD.sub(replace, text)


def welcome_lines(text):
    return re.sub(r"[^\r\n]+", lambda m: checked(m[0], zh.WELCOME_TIPS.get(m[0], m[0])), text)


def fragments(text, translations):
    for source, target in translations.items():
        if source in text:
            text = text.replace(source, checked(source, target))
    return text


def settings_frame(text):
    # Group names also feed slugify(), filtering and TAB_GROUPS. Translate only
    # the rendered heading, leaving the original identifiers and lookup keys intact.
    anchor = 'const PREVIEW_ROLE = "omp.prefs.preview.status";'
    if anchor in text and "title: group" in text and "const ZH_GROUP_TITLES" not in text:
        groups = {a[1:-1]: b[1:-1] for a, b in legacy.S_GROUPS if a != b}
        groups.update(zh.GROUP_TITLES)
        eol = "\r\n" if "\r\n" in text else "\n"
        lookup = json.dumps(groups, ensure_ascii=False, indent="\t").replace("\n", eol)
        declaration = f"const ZH_GROUP_TITLES: Readonly<Record<string, string>> = {lookup};"
        text = text.replace(anchor, anchor + eol + declaration, 1)
        text = text.replace("title: group, page:", "title: ZH_GROUP_TITLES[group] ?? group, page:")
        text = text.replace("title: group };", "title: ZH_GROUP_TITLES[group] ?? group };")
        text = text.replace("Bun.stringWidth(def.group)", "Bun.stringWidth(ZH_GROUP_TITLES[def.group] ?? def.group)")
    return text


def apply_v19(repo):
    """Return the number of changed files, not occurrences of unchanged strings."""
    root = Path(repo) / "packages"
    agent = root / "coding-agent/src"
    pages = agent / "ui/overlays/settings/pages.ts"
    if not pages.is_file():
        return 0

    changed = set()

    def update(path, transform, *args):
        if not path.is_file():
            return
        text = path.read_bytes().decode("utf-8")
        result = transform(text, *args)
        if result != text:
            path.write_bytes(result.encode("utf-8"))
            changed.add(path)

    for path in agent.rglob("*settings*.ts"):
        update(path, fields, {"label": zh.SETTING_LABELS, "description": zh.SETTING_DESCRIPTIONS})
    for path in (agent / "slash-commands").glob("builtin-*.ts"):
        update(path, fields, {"description": zh.SLASH_DESCRIPTIONS})
    for path in (agent / "config/keybindings").glob("*-keybindings.ts"):
        update(path, fields, {"description": zh.KEY_DESCRIPTIONS})
    update(agent / "commands/launch-help.ts", fields, {"description": zh.LAUNCH_HELP})
    update(agent / "cli/command-help.ts", fields, {"description": zh.COMMAND_HELP})
    update(agent / "ui/welcome/tips.txt", welcome_lines)
    update(pages, fields, {
        "label": {a[1:-1]: b[1:-1] for a, b in legacy.S_TABS},
        "lead": {a[1:-1]: b[1:-1] for a, b in v18.TAB_LEADS_TRANSLATIONS},
    })
    update(agent / "ui/overlays/settings/settings.tsx", settings_frame)
    for file, translations in zh.UI_FRAGMENTS.items():
        update(root / file, fragments, translations)
    return len(changed)
