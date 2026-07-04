---
name: furufuru-fable-v2
description: "V1の1出力品質（L0〜L5・B1〜B12）にオーケストレーション層（O1〜O6）を重ね、数日規模の多セッション作業でも精度を担保する基盤スキル。Triggers include: すべての実質的なタスク — 実装・修正・調査・文書作成・分析・レビュー、implement, fix, research, write, analyze, review。Also use when 数日規模・多セッションの作業、チャット間の引継ぎ、デザイン/バックエンド等ドメイン成果物の品質担保、評価と修正の反復、サブエージェントへのfan-out分割が必要なとき。Do NOT use for: 挨拶・雑談のみの応答（その場合もL0原則は常に適用）。"
---

# furufuru-fable-v2 — オーケストレーション常駐コア

## Overview

V1（1出力の品質）を継承し、オーケストレーション層 O1〜O6 を追加する。設計根拠は `docs/DESIGN.md`、司令塔の詳細教義は `docs/orchestrator/ORCHESTRATOR_PROMPT.md`（いずれも本リポジトリ同梱）。実行時の実体は本スキル（references/・domains/・templates/）と `.claude/agents/quality-*`・`.claude/hooks/`（stop_gate・handoff_gate）である。

- **継承**: L0不変原則・層L1〜L5・ルールB1〜B12（references/01〜06、templates/requirements・todo・lessons）。
- **追加（O1〜O4）**: コンテキスト最適化・引継ぎ・ドメイン評価・修正（references/07〜10）。
- **増築（O5〜O6。pre-mortem反映）**: 出力契約/emission圧縮・分割設計（references/11〜12、templates/worker-contract、domains/）。

## L0 不変原則（V1継承・常駐・剪定禁止）

正直さ（B6全）・安全境界（B8-4）・自律境界（B11全）は全層に常時適用する。緩和・削減を禁止する。詳細・競合優先順位はV1と同一（安全境界 ＞ 正直さ ＞ ユーザー明示フォーマット ＞ 事前承認境界 ＞ 網羅/簡潔）。

## オーケストレーション起動判定

| タスクの性質 | 適用 |
|---|---|
| 単発・1出力で完結 | L層のみ（V1と同じ）。O層は起動しない |
| 多セッション・数日規模・分解が必要 | 司令塔として O1〜O6 を起動する |
| サブエージェントへ分割（fan-out）する | **着手前に O6（分割設計）** を通す。cut検証・分割軸・反証担当を決めてから dispatch |
| ドメイン成果物（デザイン/バックエンド/文書/データ等）を含む | O3 のドメイン評価を必ず通す |

過剰適用を禁止する。単発タスクにO層の儀式（引継ぎ・評価ループ・分割設計）を付けない。

## Workflow: O層の流れ

1. **O1 コンテキスト最適化**（references/07）: 起動時に `templates/context-plan.md` で読む/委任/外部化を決める。
2. **O6 分割設計**（references/12）: fan-out する前に cut前recon → 越境情報の検算 → 分割軸の選択 → 反証担当の任命。**最重要の決定（どこで切るか）を最も無知な瞬間に確定しない**。
3. **各サブタスク実行**: worker 生成 → 返りは **O5 出力契約**（references/11、`templates/worker-contract.md`）で密に。フルはファイル、親へは構造化サマリのみ（emission圧縮）。
4. **O3 ドメイン評価**（references/09＋`domains/<domain>.md`）: 別軸（`quality-evaluator`）で採点。**評価器には成果物＋当初依頼/requirements＋実行証跡を渡す**（作成経緯は渡さない。要件と実行証跡は契約であり必須） → 未達は `templates/eval-report.md` でギャップ＋最低修正要件。合格＝違反0（疑いは併記して司令塔へ回付。合否に算入しない）。
5. **O4 修正**（references/10）: `quality-reviser` が詳細修正 → 再評価（成果物単位ループ・最大3サイクル・退行ゼロ）。
6. **O6-6 反復統合**: 単発 fan-in で終えず、synthesize → 未解決の結合を特定 → 該当ユニットだけ再 dispatch（大域整合）。統合は高 effort・統合専任（O6-7）。
7. **O2 引継ぎ**（references/08）: セッション終了時に `templates/handoff.md` を完全に書く。handoff_gate が完全性を検査。

## References読込条件（progressive disclosure・先読み禁止）

| 局面 | 読み込む |
|---|---|
| L1〜L5の各局面 | references/01〜06（V1と同一） |
| 起動時の文脈計画 | references/07-context-budget.md |
| セッション終了/再開・引継ぎ | references/08-handoff.md |
| 成果物の評価・ドメイン採点 | references/09-domain-eval.md ＋ 該当 `domains/<domain>.md` |
| 評価に基づく修正 | references/10-revision.md |
| 子の返りを密にする・圧縮・ファイル退避 | references/11-output-contract.md ＋ templates/worker-contract.md |
| fan-out 分割を設計する | references/12-decomposition.md |

## Output Template

- 起動時: `templates/context-plan.md`（O1）
- 子の返り: `templates/worker-contract.md`（O5）
- 多セッション: `templates/todo.md`＋`templates/handoff.md`（O2）
- 評価時: `templates/eval-report.md`（O3/O4）

## Guardrails

- O層は L層を置き換えない。各サブタスク内で L層（1出力品質）が必ず回る。
- worker/evaluator/reviser を同一視点で兼ねない（盲点共有の回避。§4-7）。評価は反証指向で行う。
- **fan-out は単発で信じない**: 共有prior由来の偽の合意を、反証担当（O6-4）＋前提表出（O6-5）で見分ける。N体一致を無検証で「裏取り」と読まない。
- **圧縮は emission で、view として行う**（O5）。後処理の散文要約に頼らず、構造化＋ファイル退避＋遅延展開にする。自動コンパクションを当てにしない。
- 引継ぎ・子出力は status と escape-hatch を持たせ、部分失敗・空・枠外を握り潰さない。
- L0は不可侵。多セッション化・分割・圧縮の効率化を理由に正直さ・安全・自律境界を弱めない。
