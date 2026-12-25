#!/usr/bin/env python3
"""Repository hygiene and AI-context anti-regression guard.

Runs offline on any checkout (no game folder, work/, vicerpf or node_modules required):
  python tools/repo_guard.py

Blocks the regressions cleaned up in this repository:
  * music / AWC / RPF / binaries / logs / dumps / build outputs committed to git;
  * dead per-run scripts, space-path `mods/konchelga radio`, assets/audio in git;
  * stale or bloated AI-context / documentation files and references in maintained docs
    to deleted scripts, deleted `work/sessionNN` staging dirs or removed build metadata;
  * broken Python syntax, broken local import closure of `editor_build.py`, UI demo deps.
"""
from __future__ import annotations

import ast
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

FORBIDDEN_SUFFIXES = (
    ".log", ".log.gz", ".rpf", ".rpf9", ".awc", ".mp3", ".m4a", ".opus", ".wav", ".flac",
    ".dll", ".asi", ".exe", ".pdb", ".exp", ".lib", ".zip", ".7z", ".bundle", ".rel",
    ".ttpf", ".bik", ".bk2", ".xvd", ".bin",
)

FORBIDDEN_PATH_PARTS = (
    "work/", "node_modules/", "release-dist/", "release/", "/dist/", "build-resources/",
    "__pycache__/", ".pytest_cache/", "tools/bin/", "out/", ".workbuddy-ai/",
)

SPACE_PATH_PREFIX = "mods/konchelga radio/"

FORBIDDEN_EXACT_PATHS = {
    "mods/konchelga_radio/konchelga.json",
    "mods/konchelga_radio/evidence/build-v0330.json",
    "ui/six-radio-editor/src/utils/cn.ts",
    "mods/konchelga_radio/templates/native-audio-gates.example.json",
    "mods/konchelga_radio/templates/radiostationmetadata.zmt.patch.json",
    "mods/konchelga_radio/templates/vicerpf-mod.json.example",
    "tools/awc_audit.py",
    "tools/bank_ref_check.py",
    "tools/chain_diff.py",
}

DELETED_TOOL_STEMS = {
    "author_track_meta", "scale_section_markers", "prep_mobland_audio", "decode_registry",
    "companion_census", "sref_range_check", "table1_check", "check_owner_audio", "chain_audit",
    "audit71", "audit_run26", "check_bank_sync", "deck_timeline", "timeline70", "control71",
    "names36", "run_music_health", "make_mobland_icon", "awc_marker_survey", "build_control",
    "build_dbg_tl1", "build_v0360", "build_v0370", "build_v0380", "build_v0400", "build_v0420",
    "radio70", "radio71", "radio72", "radio73", "radio74", "radio75", "radio76", "radio77",
    "radio78", "radio79", "radio80", "radio81",
}

DOCS_FILES = {
    "EDITOR_ADAPTER.md", "GAME_ENVIRONMENT.md", "KONCHELGA_ROADMAP.md",
    "RADIO_FULL_PICTURE.md", "ROADMAP.md", "TOOLS.md", "WORK_HYGIENE.md",
}

SIZE_LIMITS_KB = {
    "AI_CONTEXT.md": 15,
    "PROJECT_STATE.md": 25,
    "README.md": 16,
    "CHANGELOG.md": 64,
    "tools/README.md": 5,
    "ui/README.md": 4,
    "ui/six-radio-editor/README.md": 20,
    "mods/konchelga_radio/README.md": 16,
    "mods/konchelga_radio/probe/README.md": 12,
    "mods/konchelga_radio/evidence/README.md": 10,
    # Per-file override: D1–D81 disproven-hypothesis registry (read on demand, never at session start).
    "docs/KONCHELGA_ROADMAP.md": 120,
}
DOCS_LIMIT_KB = 45

