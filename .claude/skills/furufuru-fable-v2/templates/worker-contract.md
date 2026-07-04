# 子（worker/サブエージェント）出力契約（O5）

<!-- 親が嵩を抱えないよう、子の返りを生まれた時点で密にする。references/11-output-contract.md 参照。 -->
<!-- フルはファイルへ。親へは下の構造化サマリのみ返す。地の文・前置き・再掲は書かない（O5-1）。 -->

## status
- complete | blocked | partial
- partial/blocked の理由:
- 空の場合の区別: 「正当に空（探したが無かった）」か「失敗（実行できなかった）」か明記（O5-5）

## claims（各 claim に根拠を併記。O5-7）
- claim:
  - confidence: 高 | 中 | 低
  - scope/caveat:        # load-bearing な留保は必ずここへ。圧縮で消さない（O5-3）
  - conflict-flag:       # 他の子と衝突しうる点（あれば）
  - evidence:            # 出所・該当ファイル/行

## assumptions（依存している load-bearing 前提。偽合意の判定材料。O6-5）
-

## escape-hatch（どの枠にも入らないが重要な所見。O5-4）
-

## full-output（フル成果物のファイルパス。親は必要時のみ読む＝遅延展開。O5-2）
-
