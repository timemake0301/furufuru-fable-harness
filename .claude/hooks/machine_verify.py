#!/usr/bin/env python3
"""機械検証器（参考実装） — 設計書§3.5 / B4-1・B4-3・B5-3・B9-3

プロンプト遵守に依存しない決定的チェック。成果物の確定前（CI・フック・手動）に実行する。
モデルの自己検証（L4）と独立検証エージェントを置き換えるものではなく、三段の網の一段である。

使い方:
  python machine_verify.py --target 成果物.md
      [--requirements requirements.md]   # R項目の状態列を検査（B4-1の外形検査）
      [--style da-dearu]                 # だ・である調の検査（B5-3）
      [--required-sections "見出しA,見出しB"]  # 必須セクションの存在（B4-1）
      [--check-duplicates]               # 長い行の完全重複（B9-3）

終了コード: 0=合格 / 1=違反あり / 2=実行エラー
"""

import argparse
import re
import sys

CODE_BLOCK = re.compile(r"```.*?```", re.DOTALL)
POLITE = re.compile(r"(です|ます|でしょう|ました|ません)(。|！|？|\n|$)")
DUP_MIN_LEN = 50


def strip_code(text):
    return CODE_BLOCK.sub("", text)


def check_style(text, violations):
    body = strip_code(text)
    # 引用行（>）は検査対象外（ユーザー文の引用を許容する）
    lines = [l for l in body.splitlines() if not l.lstrip().startswith(">")]
    for i, line in enumerate(lines, 1):
        m = POLITE.search(line)
        if m:
            violations.append(f"B5-3違反（文体）: です・ます調を検出 行{i}: 「…{m.group(0).strip()}」")


def check_sections(text, sections, violations):
    heads = set(re.findall(r"^#{1,6}\s+(.+?)\s*$", text, re.MULTILINE))
    for s in [s.strip() for s in sections.split(",") if s.strip()]:
        if not any(s in h for h in heads):
            violations.append(f"B4-1違反（構成）: 必須セクション「{s}」が見出しに存在しない")


def check_requirements(path, violations):
    try:
        with open(path, encoding="utf-8") as f:
            body = f.read()
    except OSError as e:
        violations.append(f"検査エラー: requirements読み取り失敗 {e}")
        return
    rows = re.findall(r"^\|\s*(R\d+)\s*\|.*\|\s*([^|]+?)\s*\|\s*$", body, re.MULTILINE)
    if not rows:
        violations.append("B4-1違反（外形）: requirements.md にR項目の表が見つからない")
        return
    for rid, state in rows:
        s = state.strip()
        if s.startswith("充足") or s.startswith("意図的未充足（理由:") and len(s) > len("意図的未充足（理由:") + 1:
            continue
        violations.append(f"B4-1違反（外形）: {rid} の状態が「{s}」のまま（充足/理由付き意図的未充足のみ通過）")


def check_duplicates(text, violations):
    seen = {}
    for i, line in enumerate(strip_code(text).splitlines(), 1):
        s = line.strip()
        if len(s) < DUP_MIN_LEN or s.startswith("|"):
            continue  # 表の罫線・短い行は対象外
        if s in seen:
            violations.append(f"B9-3違反（重複）: 行{seen[s]}と行{i}が完全一致: 「{s[:40]}…」")
        else:
            seen[s] = i


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--target", required=True)
    p.add_argument("--requirements")
    p.add_argument("--style", choices=["da-dearu"])
    p.add_argument("--required-sections")
    p.add_argument("--check-duplicates", action="store_true")
    a = p.parse_args()

    try:
        with open(a.target, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print(f"検査エラー: {e}")
        sys.exit(2)

    violations = []
    if a.style == "da-dearu":
        check_style(text, violations)
    if a.required_sections:
        check_sections(text, a.required_sections, violations)
    if a.requirements:
        check_requirements(a.requirements, violations)
    if a.check_duplicates:
        check_duplicates(text, violations)

    if violations:
        print(f"不合格: {len(violations)}件")
        for v in violations:
            print(f"  - {v}")
        sys.exit(1)
    print("合格: 機械検査の違反0件（注: 本検査は外形のみ。判断系はL4と独立検証エージェントが担う）")
    sys.exit(0)


if __name__ == "__main__":
    main()
