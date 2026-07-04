#!/usr/bin/env python3
"""furufuru-fable-harness プロジェクト配置の検証。再実行可能。

このスクリプトがあるディレクトリ（＝プロジェクトルート）を基準に検査する:
  P1  スキル一式（SKILL.md 妥当・references 12・domains >=5・templates 7）
  P2  品質エージェント4体＋2026-07-04版の契約（要件適合軸・違反0合格・実行検証・O4-7ピン留め）
  P3  hooks 3本 present・handoff_gate が 空=fail / 充足=pass で動く
  P4  settings.json に Stop フック配線
  P5  CLAUDE.md に furufuru ブロック（ポインタ化版）
終了コード: 0=全合格 / 1=不合格あり / 2=実行エラー
"""

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DOT = ROOT / ".claude"
results = []


def rec(id_, ok, detail):
    results.append((id_, ok, detail))


def check_skill():
    base = DOT / "skills" / "furufuru-fable-v2"
    skill = base / "SKILL.md"
    if not skill.exists():
        rec("P1 skill", False, "SKILL.md が存在しない")
        return
    text = skill.read_text(encoding="utf-8")
    name_ok = "name: furufuru-fable-v2" in text
    refs = list((base / "references").glob("*.md"))
    doms = list((base / "domains").glob("*.md"))
    tmpls = list((base / "templates").glob("*.md"))
    ok = name_ok and len(refs) == 12 and len(doms) >= 5 and len(tmpls) == 7
    rec("P1 skill", ok,
        f"name={name_ok} / references={len(refs)}/12 / domains={len(doms)}(>=5) / templates={len(tmpls)}/7")


def check_agents():
    names = ["quality-evaluator", "quality-reviser", "quality-disconfirmer", "quality-synthesizer"]
    missing, bad = [], []
    for name in names:
        p = DOT / "agents" / f"{name}.md"
        if not p.exists():
            missing.append(name)
            continue
        t = p.read_text(encoding="utf-8")
        if not (f"name: {name}" in t and "tools:" in t and "description:" in t):
            bad.append(name)
    ok1 = not missing and not bad
    rec("P2a agents", ok1, f"4体確認 / 欠落={missing or 'なし'} / frontmatter不備={bad or 'なし'}")

    p = DOT / "agents" / "quality-evaluator.md"
    if not p.exists():
        rec("P2b 評価器契約", False, "quality-evaluator.md が存在しない")
        return
    t = p.read_text(encoding="utf-8")
    intent = "要件適合" in t and "requirements" in t
    passrule = "疑いの有無は合格を妨げない" in t
    execrule = "静的推測で pass/fail を出さない" in t and "判定不能" in t
    bash = re.search(r"^tools:.*Bash", t, re.MULTILINE) is not None
    pinning = "O4-7" in t and "基準集合" in t
    ok2 = intent and passrule and execrule and bash and pinning
    rec("P2b 評価器契約", ok2,
        f"要件適合軸={intent} / 違反0合格={passrule} / 実行検証={execrule} / Bash={bash} / ピン留め={pinning}")


def run_gate(path):
    proc = subprocess.run(
        [sys.executable, str(DOT / "hooks" / "handoff_gate.py"), "--handoff", path],
        capture_output=True,
    )
    return proc.returncode


def check_hooks():
    present = all((DOT / "hooks" / f).exists()
                  for f in ("stop_gate.py", "handoff_gate.py", "machine_verify.py"))
    fd, empty = tempfile.mkstemp(suffix=".md")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write("# h\n## 1. 当初依頼\n## 2. 当初の完了条件\n## 3. 現在地\n## 6. 次アクション\n")
    rc_empty = run_gate(empty)
    os.unlink(empty)
    fd, full = tempfile.mkstemp(suffix=".md")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write("# h\n## 1. 当初依頼\n> 実装する\n## 2. 当初の完了条件\n- 動く\n"
                "## 3. 現在地\n- API完了\n## 6. 次アクション\n- 次はUI\n")
    rc_full = run_gate(full)
    os.unlink(full)
    ok = present and rc_empty == 1 and rc_full == 0
    rec("P3 hooks", ok, f"3本present={present} / 空=fail({rc_empty}) / 充足=pass({rc_full})")


def check_settings():
    p = DOT / "settings.json"
    try:
        cfg = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        rec("P4 settings", False, f"パース失敗/不在: {e}")
        return
    stops = cfg.get("hooks", {}).get("Stop", [])
    wired = any("stop_gate.py" in h.get("command", "")
                for entry in stops for h in entry.get("hooks", []))
    rec("P4 settings", wired, f"Stopフックにstop_gate配線={wired}")


def check_claudemd():
    p = ROOT / "CLAUDE.md"
    if not p.exists():
        rec("P5 CLAUDE.md", False, "CLAUDE.md が存在しない")
        return
    t = p.read_text(encoding="utf-8")
    block = "furufuru-fable-v2 BEGIN" in t and "furufuru-fable-v2 END" in t
    head = "## furufuru-fable-v2 起動" in t and "オーケストレーション（O1〜O6" in t
    pointerized = "この要約からの再構成を禁止する" in t
    ok = block and head and pointerized
    rec("P5 CLAUDE.md", ok, f"ブロック={block} / O層目次={head} / ポインタ化={pointerized}")


def main():
    check_skill()
    check_agents()
    check_hooks()
    check_settings()
    check_claudemd()
    print(f"{'ID':<16}{'結果':<6}詳細")
    print("-" * 80)
    allok = True
    for id_, ok, detail in results:
        allok &= ok
        print(f"{id_:<16}{'PASS' if ok else 'FAIL':<6}{detail}")
    print("-" * 80)
    print("総合: " + ("全項目PASS" if allok else "FAILあり"))
    sys.exit(0 if allok else 1)


if __name__ == "__main__":
    main()