MAINTAINED_DOC_PATHS = [
    "README.md", "AI_CONTEXT.md", "PROJECT_STATE.md", "tools/README.md",
    "ui/README.md", "ui/six-radio-editor/README.md",
    "mods/konchelga_radio/README.md", "mods/konchelga_radio/probe/README.md",
    "mods/konchelga_radio/evidence/README.md",
] + [f"docs/{name}" for name in sorted(DOCS_FILES)]

DEAD_DOC_PATTERNS = [
    (re.compile(r"work[/\\]session\d+"), "reference to removed work/sessionNN staging"),
    (re.compile(r"work[/\\]konchelga-native"), "reference to removed work/konchelga-native"),
    (re.compile(r"evidence/build-v0330\.json"), "reference to removed build-v0330.json"),
    (re.compile(r"\bradio(?:7\d|8\d)\.py\b"), "reference to deleted radioNN.py analyzer"),
    (re.compile(r"\bauthor_track_meta\.py\b"), "reference to deleted author_track_meta.py"),
    (re.compile(r"\bprep_mobland_audio\.py\b"), "reference to deleted prep_mobland_audio.py"),
    (re.compile(r"\bbuild_v0(?:36|37|38|40|42)0\.py\b"), "reference to deleted build script"),
    (re.compile(r"\bbuild_dbg_tl1\.py\b|\bbuild_control\.py\b|\bdecode_registry\.py\b"), "reference to deleted script"),
    (re.compile(r"\bdeck_timeline\.py\b|\bscale_section_markers\.py\b"), "reference to deleted script"),
    (re.compile(r"tools[/\\](?:awc_audit|bank_ref_check|chain_diff)\.py"), "reference to deleted root tools"),
    (re.compile(r"(?<!vicerpf-)konchelga\.json\b"), "reference to removed mods/konchelga_radio/konchelga.json"),
    (re.compile(r"\b20 Python-файл"), "stale 20-file runtime count (closure is 12 modules)"),
]

EXPECTED_EDITOR_CLOSURE = {
    "build_v0410", "build_v0430", "build_v0440", "build_v0450", "build_v0460", "build_v0470",
    "codec_recovered", "editor_adapter", "editor_build", "loudness_measure", "make_awc", "native_author",
}

REQUIRED_FILES = [
    ".gitignore", ".gitattributes", "README.md", "AI_CONTEXT.md", "PROJECT_STATE.md", "CHANGELOG.md",
    "tools/fetch-tools.ps1", "tools/work_hygiene.py", "tools/repo_guard.py", "tools/README.md",
    ".github/workflows/ci.yml",
    "mods/konchelga_radio/.gitignore",
    "mods/konchelga_radio/editor_library.json",
    "mods/konchelga_radio/assets/data/radiostationmetadata.zmt",
    "mods/konchelga_radio/assets/icons/icon-poshlaya-molly.png",
    "mods/konchelga_radio/assets/icons/icon-mobland.png",
    "mods/konchelga_radio/templates/global.zldbmt.json",
    "mods/konchelga_radio/tools/patches/vicerpf-core-toc-sort.patch",
    "mods/konchelga_radio/vise/konchelga_runtime_hooks.c",
    "mods/konchelga_radio/vise/konchelga_c208_hook.c",
    "mods/konchelga_radio/vise/build-runtime-hooks.cmd",
    "mods/konchelga_radio/probe/konchelga_stream_diag.rs",
    "ui/six-radio-editor/package.json",
    "ui/six-radio-editor/electron-builder.yml",
    "ui/six-radio-editor/build-windows.cmd",
    "ui/six-radio-editor/scripts/prepare-runtime.mjs",
    "ui/six-radio-editor/scripts/pack-dist.mjs",
    "ui/six-radio-editor/public/icon.png",
] + [f"docs/{n}" for n in sorted(DOCS_FILES)]

BANNED_UI_DEPS = {"clsx", "tailwind-merge", "@breezystack/lamejs", "playwright"}
BANNED_PUBLIC_FILES = (
    {f"demo{i}.mp3" for i in range(6)} | {f"art{i}.jpg" for i in range(6)} |
    {"albums.jpg", "chaos.jpg", "zaun.jpg"}
)


