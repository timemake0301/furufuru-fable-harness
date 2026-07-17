# furufuru-fable-harness

Claude Code 用の品質オーケストレーション・ハーネス（プロジェクト単位・実験版）。

**English TL;DR**: A project-scoped quality-orchestration harness for Claude Code. It separates worker / evaluator / reviser roles, makes "fitness to the original request" the first axis of every evaluation, forces execution-grounded verification (no "it should work"), and pins the criteria set across revision cycles so the eval→revise loop actually converges. Grown from an experiment in reproducing Claude Fable 5's quality behavior on Opus 4.8 / Sonnet 5, validated over three rounds of live testing. Docs and prompts are in Japanese.

## これは何か

「AIの成果物の品質を、AI自身の評価→修正ループで担保する」ためのハーネスです。次の失敗様式を、実測で確認した上で契約（エージェント定義・常駐ルール）のレベルで塞いでいます:

| 塞いだ失敗様式 | 対策 |
|---|---|
| 評価器がチェックリストは満たすが**依頼と食い違う**成果物を合格させる（例: 依頼は定員20、実装は100 — 素通り） | 評価の第一軸を「要件適合」にし、当初依頼/requirements を評価器の必須入力に |
| 「実行して通る」系の基準を**実行せずに推測で採点**する | 評価器に Bash を付与し静的推測を禁止。実行不能時は「判定不能」として証跡を要求 |
| 低確信の「疑い」が合格を永遠に妨げる（**疑いデッドロック**） | 合格＝違反0。疑いは合否に算入せず、全件併記して司令塔へ回付 |
| 再評価のたびに新しい評価器が新しい fail を積み、**「違反0」が動く標的**になる（非収束） | O4-7 基準ピン留め: 合否対象を初回基準集合に固定。新規の気づきは疑い行き、基準拡大は司令塔の承認制 |
| サブエージェントの返りから**重要な留保が要約で消える** | worker-contract（status / claims+confidence / assumptions / escape-hatch）で構造化 |
| ターンが「これから〜します」という**未実行の約束**で終わる | Stop フック（stop_gate.py）が機械検査して差し戻し |

検証の経緯と実測結果は [docs/VALIDATION.md](docs/VALIDATION.md)、設計の原型は [docs/DESIGN.md](docs/DESIGN.md) を参照。

## 構成

```
CLAUDE.md                      # 常駐ドクトリン（L0原則・規律・O層目次）。プロジェクトメモリとして自動ロード
.claude/
├── settings.json              # Stop フック配線
├── agents/                    # 品質エージェント4体（評価器・修正器・反証担当・統合専任）
│   └── quality-{evaluator,reviser,disconfirmer,synthesizer}.md
├── skills/furufuru-fable-v2/  # スキル本体
│   ├── SKILL.md               # 層構造（L1〜L5）とO層（O1〜O6）の常駐コア
│   ├── references/01〜12      # 詳細ルール（該当局面でのみ読む設計）
│   ├── domains/               # ドメイン別合格基準（frontend/backend/docs/data）
│   └── templates/             # requirements・todo・handoff・eval-report・worker-contract 等の雛形
└── hooks/                     # stop_gate（終了規律）・handoff_gate（引継ぎ検査）・machine_verify（外形検査）
verify_setup.py                # 配置の機械検証
docs/                          # 設計文書・検証履歴・司令塔プロンプト
```

## インストール（プロジェクト単位）

**前提**: Claude Code、Python 3.8+（フック・検証用）。

**新規プロジェクトなら**: このリポジトリを clone して、その中で作業を始めるだけです。

**既存プロジェクトに入れるなら**: `CLAUDE.md` と `.claude/` をプロジェクトルートへコピーします。

```bash
git clone https://github.com/timemake0301/furufuru-fable-harness.git
cp -r furufuru-fable-harness/CLAUDE.md furufuru-fable-harness/.claude あなたのプロジェクト/
```

