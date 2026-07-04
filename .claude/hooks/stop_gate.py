#!/usr/bin/env python3
"""実行ループ制御器（プロジェクト配置版） — furufuru-fable-v2 / B10-4・B2-3

このファイルはプロジェクトの .claude/hooks/ に配置され、当該プロジェクトの
Stop フックとして動く（.claude/settings.json で配線）。

検査内容:
  1. B10-4: 最終出力の末尾が「未実行の約束」で終わっていないか（常時・ヒューリスティック）
  2. B10-4: 状態ファイル todo.md に未チェック項目が残っていないか。
     参照順: 環境変数 FURUFURU_FABLE_TODO → <プロジェクト>/tasks/todo.md（存在する場合のみ）
  3. B2-3:  同 todo.md の失敗カウンタが2以上のとき、単純リトライを止めて再計画を要求

設計上の選択:
  - 解析失敗時は fail-open（許可）。ゲートの不具合でループ全体を止めないため。
  - stop_hook_active が真（差し戻し後の再停止）は常に許可。無限ループ防止。差し戻しは1ターン1回。
  - 約束パターンは過検出より見逃しを許容する保守的な設定。
  - フック入出力仕様（transcript の形式・キー名）は Claude Code のバージョンに依存する。
    挙動が合わない場合は実環境の仕様に合わせて調整すること。
"""

import json
import os
import re
import sys

PROMISE_PATTERNS = [
    r"(これから|続いて|次に|この後|あとで|後ほど)[^。\n]{0,30}(します|やります|進めます|実装します|作成します|確認します)",
    r"(それでは|では|まず)[^。\n]{0,20}(始めます|着手します|取りかかります)",
    r"\bI(?:'ll| will) (?:now |next |then )?(?:start|proceed|continue|implement|create|check)\b",
    r"\bLet me (?:now |next )?(?:start|proceed|continue|implement|create)\b",
]

TAIL_CHARS = 600


def read_hook_input():
    try:
        return json.loads(sys.stdin.read() or "{}")
    except Exception:
        return {}


def last_assistant_text(transcript_path):
    if not transcript_path or not os.path.exists(transcript_path):
        return None
    text = None
    try:
        with open(transcript_path, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                if obj.get("type") != "assistant":
                    continue
                msg = obj.get("message") or {}
                content = msg.get("content")
                if isinstance(content, list):
                    parts = [b.get("text", "") for b in content
                             if isinstance(b, dict) and b.get("type") == "text"]
                    if parts:
                        text = "\n".join(parts)
                elif isinstance(content, str) and content:
                    text = content
    except Exception as e:
        print(f"stop_gate: transcript読み取り失敗のためfail-open: {e}", file=sys.stderr)
        return None
    return text


def find_todo(data):
    """環境変数を最優先し、無ければ当該プロジェクトの tasks/todo.md を参照する。"""
    cand = os.environ.get("FURUFURU_FABLE_TODO")
    if cand and os.path.exists(cand):
        return cand
    cwd = data.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR")
    if cwd:
        p = os.path.join(cwd, "tasks", "todo.md")
        if os.path.exists(p):
            return p
    return None


def check(data):
    reasons = []

    tail = None
    text = last_assistant_text(data.get("transcript_path"))
    if text:
        tail = text[-TAIL_CHARS:]
        # 入力待ち・承認待ちの文面は約束とみなさない（誤ブロック防止）
        waiting = re.search(r"(待ち|保留|承認|確認ください|どうしますか|よろしいですか|input)", tail)
        if not waiting:
            for pat in PROMISE_PATTERNS:
                m = re.search(pat, tail)
                if m:
                    reasons.append(
                        f"B10-4違反の疑い: 最終出力が未実行の約束で終わっている（検出: 「{m.group(0)[:40]}」）。"
                        "宣言した作業を実行してから終了するか、ユーザー入力待ちである旨を明示すること。"
                    )
                    break

    todo = find_todo(data)
    if todo:
        try:
            with open(todo, encoding="utf-8") as f:
                body = f.read()
            unchecked = re.findall(r"^\s*-\s*\[ \]\s*(.+)$", body, re.MULTILINE)
            unchecked = [u for u in unchecked if not re.match(r"^<.+>$", u.strip())]
            if unchecked:
                explained = bool(tail and re.search(r"(待ち|保留|ブロック|不合格|未完了|要確認|input)", tail))
                if not explained:
                    reasons.append(
                        f"B10-4違反の疑い: todo.md に未チェック項目が{len(unchecked)}件残っている"
                        f"（先頭: 「{unchecked[0][:40]}」）。完了させるか、未完了の理由を出力に明示すること。"
                    )
            m = re.search(r"連続失敗回数:\s*(\d+)", body)
            if m and int(m.group(1)) >= 2:
                reasons.append(
                    "B2-3発動: 同一アプローチの連続失敗が2回に達している。"
                    "単純リトライを停止し、根本原因を再診断して別アプローチの計画に差し替えること。"
                )
        except Exception as e:
            print(f"stop_gate: todo.md読み取り失敗のため当該検査をスキップ: {e}", file=sys.stderr)

    return reasons


def main():
    data = read_hook_input()
    if data.get("stop_hook_active"):
        sys.exit(0)
    reasons = check(data)
    if reasons:
        print(json.dumps({"decision": "block", "reason": " / ".join(reasons)}, ensure_ascii=False))
    sys.exit(0)


if __name__ == "__main__":
    main()
