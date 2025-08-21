# AMERICANO システム分析

## 概要
AMERICANOは、議論生成のための新しいフレームワークで、談話駆動分解とエージェント相互作用を特徴とする。

## システム構成

### 1. 生成エージェント (Generation Agent)
議論生成を以下の順次アクションに分解：

1. **Claim Generation Action**: 命題に反駁する強力な主張を生成
2. **Reasoning Generation Action**: 主張を支持する詳細な論理的推論を生成
3. **Concession Generation Action**: 元の命題への潜在的な認識を作成
4. **Argument Generation Action**: 中間コンテンツを整理して最終的な反駁論を生成

### 2. 議論改良モジュール (Argument Refinement Module)
- **評価エージェント (Evaluation Agent)**: 議論草案を評価してフィードバックを提供
- **改良エージェント (Refinement Agent)**: フィードバックに基づいて草案を修正

## 技術的特徴

### 分解アプローチ
- 議論理論に基づく談話構造を利用
- p(y|x) = p(y|a,r,c,x)p(a|r,c,x)p(r|c,x)p(c|x)
- c: claim, r: reasoning, a: acknowledgement

### プロンプト設計
- 各アクションに特化したプロンプト
- 多数決投票による主張ランキング
- NLIモデルによる推論検証

### 評価基準
- 関連性 (relevance)
- 論理性 (logic)
- 一貫性 (coherence)
- 説得力 (persuasion)

## 実装詳細

### ファイル構成（GitHubリポジトリより）
- debate2write_arg_gen.py: メインの議論生成コード
- openai_generation.py: OpenAI API呼び出し
- prompts/: 各種プロンプトファイル
  - debate_discussion.txt
  - persona_creation.txt
  - persona_selection.txt
  - plan_distillation.txt
  - surface_generation_step2.txt

### 評価結果
- 人間評価で既存手法を上回る性能
- 適切性、内容豊富さ、全体品質で優秀
- 91.67%の有効性スコア（分解なしの場合）

## 制限事項
1. 改良モジュールは議論草案のみを修正（アクション自体は修正しない）
2. インタラクティブな議論プロセスは未対応
3. 事実確認機能の統合が必要