既存ファイルがある場合のマージ:
- 既に `CLAUDE.md` がある → 本リポジトリの `furufuru-fable-v2 BEGIN`〜`END` ブロックを既存ファイルの末尾に追記
- 既に `.claude/settings.json` がある → `hooks.Stop` のエントリだけ追記
- 既に `.claude/agents/` に同名エージェントがある場合のみ名前を調整

**配置確認**:
```bash
python verify_setup.py   # 全項目 PASS なら準備完了
```

## 使い方

**A. 普通のタスク** — 何もしなくてよい。CLAUDE.md の L0 原則と規律（結論先行・暗黙要件の特定・検証済み/未検証の区別明記・正直な失敗報告）は全応答に自動で効きます。

**B. デフォルト起動メッセージ（推奨）** — 成果物のあるタスク（コード・文書・データ・UI 等）は、最初のメッセージをこのテンプレで送る:

```
【依頼】
<やってほしいことを1〜3行で>

【完了条件】
<何が観察できたら完了か。例: テスト全通過 ／ ◯◯が実際に動く ／ この3観点を網羅したレポート>

【制約・前提】
<技術選定・触ってはいけない範囲・参照すべき資料・好み。なければ「特になし」>

進め方: furufuru-fable-v2 の運用で。
1. 着手前に、採用解釈と暗黙要件（書かれていないが満たすべきと推定したこと）を数行で示してから進めて。
2. 成果物ができたら quality-evaluator に「成果物＋この依頼文＋実行証跡」を渡して評価し、未達は quality-reviser で最低修正要件のみ修正→同基準で再評価（O4-7 基準ピン留め・最大3サイクル）。回付された疑いはあなたが司令塔として裁定して。
3. 完了報告はこの完了条件への照合として書いて。
※ 単純・小規模な作業なら 2 の評価ループは省略してよい（過剰適用しない）。
```

【完了条件】が本体である。評価ループの上限は依頼文の明確さで決まる（要件が明文でないと、評価器の要件適合軸も完了報告の照合も効かない）。書きにくいときは「これができてなかったら差し戻す、という点を1つ挙げる」と考える。それすら不明瞭なら依頼はまだ調査フェーズなので、評価ループなしで「まず◯◯を調べて選択肢を出して」と投げるほうが適切である。

**C. 数日規模・セッションを跨ぐタスク** — セッション終了時:

```
ここまでを .claude/skills/furufuru-fable-v2/templates/handoff.md の形式で handoff.md に書き出して。未解決も正直に。
```

検査: `python .claude/hooks/handoff_gate.py --handoff handoff.md`（exit 0 で漏れなし）。次のセッションの最初のメッセージ:

```
<作業フォルダ>/handoff.md を読んで、furufuru-fable-v2 の再開プロトコル（requirements → handoff → todo → lessons の順）で続きから進めて。最初に「どこまで完了していて、次に何をするか」を一行で確認して。
```

## モデル構成

エージェント4体は `model: sonnet` を既定にしています（司令塔=上位モデル × 艦隊=軽量モデルの非対称構成。検証ラウンド3で Opus 4.8 司令塔 × Sonnet 5 艦隊の実用性を確認済み）。全部を司令塔と同じモデルで動かしたい場合は、各 `.claude/agents/*.md` の frontmatter から `model: sonnet` の行を消してください。

## 制限・正直な注意

- 本ハーネスのルールは**観察された挙動の一般化であり、仮説**です。効果は特定のタスク群での実測（3ラウンド）に基づき、あらゆるタスクでの品質向上を保証しません。
- プロンプト・ドキュメントは日本語です。モデルは日本語指示に従いますが、英語プロジェクトでの検証はしていません。
- stop_gate の「未実行の約束」検出はヒューリスティックです（fail-open 設計・差し戻しは1ターン1回）。フックの入出力仕様は Claude Code のバージョンに依存します。
- 評価器の Bash はテスト・検証コマンドの実行を想定しています。信頼できないコードを検収する場合はサンドボックス等の実行環境側の防御を併用してください。
- ドメイン基準（domains/）は「床」であり「天井」ではありません。育てる前提のリビング・ドキュメントです。

## License

MIT