def check_paths(paths: list[str]) -> list[str]:
    fails: list[str] = []
    for p in paths:
        pl = p.replace("\\", "/")
        pll = pl.lower()
        if pll.startswith(FORBIDDEN_SUFFIXES) or any(pll.endswith(s) for s in FORBIDDEN_SUFFIXES):
            fails.append(f"forbidden file type tracked: {pl}")
        if any(part in pll for part in FORBIDDEN_PATH_PARTS) or pll.startswith(("dist/", "release/")):
            fails.append(f"forbidden build/scratch path tracked: {pl}")
        if pll.startswith(SPACE_PATH_PREFIX):
            fails.append(f"legacy space path 'mods/konchelga radio/' is forbidden: {pl}")
        if pll.startswith("mods/konchelga_radio/assets/audio/"):
            fails.append(f"assets/audio is local-only, must not be in git: {pl}")
        if pll.startswith("mods/konchelga_radio/evidence/") and pll.endswith(".py"):
            fails.append(f"one-off Python scripts are not kept in evidence/: {pl}")
        if pl in FORBIDDEN_EXACT_PATHS:
            fails.append(f"removed file reappeared: {pl}")
        stem, _, suffix = pl.rpartition("/")[2].partition(".")
        if pl.startswith("mods/konchelga_radio/tools/") and suffix == "py":
            if stem in DELETED_TOOL_STEMS or (stem.startswith("test_") and stem[5:] in DELETED_TOOL_STEMS):
                fails.append(f"deleted tool module reappeared: {pl}")
    return fails


def check_doc_sizes(sizes_bytes: dict[str, int]) -> list[str]:
    fails: list[str] = []
    for path, limit_kb in SIZE_LIMITS_KB.items():
        size = sizes_bytes.get(path)
        if size is None or size == 0:
            fails.append(f"required doc missing or empty: {path}")
        elif size > limit_kb * 1024:
            fails.append(f"{path} is {size} B > limit {limit_kb} KiB (context bloat guard)")
    for path, size in sizes_bytes.items():
        if path in SIZE_LIMITS_KB:
            continue
        if path.startswith("docs/") and path.endswith(".md") and size > DOCS_LIMIT_KB * 1024:
            fails.append(f"{path} is {size} B > limit {DOCS_LIMIT_KB} KiB (context bloat guard)")
    return fails


def check_doc_text(relpath: str, text: str) -> list[str]:
    fails: list[str] = []
    for rx, why in DEAD_DOC_PATTERNS:
        m = rx.search(text)
        if m:
            fails.append(f"{relpath}: {why} ({m.group(0)!r})")
    return fails


def check_doc_links(relpath: str, text: str, target_exists) -> list[str]:
    """Check relative Markdown links (ignoring URLs, anchors, placeholders and gitignored work/)."""
    fails: list[str] = []
    base_parts = relpath.replace("\\", "/").split("/")[:-1]
    for m in re.finditer(r"\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)", text):
        t = m.group(1).strip()
        if t.startswith(("http://", "https://", "#", "mailto:")) or "<" in t or ">" in t:
            continue
        t = t.split("#", 1)[0]
        if not t:
            continue
        parts = list(base_parts)
        ok = True
        for seg in t.split("/"):
            if seg in ("", "."):
                continue
            if seg == "..":
                if parts:
                    parts.pop()
                else:
                    ok = False
                    break
            else:
                parts.append(seg)
        if not ok:
            continue
        norm = "/".join(parts)
        if norm == "work" or norm.startswith("work/"):
            continue
        if not target_exists(norm):
            fails.append(f"{relpath}: broken relative link {t!r} -> {norm}")
    return fails


def check_package_json(data: dict) -> list[str]:
    fails: list[str] = []
    if data.get("name") != "six-radio-editor":
        fails.append(f"ui package name must be 'six-radio-editor', got {data.get('name')!r}")
    for section in ("dependencies", "devDependencies"):
        deps = data.get(section) or {}
        for bad in BANNED_UI_DEPS:
            if bad in deps:
                fails.append(f"banned UI dependency {bad} in {section}")
    return fails


