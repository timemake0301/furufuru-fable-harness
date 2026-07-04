#!/usr/bin/env python3
"""引継ぎ完全性ゲート（O2） — furufuru-fable-v2

セッション終了前に handoff.md の必須欄が埋まっているかを検査する（O2-2の機械的担保）。
次の起動が handoff だけで再開できる最低条件として、再開に不可欠な4欄を必須とする:
  1. 当初依頼  2. 当初の完了条件  3. 現在地  6. 次アクション
他欄（決定/残作業/落とし穴/評価/所在）は推奨（欠落は警告のみ）。

使い方:
  python handoff_gate.py --handoff path/to/handoff.md
終了コード: 0=必須欄充足（警告はあり得る） / 1=必須欄に欠落 / 2=ファイル無し等のエラー

Stopフックに組み込む場合: 環境変数 FURUFURU_FABLE_HANDOFF に handoff.md のパスを設定し、
このスクリプトを呼ぶラッパを Stop に登録する（無関係プロジェクトでの誤爆を防ぐため env 必須）。
"""

import argparse
import re
import sys

REQUIRED = {1: "当初依頼", 2: "当初の完了条件", 3: "現在地", 6: "次アクション"}
RECOMMENDED = {4: "確定事項・決定", 5: "残作業", 7: "落とし穴・未解決", 8: "評価状態", 9: "文脈の所在"}

# テンプレの見出し行（内容ではないので無視する。空白除去で比較）
KNOWN_HEADERS = {"決定理由", "成果物ドメイン合否残ギャップ", "対象範囲理由"}


def is_content(line):
    s = line.strip()
    if not s or s.startswith("<!--") or s.startswith("#"):
        return False
    core = s.lstrip(">").strip()
    core = re.sub(r"^- \[ \]", "", core).strip()
    core = re.sub(r"^-\s*", "", core).strip()
    core = core.replace("|", " ")
    if set(core.strip()) <= set("- : "):  # 罫線・区切りのみ
        return False
    norm = core.replace(" ", "")
    if norm in KNOWN_HEADERS:  # テンプレ見出し
        return False
    return len(norm) >= 2


def split_sections(text):
    """'## N.' 見出しで節に分割し、{番号: [本文行]} を返す。"""
    sections = {}
    cur = None
    for line in text.splitlines():
        m = re.match(r"^##\s+(\d+)\.", line)
        if m:
            cur = int(m.group(1))
            sections[cur] = []
        elif cur is not None:
            sections[cur].append(line)
    return sections


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--handoff", required=True)
    a = p.parse_args()
    try:
        with open(a.handoff, encoding="utf-8") as f:
            text = f.read()
    except OSError as e:
        print(f"エラー: handoff読み取り失敗 {e}")
        sys.exit(2)

    sections = split_sections(text)
    missing_required = []
    missing_recommended = []

    for num, name in REQUIRED.items():
        body = sections.get(num, [])
        if not any(is_content(l) for l in body):
            missing_required.append(f"{num}. {name}")
    for num, name in RECOMMENDED.items():
        body = sections.get(num, [])
        if not any(is_content(l) for l in body):
            missing_recommended.append(f"{num}. {name}")

    if missing_required:
        print("引継ぎ不完全（必須欄が空）: " + " / ".join(missing_required))
        print("→ セッションを終える前に埋めること（O2-2）。再開不能な引継ぎは差し戻す。")
        if missing_recommended:
            print("（推奨欄も空: " + " / ".join(missing_recommended) + "）")
        sys.exit(1)

    if missing_recommended:
        print("必須欄は充足。推奨欄が空（理由付きでのみ許容）: " + " / ".join(missing_recommended))
    else:
        print("引継ぎ完全: 必須・推奨の全欄に内容あり。次の起動はこの handoff だけで再開できる。")
    sys.exit(0)


if __name__ == "__main__":
    main()