def _blank_ts_noncode(text: str) -> str:
    """Replace string literals and comments with spaces, preserving newlines and offsets."""
    out = list(text)
    i, n = 0, len(text)
    while i < n:
        ch = text[i]
        if ch == "/" and i + 1 < n and text[i + 1] == "/":
            while i < n and text[i] != "\n":
                out[i] = " "
                i += 1
        elif ch == "/" and i + 1 < n and text[i + 1] == "*":
            out[i] = out[i + 1] = " "
            i += 2
            while i < n:
                if text[i] == "*" and i + 1 < n and text[i + 1] == "/":
                    out[i] = out[i + 1] = " "
                    i += 2
                    break
                if text[i] != "\n":
                    out[i] = " "
                i += 1
        elif ch in ("'", '"', "`"):
            q = ch
            out[i] = " "
            i += 1
            while i < n:
                if text[i] == "\\" and i + 1 < n:
                    out[i] = out[i + 1] = " "
                    i += 2
                    continue
                if text[i] == q:
                    out[i] = " "
                    i += 1
                    break
                if text[i] != "\n":
                    out[i] = " "
                i += 1
        else:
            i += 1
    return "".join(out)


def check_i18n_tsx(text: str) -> list[str]:
    clean = _blank_ts_noncode(text)

    def keys_of(var: str) -> set[str]:
        m = re.search(rf"\bconst\s+{re.escape(var)}\b[^=]{{0,80}}=\s*\{{", clean)
        if not m:
            return set()
        s = m.end() - 1
        depth = 0
        end = -1
        for j in range(s, len(clean)):
            if clean[j] == "{":
                depth += 1
            elif clean[j] == "}":
                depth -= 1
                if depth == 0:
                    end = j
                    break
        if end < 0:
            return set()
        keys: set[str] = set()
        # Walk line by line: a real key's `:` survives in `clean` (colons inside strings/comments are blanked).
        pos = s
        for cline in clean[s:end].splitlines(keepends=True):
            colon = cline.find(":")
            if colon >= 0:
                raw_left = text[pos:pos + colon].strip()
                km = re.fullmatch(r'"([^"]+)"|\'([^\']+)\'|([a-zA-Z0-9_.$-]+)', raw_left)
                if km:
                    keys.add(next(g for g in km.groups() if g is not None))
            pos += len(cline)
        return keys

    ru, en = keys_of("ru"), keys_of("en")
    if not ru or not en:
        return ["i18n.tsx: could not parse ru/en dictionaries"]
    if ru != en:
        return [f"i18n.tsx: RU/EN mismatch (only RU: {sorted(ru - en)[:5]}, only EN: {sorted(en - ru)[:5]})"]
    return []


def ast_local_closure(tools_dir: Path, roots: list[str]) -> tuple[set[str], list[str]]:
    seen: set[str] = set()
    bad: list[str] = []
    stack = list(roots)
    files = {p.stem: p for p in tools_dir.glob("*.py") if not p.name.startswith("test_")}
    while stack:
        mod = stack.pop()
        if mod in seen:
            continue
        if mod in DELETED_TOOL_STEMS:
            bad.append(f"module {mod} is in the deleted-tools blocklist")
            continue
        p = files.get(mod)
        if p is None:
            continue
        seen.add(mod)
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
        except SyntaxError as exc:
            bad.append(f"{p.name}: SyntaxError {exc}")
            continue
        for node in ast.walk(tree):
            names: list[str] = []
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module.split(".")[0]]
            for n in names:
                if n in DELETED_TOOL_STEMS:
                    bad.append(f"{p.name} imports deleted module {n}")
                elif n in files:
                    stack.append(n)
    return seen, bad


def candidate_files(repo: Path) -> list[str]:
    r = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=str(repo), capture_output=True, check=True,
    )
    out = []
    for b in r.stdout.decode("utf-8").split("\x00"):
        if not b:
            continue
        p = b.replace("\\", "/")
        if (repo / p).is_file():
            out.append(p)
    return sorted(set(out))


def run_guard(repo: Path = REPO) -> list[str]:
    fails: list[str] = []
    paths = candidate_files(repo)
    fails.extend(check_paths(paths))

    for rel in REQUIRED_FILES:
        if not (repo / rel).is_file():
            fails.append(f"required file missing: {rel}")

    actual_docs = {p.name for p in (repo / "docs").glob("*.md")} if (repo / "docs").is_dir() else set()
    if actual_docs != DOCS_FILES:
        fails.append(f"docs/*.md set mismatch: extra={sorted(actual_docs - DOCS_FILES)}, missing={sorted(DOCS_FILES - actual_docs)}")

    sizes = {rel: (repo / rel).stat().st_size for rel in SIZE_LIMITS_KB if (repo / rel).is_file()}
    sizes.update({f"docs/{n}": (repo / "docs" / n).stat().st_size for n in actual_docs})
    fails.extend(check_doc_sizes(sizes))

    cand_set = set(paths)
    dir_set: set[str] = set()
    for c in paths:
        parts = c.split("/")[:-1]
        for i in range(1, len(parts) + 1):
            dir_set.add("/".join(parts[:i]))
    all_known = cand_set | dir_set

    for rel in MAINTAINED_DOC_PATHS:
        p = repo / rel
        if p.is_file():
            txt = p.read_text(encoding="utf-8")
            fails.extend(check_doc_text(rel, txt))
            fails.extend(check_doc_links(rel, txt, lambda norm: norm in all_known))

    tools_dir = repo / "mods/konchelga_radio/tools"
    closure, bad = ast_local_closure(tools_dir, ["editor_build", "editor_adapter"])
    fails.extend(bad)
    editor_only, bad_e = ast_local_closure(tools_dir, ["editor_build"])
    fails.extend(bad_e)
    if editor_only != EXPECTED_EDITOR_CLOSURE:
        fails.append(f"editor_build AST closure changed: got {sorted(editor_only)} (expected {sorted(EXPECTED_EDITOR_CLOSURE)}); "
                     "if intentional, update prepare-runtime and EXPECTED_EDITOR_CLOSURE together")

    for rel in paths:
        if rel.endswith(".py"):
            try:
                ast.parse((repo / rel).read_text(encoding="utf-8"), filename=rel)
            except SyntaxError as exc:
                fails.append(f"{rel}: SyntaxError: {exc}")

    pkg_path = repo / "ui/six-radio-editor/package.json"
    if pkg_path.is_file():
        fails.extend(check_package_json(json.loads(pkg_path.read_text(encoding="utf-8"))))
    pub_dir = repo / "ui/six-radio-editor/public"
    if pub_dir.is_dir():
        for name in BANNED_PUBLIC_FILES:
            if (pub_dir / name).exists():
                fails.append(f"banned demo asset in public/: {name}")
    i18n = repo / "ui/six-radio-editor/src/i18n.tsx"
    if i18n.is_file():
        fails.extend(check_i18n_tsx(i18n.read_text(encoding="utf-8")))

    gitignore = (repo / "mods/konchelga_radio/.gitignore").read_text(encoding="utf-8")
    if "!assets/**\n" in gitignore or "!assets/\n" in gitignore:
        fails.append("mods/konchelga_radio/.gitignore must NOT re-allow all of assets/ (root cause of tracked music)")
    return fails


def main() -> int:
    fails = run_guard(REPO)
    if fails:
        print(f"REPO GUARD: FAIL ({len(fails)} problems)")
        for f in fails:
            print("  FAIL:", f)
        return 1
    print(f"REPO GUARD: PASS ({len(candidate_files(REPO))} files, {len(set(SIZE_LIMITS_KB) | {f'docs/{n}' for n in DOCS_FILES})} size limits)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
