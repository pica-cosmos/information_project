# AMERICANO システム仕様書
## 議論生成のための談話駆動分解とエージェント相互作用フレームワーク

**作成者**: Manus AI  
**作成日**: 2025年8月21日  
**バージョン**: 1.0  

---

## 目次

1. [概要](#概要)
2. [システム要件](#システム要件)
3. [アーキテクチャ設計](#アーキテクチャ設計)
4. [コンポーネント仕様](#コンポーネント仕様)
5. [API設計](#api設計)
6. [データモデル](#データモデル)
7. [プロンプト設計](#プロンプト設計)
8. [評価システム](#評価システム)
9. [実装ガイドライン](#実装ガイドライン)
10. [テスト戦略](#テスト戦略)
11. [デプロイメント](#デプロイメント)
12. [参考文献](#参考文献)

---


## 1. 概要

### 1.1 プロジェクト背景

議論生成は自然言語処理における重要な課題であり、厳密な推論と適切な内容構成を要求する複雑なタスクです。従来の大規模言語モデル（LLM）は、トークンレベルの左から右への生成パラダイムにより、複雑な議論構造の生成において限界を示していました[1]。

AMERICANOシステムは、この課題に対処するため、議論理論と談話構造に基づく新しいアプローチを提案します。本システムは、議論生成プロセスを談話駆動の順次アクションに分解し、複数のエージェントによる相互作用を通じて高品質な反駁論を生成することを目的としています。

### 1.2 システム目標

AMERICANOシステムの主要な目標は以下の通りです：

**主要目標**：
- 与えられた命題に対する説得力のある反駁論の自動生成
- 議論の一貫性と論理的整合性の確保
- 多様で豊富な内容を含む議論の生成
- 人間の議論作成プロセスの模倣

**技術的目標**：
- 談話構造に基づく議論分解の実現
- マルチエージェントシステムによる反復的改良
- ゼロショットプロンプティングによるモデル訓練不要の実装
- 自動評価と人間評価の両方に対応した品質保証

### 1.3 システム特徴

AMERICANOシステムは以下の革新的特徴を持ちます：

**談話駆動分解**：議論生成を主張（Claim）、推論（Reasoning）、譲歩（Concession）、最終議論（Argument）の4つの順次アクションに分解します。これにより、各コンポーネントに特化した高品質な生成が可能になります。

**マルチエージェント相互作用**：生成エージェント、評価エージェント、改良エージェントの3つのエージェントが協調して動作し、人間の議論作成プロセスである「草案作成→評価→修正」のサイクルを模倣します。

**反復的改良メカニズム**：評価エージェントからのフィードバックに基づいて、改良エージェントが議論草案を段階的に改善し、最終的に高品質な議論を生成します。

### 1.4 適用領域

本システムは以下の領域での活用が期待されます：

- **教育分野**：議論スキルの学習支援、批判的思考の育成
- **研究分野**：学術論文の反駁セクション作成支援
- **法務分野**：法的議論の構築支援
- **ジャーナリズム**：多角的視点の記事作成支援
- **政策立案**：政策提案に対する反対意見の検討

### 1.5 期待される成果

AMERICANOシステムの導入により、以下の成果が期待されます：

- 従来手法と比較して20%以上の議論品質向上
- 91%以上の有効な反駁論生成率
- 多様性指標における30%以上の改善
- 人間評価における全項目での優位性確保



## 2. システム要件

### 2.1 機能要件

#### 2.1.1 議論生成機能

**FR-001: 命題入力処理**
- システムは自然言語で記述された命題を入力として受け取る
- 命題の形式検証と前処理を実行する
- 最大1000文字までの命題に対応する

**FR-002: 反駁論生成**
- 入力された命題に対する説得力のある反駁論を生成する
- 生成される議論は主張、推論、譲歩、結論の構造を持つ
- 生成時間は命題あたり平均30秒以内とする

**FR-003: 順次アクション実行**
- 主張生成アクション：命題に反駁する中心的な主張を生成
- 推論生成アクション：主張を支持する詳細な論理的推論を生成
- 譲歩生成アクション：元命題への潜在的な認識を作成
- 議論生成アクション：各コンポーネントを統合して最終議論を生成

#### 2.1.2 品質保証機能

**FR-004: 自動評価**
- 関連性、論理性、一貫性、説得力の4つの観点から議論を評価
- 各観点について1-5のスケールで数値評価を提供
- 評価結果に基づく詳細なフィードバックを生成

**FR-005: 反復的改良**
- 評価結果に基づいて議論草案を自動的に改良
- 最大3回までの改良サイクルを実行
- 改良前後の品質比較レポートを提供

#### 2.1.3 多様性確保機能

**FR-006: 複数候補生成**
- 主張生成段階で複数の候補を生成（デフォルト5個）
- 多数決投票による最適候補の選択
- 生成結果の多様性指標を計算・表示

### 2.2 非機能要件

#### 2.2.1 性能要件

**NFR-001: 応答時間**
- 単一命題に対する議論生成：30秒以内
- 評価・改良サイクル：10秒以内
- システム起動時間：5秒以内

**NFR-002: スループット**
- 同時処理可能な命題数：10件
- 1日あたりの処理可能件数：1000件
- ピーク時の応答時間劣化：20%以内

**NFR-003: リソース使用量**
- メモリ使用量：8GB以内
- CPU使用率：平均70%以下
- ストレージ使用量：100GB以内

#### 2.2.2 可用性要件

**NFR-004: システム可用性**
- 稼働率：99.5%以上
- 計画停止時間：月4時間以内
- 障害復旧時間：1時間以内

**NFR-005: データ整合性**
- 生成結果の永続化保証
- バックアップ取得：日次
- データ復旧時間：30分以内

#### 2.2.3 セキュリティ要件

**NFR-006: アクセス制御**
- API認証機能の実装
- ユーザー権限管理
- 監査ログの記録

**NFR-007: データ保護**
- 入力データの暗号化
- 通信経路の暗号化（TLS 1.3）
- 個人情報の匿名化処理

### 2.3 技術要件

#### 2.3.1 プラットフォーム要件

**TR-001: 実行環境**
- Python 3.8以上
- Linux/Windows/macOS対応
- Docker環境での実行サポート

**TR-002: 依存関係**
- OpenAI API（GPT-4以上推奨）
- HuggingFace Transformers
- FastAPI（Web API提供）
- PostgreSQL（データ永続化）

#### 2.3.2 統合要件

**TR-003: API統合**
- RESTful API設計
- OpenAPI 3.0仕様準拠
- JSON形式でのデータ交換

**TR-004: 外部サービス連携**
- OpenAI API連携
- NLI（Natural Language Inference）モデル連携
- 評価用外部データセット連携

### 2.4 制約条件

#### 2.4.1 技術的制約

**C-001: LLM依存性**
- OpenAI APIの利用制限に依存
- レート制限：分あたり60リクエスト
- コスト制約：月額$1000以内

**C-002: 言語制約**
- 主要対応言語：英語
- 日本語対応：部分的サポート
- その他言語：将来対応予定

#### 2.4.2 運用制約

**C-003: データ制約**
- 個人情報を含む命題の処理制限
- 機密情報の処理禁止
- 著作権保護コンテンツの処理制限

**C-004: 利用制約**
- 商用利用：ライセンス契約必要
- 学術利用：自由利用可能
- 再配布：ソースコード公開必要


## 3. アーキテクチャ設計

### 3.1 システム全体アーキテクチャ

AMERICANOシステムは、マイクロサービスアーキテクチャを採用し、以下の主要コンポーネントで構成されます：

```
┌─────────────────────────────────────────────────────────────┐
│                    AMERICANO System                        │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │   Web API   │  │  Admin UI   │  │ Monitoring  │        │
│  │  Gateway    │  │  Dashboard  │  │  Service    │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │ Generation  │  │ Evaluation  │  │ Refinement  │        │
│  │   Agent     │  │   Agent     │  │   Agent     │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │   Prompt    │  │    LLM      │  │    NLI      │        │
│  │  Manager    │  │  Service    │  │  Service    │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
├─────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐        │
│  │ PostgreSQL  │  │    Redis    │  │   File      │        │
│  │  Database   │  │    Cache    │  │  Storage    │        │
│  └─────────────┘  └─────────────┘  └─────────────┘        │
└─────────────────────────────────────────────────────────────┘
```

### 3.2 レイヤー構成

#### 3.2.1 プレゼンテーション層

**Web API Gateway**
- RESTful APIエンドポイントの提供
- 認証・認可の処理
- レート制限の実装
- リクエスト・レスポンスの検証

**Admin UI Dashboard**
- システム管理者向けの管理画面
- 議論生成履歴の閲覧
- システム設定の変更
- 統計情報の表示

**Monitoring Service**
- システムメトリクスの収集
- ログ集約と分析
- アラート機能
- パフォーマンス監視

#### 3.2.2 ビジネスロジック層

**Generation Agent**
- 議論生成の中核コンポーネント
- 4つの順次アクションの実行
- 主張ランキングと選択
- 中間結果の管理

**Evaluation Agent**
- 議論品質の自動評価
- 4つの評価観点での採点
- フィードバック生成
- 評価履歴の管理

**Refinement Agent**
- 評価結果に基づく議論改良
- 反復的改良プロセスの制御
- 改良履歴の追跡
- 収束判定の実装

#### 3.2.3 サービス層

**Prompt Manager**
- プロンプトテンプレートの管理
- 動的プロンプト生成
- プロンプトバージョン管理
- A/Bテスト機能

**LLM Service**
- OpenAI API連携
- リクエスト管理とキューイング
- レスポンス解析と検証
- エラーハンドリング

**NLI Service**
- 自然言語推論の実行
- 推論と主張の整合性検証
- 論理的一貫性の評価
- 矛盾検出機能

#### 3.2.4 データ層

**PostgreSQL Database**
- 議論生成履歴の永続化
- ユーザー情報の管理
- システム設定の保存
- 評価結果の蓄積

**Redis Cache**
- 頻繁にアクセスされるデータのキャッシュ
- セッション情報の管理
- 一時的な処理結果の保存
- 分散ロック機能

**File Storage**
- プロンプトテンプレートファイル
- ログファイル
- バックアップファイル
- 設定ファイル

### 3.3 データフロー設計

#### 3.3.1 議論生成フロー

```
Input Proposition
       ↓
┌─────────────────┐
│ Claim Generation│
│     Action      │
└─────────────────┘
       ↓
┌─────────────────┐
│ Claim Ranking & │
│   Selection     │
└─────────────────┘
       ↓
┌─────────────────┐
│   Reasoning     │
│   Generation    │
└─────────────────┘
       ↓
┌─────────────────┐
│ NLI Verification│
└─────────────────┘
       ↓
┌─────────────────┐
│   Concession    │
│   Generation    │
└─────────────────┘
       ↓
┌─────────────────┐
│   Argument      │
│   Generation    │
└─────────────────┘
       ↓
   Draft Argument
```

#### 3.3.2 改良フロー

```
Draft Argument
       ↓
┌─────────────────┐
│   Evaluation    │
│     Agent       │
└─────────────────┘
       ↓
   Feedback
       ↓
┌─────────────────┐
│   Refinement    │
│     Agent       │
└─────────────────┘
       ↓
  Refined Argument
       ↓
┌─────────────────┐
│  Convergence    │
│   Check         │
└─────────────────┘
       ↓
Final Argument / Continue Refinement
```

### 3.4 セキュリティアーキテクチャ

#### 3.4.1 認証・認可

**JWT認証**
- JSON Web Tokenによる認証
- アクセストークンとリフレッシュトークンの分離
- トークンの有効期限管理
- 署名検証による改ざん防止

**ロールベースアクセス制御（RBAC）**
- ユーザー、管理者、システム管理者の3つのロール
- 機能別のアクセス権限設定
- 最小権限の原則に基づく設計
- 動的権限変更機能

#### 3.4.2 データ保護

**暗号化**
- データベース内データの暗号化（AES-256）
- 通信経路の暗号化（TLS 1.3）
- APIキーの安全な管理
- 秘密鍵のハードウェアセキュリティモジュール（HSM）保管

**プライバシー保護**
- 個人識別情報の自動検出と匿名化
- データ保持期間の設定と自動削除
- GDPR準拠のデータ処理
- 監査ログの暗号化保存

### 3.5 スケーラビリティ設計

#### 3.5.1 水平スケーリング

**マイクロサービス分離**
- 各エージェントの独立デプロイ
- コンテナベースの実行環境
- Kubernetesによるオーケストレーション
- 自動スケーリング機能

**ロードバランシング**
- アプリケーションロードバランサーの配置
- ヘルスチェック機能
- 障害時の自動フェイルオーバー
- セッション親和性の管理

#### 3.5.2 垂直スケーリング

**リソース最適化**
- CPU集約的処理の最適化
- メモリ使用量の監視と調整
- ガベージコレクションの最適化
- データベースクエリの最適化

**キャッシュ戦略**
- 多層キャッシュアーキテクチャ
- キャッシュ無効化戦略
- 分散キャッシュの一貫性保証
- キャッシュヒット率の監視


## 4. コンポーネント仕様

### 4.1 Generation Agent（生成エージェント）

#### 4.1.1 概要

Generation Agentは、AMERICANOシステムの中核コンポーネントであり、議論生成プロセス全体を管理します。談話理論に基づく4つの順次アクションを実行し、構造化された高品質な反駁論を生成します。

#### 4.1.2 主要機能

**Claim Generation Action（主張生成アクション）**

主張生成アクションは、入力された命題に対する中心的な反駁主張を生成します。このアクションでは、複数の候補主張を生成し、多数決投票により最適な主張を選択する戦略を採用します。

```python
class ClaimGenerationAction:
    def __init__(self, llm_service, prompt_manager):
        self.llm_service = llm_service
        self.prompt_manager = prompt_manager
        self.num_candidates = 5
        self.num_votes = 3
    
    def execute(self, proposition: str) -> ClaimResult:
        # 複数の候補主張を生成
        candidates = self.generate_claim_candidates(proposition)
        
        # 多数決投票による選択
        selected_claim = self.rank_and_select_claims(proposition, candidates)
        
        return ClaimResult(
            claim=selected_claim,
            candidates=candidates,
            confidence_score=self.calculate_confidence(selected_claim)
        )
```

**Reasoning Generation Action（推論生成アクション）**

推論生成アクションは、選択された主張を支持する詳細な論理的推論を生成します。NLI（Natural Language Inference）モデルを使用して、生成された推論が主張を適切に支持しているかを検証します。

```python
class ReasoningGenerationAction:
    def __init__(self, llm_service, nli_service, prompt_manager):
        self.llm_service = llm_service
        self.nli_service = nli_service
        self.prompt_manager = prompt_manager
        self.max_refinement_iterations = 3
    
    def execute(self, proposition: str, claim: str) -> ReasoningResult:
        reasoning = self.generate_initial_reasoning(proposition, claim)
        
        # NLI検証と反復的改良
        for iteration in range(self.max_refinement_iterations):
            if self.verify_reasoning_entailment(claim, reasoning):
                break
            reasoning = self.refine_reasoning(proposition, claim, reasoning)
        
        return ReasoningResult(
            reasoning=reasoning,
            entailment_score=self.nli_service.calculate_entailment(claim, reasoning),
            refinement_iterations=iteration + 1
        )
```

**Concession Generation Action（譲歩生成アクション）**

譲歩生成アクションは、元の命題に対する潜在的な認識や反対意見への対処を生成します。これにより、議論の説得力と包括性を向上させます。

```python
class ConcessionGenerationAction:
    def __init__(self, llm_service, prompt_manager):
        self.llm_service = llm_service
        self.prompt_manager = prompt_manager
    
    def execute(self, proposition: str, claim: str, reasoning: str) -> ConcessionResult:
        concession = self.generate_concession(proposition, claim, reasoning)
        
        return ConcessionResult(
            concession=concession,
            relevance_score=self.calculate_relevance(proposition, concession),
            balance_score=self.calculate_balance(claim, concession)
        )
```

**Argument Generation Action（議論生成アクション）**

議論生成アクションは、生成された各コンポーネント（主張、推論、譲歩）を統合し、一貫性のある最終的な反駁論を生成します。

```python
class ArgumentGenerationAction:
    def __init__(self, llm_service, prompt_manager):
        self.llm_service = llm_service
        self.prompt_manager = prompt_manager
    
    def execute(self, components: ArgumentComponents) -> ArgumentResult:
        argument = self.synthesize_argument(components)
        
        return ArgumentResult(
            argument=argument,
            coherence_score=self.calculate_coherence(argument),
            completeness_score=self.calculate_completeness(components, argument)
        )
```

#### 4.1.3 設定パラメータ

| パラメータ名 | デフォルト値 | 説明 |
|-------------|-------------|------|
| num_claim_candidates | 5 | 生成する主張候補数 |
| num_ranking_votes | 3 | 主張ランキングの投票回数 |
| max_reasoning_refinement | 3 | 推論改良の最大反復回数 |
| nli_threshold | 0.7 | NLI検証の閾値 |
| temperature | 0.7 | LLM生成時の温度パラメータ |
| max_tokens | 512 | 各コンポーネントの最大トークン数 |

### 4.2 Evaluation Agent（評価エージェント）

#### 4.2.1 概要

Evaluation Agentは、生成された議論草案の品質を多面的に評価し、改良のための詳細なフィードバックを提供します。4つの主要評価観点（関連性、論理性、一貫性、説得力）に基づく包括的な評価を実行します。

#### 4.2.2 評価観点

**関連性（Relevance）評価**

議論が入力命題に対して適切に関連しているかを評価します。議論の焦点が命題から逸脱していないか、反駁として機能しているかを判定します。

```python
class RelevanceEvaluator:
    def __init__(self, llm_service):
        self.llm_service = llm_service
        self.evaluation_prompt = """
        命題: {proposition}
        議論: {argument}
        
        この議論が命題に対してどの程度関連性があるかを1-5のスケールで評価してください。
        評価基準:
        1: 全く関連していない
        2: わずかに関連している
        3: 適度に関連している
        4: 高度に関連している
        5: 完全に関連している
        """
    
    def evaluate(self, proposition: str, argument: str) -> EvaluationResult:
        score = self.llm_service.evaluate(
            self.evaluation_prompt.format(
                proposition=proposition,
                argument=argument
            )
        )
        
        feedback = self.generate_relevance_feedback(proposition, argument, score)
        
        return EvaluationResult(
            aspect="relevance",
            score=score,
            feedback=feedback,
            suggestions=self.generate_improvement_suggestions(score, feedback)
        )
```

**論理性（Logic）評価**

議論の論理的構造と推論の妥当性を評価します。前提から結論への論理的な流れ、論理的誤謬の有無、証拠の適切性を検証します。

**一貫性（Coherence）評価**

議論内の各要素間の一貫性と、全体的な構造の整合性を評価します。矛盾する記述の有無、談話マーカーの適切な使用、文章の流れを検証します。

**説得力（Persuasion）評価**

議論が読者を説得する力を評価します。感情的訴求、論理的説得、信頼性の構築、反対意見への対処などを総合的に判定します。

#### 4.2.3 フィードバック生成

```python
class FeedbackGenerator:
    def __init__(self, llm_service):
        self.llm_service = llm_service
    
    def generate_comprehensive_feedback(self, evaluation_results: List[EvaluationResult]) -> ComprehensiveFeedback:
        # 各観点の評価結果を統合
        overall_score = self.calculate_overall_score(evaluation_results)
        
        # 強みと弱みの特定
        strengths = self.identify_strengths(evaluation_results)
        weaknesses = self.identify_weaknesses(evaluation_results)
        
        # 具体的な改善提案
        improvement_suggestions = self.generate_improvement_suggestions(evaluation_results)
        
        return ComprehensiveFeedback(
            overall_score=overall_score,
            aspect_scores={result.aspect: result.score for result in evaluation_results},
            strengths=strengths,
            weaknesses=weaknesses,
            improvement_suggestions=improvement_suggestions,
            priority_areas=self.identify_priority_areas(evaluation_results)
        )
```

### 4.3 Refinement Agent（改良エージェント）

#### 4.3.1 概要

Refinement Agentは、Evaluation Agentからのフィードバックに基づいて議論草案を段階的に改良します。人間の議論作成プロセスにおける「推敲」段階を模倣し、反復的な改良を通じて議論の品質を向上させます。

#### 4.3.2 改良戦略

**構造的改良（Structural Refinement）**

議論の全体的な構造と論理的な流れを改善します。段落の再構成、論点の順序変更、談話マーカーの追加などを実行します。

```python
class StructuralRefinement:
    def __init__(self, llm_service):
        self.llm_service = llm_service
    
    def refine(self, argument: str, feedback: ComprehensiveFeedback) -> RefinementResult:
        if "coherence" in feedback.priority_areas:
            # 一貫性の改善
            argument = self.improve_coherence(argument, feedback)
        
        if "logic" in feedback.priority_areas:
            # 論理構造の改善
            argument = self.improve_logical_structure(argument, feedback)
        
        return RefinementResult(
            refined_argument=argument,
            changes_made=self.track_changes(),
            improvement_areas=feedback.priority_areas
        )
```

**内容的改良（Content Refinement）**

議論の内容面を強化します。証拠の追加、例示の挿入、反対意見への対処の強化などを実行します。

**表現的改良（Expression Refinement）**

議論の表現力と説得力を向上させます。語彙の選択、文体の調整、修辞技法の活用などを実行します。

#### 4.3.3 収束判定

```python
class ConvergenceChecker:
    def __init__(self, threshold=0.1, max_iterations=3):
        self.threshold = threshold
        self.max_iterations = max_iterations
    
    def check_convergence(self, iteration: int, score_history: List[float]) -> bool:
        # 最大反復回数に達した場合
        if iteration >= self.max_iterations:
            return True
        
        # スコア改善が閾値以下の場合
        if len(score_history) >= 2:
            improvement = score_history[-1] - score_history[-2]
            if improvement < self.threshold:
                return True
        
        return False
```

### 4.4 Prompt Manager（プロンプト管理）

#### 4.4.1 概要

Prompt Managerは、システム全体で使用されるプロンプトテンプレートの管理と動的生成を担当します。各エージェントの機能に最適化されたプロンプトを提供し、A/Bテストやバージョン管理機能を提供します。

#### 4.4.2 プロンプトテンプレート構造

```python
class PromptTemplate:
    def __init__(self, template_id: str, version: str, content: str, variables: List[str]):
        self.template_id = template_id
        self.version = version
        self.content = content
        self.variables = variables
        self.metadata = {}
    
    def render(self, **kwargs) -> str:
        return self.content.format(**kwargs)
    
    def validate_variables(self, **kwargs) -> bool:
        return all(var in kwargs for var in self.variables)
```

#### 4.4.3 動的プロンプト生成

```python
class DynamicPromptGenerator:
    def __init__(self, template_manager):
        self.template_manager = template_manager
    
    def generate_contextual_prompt(self, action_type: str, context: Dict) -> str:
        base_template = self.template_manager.get_template(action_type)
        
        # コンテキストに基づくプロンプト調整
        if context.get("difficulty_level") == "high":
            base_template = self.enhance_for_difficulty(base_template)
        
        if context.get("domain_specific"):
            base_template = self.add_domain_knowledge(base_template, context["domain"])
        
        return base_template.render(**context)
```

### 4.5 LLM Service（言語モデルサービス）

#### 4.5.1 概要

LLM Serviceは、OpenAI APIとの連携を管理し、リクエストの最適化、エラーハンドリング、レスポンス解析を担当します。レート制限の管理とコスト最適化も重要な機能です。

#### 4.5.2 API連携管理

```python
class LLMService:
    def __init__(self, api_key: str, model: str = "gpt-4"):
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.rate_limiter = RateLimiter(requests_per_minute=60)
        self.retry_handler = RetryHandler(max_retries=3)
    
    async def generate_text(self, prompt: str, **kwargs) -> LLMResponse:
        await self.rate_limiter.acquire()
        
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                **kwargs
            )
            
            return LLMResponse(
                content=response.choices[0].message.content,
                usage=response.usage,
                model=response.model,
                finish_reason=response.choices[0].finish_reason
            )
        
        except Exception as e:
            return await self.retry_handler.handle_error(e, self.generate_text, prompt, **kwargs)
```

#### 4.5.3 コスト管理

```python
class CostManager:
    def __init__(self, budget_limit: float):
        self.budget_limit = budget_limit
        self.current_usage = 0.0
        self.usage_history = []
    
    def track_usage(self, response: LLMResponse):
        cost = self.calculate_cost(response.usage)
        self.current_usage += cost
        self.usage_history.append({
            "timestamp": datetime.now(),
            "cost": cost,
            "tokens": response.usage.total_tokens
        })
    
    def check_budget(self) -> bool:
        return self.current_usage < self.budget_limit
```


## 5. API設計

### 5.1 RESTful API仕様

#### 5.1.1 基本情報

- **ベースURL**: `https://api.americano.ai/v1`
- **認証方式**: Bearer Token (JWT)
- **データ形式**: JSON
- **文字エンコーディング**: UTF-8
- **レート制限**: 60 requests/minute per user

#### 5.1.2 認証エンドポイント

**POST /auth/login**
```json
{
  "description": "ユーザー認証",
  "request": {
    "email": "user@example.com",
    "password": "password123"
  },
  "response": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "expires_in": 3600,
    "user_id": "user_12345"
  }
}
```

**POST /auth/refresh**
```json
{
  "description": "トークン更新",
  "request": {
    "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
  },
  "response": {
    "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
    "expires_in": 3600
  }
}
```

#### 5.1.3 議論生成エンドポイント

**POST /arguments/generate**
```json
{
  "description": "反駁論生成",
  "request": {
    "proposition": "People shouldn't change gender",
    "options": {
      "num_claim_candidates": 5,
      "max_refinement_iterations": 3,
      "evaluation_enabled": true,
      "language": "en"
    }
  },
  "response": {
    "argument_id": "arg_67890",
    "status": "completed",
    "result": {
      "final_argument": "Individuals should not be prohibited from changing their gender...",
      "components": {
        "claim": "Individuals should not be prohibited from changing their gender",
        "reasoning": "Denying someone the right to undergo a gender transition...",
        "concession": "While it is true that mandatory voting can ensure...",
        "synthesis": "The fact that voting isn't mandatory is not a good thing..."
      },
      "evaluation": {
        "overall_score": 4.2,
        "relevance": 4.5,
        "logic": 4.0,
        "coherence": 4.1,
        "persuasion": 4.2
      },
      "metadata": {
        "generation_time": 28.5,
        "refinement_iterations": 2,
        "total_tokens": 1247
      }
    }
  }
}
```

**GET /arguments/{argument_id}**
```json
{
  "description": "議論取得",
  "response": {
    "argument_id": "arg_67890",
    "proposition": "People shouldn't change gender",
    "status": "completed",
    "created_at": "2025-08-21T08:30:00Z",
    "completed_at": "2025-08-21T08:30:28Z",
    "result": {
      "final_argument": "...",
      "components": {...},
      "evaluation": {...},
      "metadata": {...}
    }
  }
}
```

#### 5.1.4 評価エンドポイント

**POST /arguments/{argument_id}/evaluate**
```json
{
  "description": "議論評価",
  "request": {
    "evaluation_aspects": ["relevance", "logic", "coherence", "persuasion"],
    "custom_criteria": {
      "domain_specific": true,
      "target_audience": "academic"
    }
  },
  "response": {
    "evaluation_id": "eval_11111",
    "scores": {
      "relevance": 4.5,
      "logic": 4.0,
      "coherence": 4.1,
      "persuasion": 4.2,
      "overall": 4.2
    },
    "feedback": {
      "strengths": ["Strong logical structure", "Relevant examples"],
      "weaknesses": ["Could improve emotional appeal"],
      "suggestions": ["Add more concrete examples", "Strengthen conclusion"]
    }
  }
}
```

#### 5.1.5 管理エンドポイント

**GET /admin/statistics**
```json
{
  "description": "システム統計情報",
  "response": {
    "total_arguments_generated": 15420,
    "average_generation_time": 25.3,
    "average_quality_score": 4.1,
    "success_rate": 0.987,
    "daily_usage": {
      "2025-08-21": 234,
      "2025-08-20": 198,
      "2025-08-19": 267
    }
  }
}
```

### 5.2 WebSocket API

#### 5.2.1 リアルタイム生成

**接続**: `wss://api.americano.ai/v1/ws/generate`

```json
{
  "description": "リアルタイム議論生成",
  "client_message": {
    "type": "generate_argument",
    "data": {
      "proposition": "People shouldn't change gender",
      "options": {...}
    }
  },
  "server_messages": [
    {
      "type": "status_update",
      "data": {
        "stage": "claim_generation",
        "progress": 25,
        "message": "Generating claim candidates..."
      }
    },
    {
      "type": "component_generated",
      "data": {
        "component_type": "claim",
        "content": "Individuals should not be prohibited...",
        "confidence": 0.85
      }
    },
    {
      "type": "generation_complete",
      "data": {
        "argument_id": "arg_67890",
        "final_argument": "...",
        "evaluation": {...}
      }
    }
  ]
}
```

## 6. データモデル

### 6.1 エンティティ関係図

```
┌─────────────┐    ┌─────────────┐    ┌─────────────┐
│    User     │    │ Argument    │    │ Evaluation  │
├─────────────┤    ├─────────────┤    ├─────────────┤
│ user_id     │───▶│ argument_id │───▶│evaluation_id│
│ email       │    │ user_id     │    │ argument_id │
│ password    │    │ proposition │    │ scores      │
│ role        │    │ components  │    │ feedback    │
│ created_at  │    │ final_arg   │    │ created_at  │
└─────────────┘    │ status      │    └─────────────┘
                   │ metadata    │
                   │ created_at  │    ┌─────────────┐
                   └─────────────┘    │ Refinement  │
                                      ├─────────────┤
                                      │refinement_id│
                                      │ argument_id │
                                      │ iteration   │
                                      │ changes     │
                                      │ scores      │
                                      │ created_at  │
                                      └─────────────┘
```

### 6.2 データベーススキーマ

#### 6.2.1 Users テーブル

```sql
CREATE TABLE users (
    user_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) DEFAULT 'user',
    first_name VARCHAR(100),
    last_name VARCHAR(100),
    organization VARCHAR(255),
    api_key_hash VARCHAR(255),
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    last_login TIMESTAMP
);

CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_api_key ON users(api_key_hash);
```

#### 6.2.2 Arguments テーブル

```sql
CREATE TABLE arguments (
    argument_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID REFERENCES users(user_id),
    proposition TEXT NOT NULL,
    components JSONB NOT NULL,
    final_argument TEXT,
    status VARCHAR(50) DEFAULT 'pending',
    generation_options JSONB,
    metadata JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    error_message TEXT
);

CREATE INDEX idx_arguments_user_id ON arguments(user_id);
CREATE INDEX idx_arguments_status ON arguments(status);
CREATE INDEX idx_arguments_created_at ON arguments(created_at);
CREATE INDEX idx_arguments_components_gin ON arguments USING gin(components);
```

#### 6.2.3 Evaluations テーブル

```sql
CREATE TABLE evaluations (
    evaluation_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    argument_id UUID REFERENCES arguments(argument_id),
    evaluator_type VARCHAR(50) NOT NULL, -- 'automatic' or 'human'
    evaluator_id VARCHAR(255),
    scores JSONB NOT NULL,
    feedback JSONB,
    evaluation_criteria JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_evaluations_argument_id ON evaluations(argument_id);
CREATE INDEX idx_evaluations_type ON evaluations(evaluator_type);
CREATE INDEX idx_evaluations_scores_gin ON evaluations USING gin(scores);
```

#### 6.2.4 Refinements テーブル

```sql
CREATE TABLE refinements (
    refinement_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    argument_id UUID REFERENCES arguments(argument_id),
    iteration_number INTEGER NOT NULL,
    previous_version TEXT,
    refined_version TEXT NOT NULL,
    changes_made JSONB,
    improvement_scores JSONB,
    feedback_used JSONB,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_refinements_argument_id ON refinements(argument_id);
CREATE INDEX idx_refinements_iteration ON refinements(iteration_number);
```

### 6.3 データ型定義

#### 6.3.1 ArgumentComponents

```python
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

class ArgumentComponents(BaseModel):
    claim: str = Field(..., description="Main claim refuting the proposition")
    reasoning: str = Field(..., description="Detailed logical reasoning supporting the claim")
    concession: str = Field(..., description="Acknowledgment of potential counterarguments")
    synthesis: str = Field(..., description="Final integrated argument")
    
    claim_candidates: Optional[List[str]] = Field(None, description="Alternative claim candidates")
    reasoning_iterations: Optional[List[str]] = Field(None, description="Reasoning refinement history")
    nli_scores: Optional[Dict[str, float]] = Field(None, description="Natural Language Inference scores")

class ArgumentMetadata(BaseModel):
    generation_time: float = Field(..., description="Total generation time in seconds")
    total_tokens: int = Field(..., description="Total tokens used")
    model_version: str = Field(..., description="LLM model version used")
    refinement_iterations: int = Field(0, description="Number of refinement iterations")
    cost_estimate: Optional[float] = Field(None, description="Estimated cost in USD")
```

#### 6.3.2 EvaluationScores

```python
class EvaluationScores(BaseModel):
    relevance: float = Field(..., ge=1.0, le=5.0, description="Relevance to proposition")
    logic: float = Field(..., ge=1.0, le=5.0, description="Logical consistency")
    coherence: float = Field(..., ge=1.0, le=5.0, description="Internal coherence")
    persuasion: float = Field(..., ge=1.0, le=5.0, description="Persuasive power")
    overall: float = Field(..., ge=1.0, le=5.0, description="Overall quality score")
    
    confidence_intervals: Optional[Dict[str, List[float]]] = Field(None, description="95% confidence intervals")

class EvaluationFeedback(BaseModel):
    strengths: List[str] = Field(default_factory=list, description="Identified strengths")
    weaknesses: List[str] = Field(default_factory=list, description="Identified weaknesses")
    suggestions: List[str] = Field(default_factory=list, description="Improvement suggestions")
    priority_areas: List[str] = Field(default_factory=list, description="Priority improvement areas")
    detailed_comments: Optional[Dict[str, str]] = Field(None, description="Detailed aspect-specific comments")
```

#### 6.3.3 RefinementChanges

```python
class RefinementChanges(BaseModel):
    structural_changes: List[str] = Field(default_factory=list, description="Structural modifications")
    content_additions: List[str] = Field(default_factory=list, description="Added content")
    content_removals: List[str] = Field(default_factory=list, description="Removed content")
    style_improvements: List[str] = Field(default_factory=list, description="Style enhancements")
    
    change_rationale: Dict[str, str] = Field(default_factory=dict, description="Rationale for each change")
    impact_assessment: Dict[str, float] = Field(default_factory=dict, description="Expected impact of changes")
```

### 6.4 キャッシュ戦略

#### 6.4.1 Redis キャッシュ構造

```python
class CacheManager:
    def __init__(self, redis_client):
        self.redis = redis_client
        self.ttl_configs = {
            "user_sessions": 3600,  # 1 hour
            "argument_drafts": 1800,  # 30 minutes
            "evaluation_results": 86400,  # 24 hours
            "prompt_templates": 3600,  # 1 hour
            "model_responses": 300  # 5 minutes
        }
    
    def cache_argument_draft(self, argument_id: str, draft: str):
        key = f"draft:{argument_id}"
        self.redis.setex(key, self.ttl_configs["argument_drafts"], draft)
    
    def get_cached_evaluation(self, argument_hash: str) -> Optional[EvaluationScores]:
        key = f"eval:{argument_hash}"
        cached_result = self.redis.get(key)
        if cached_result:
            return EvaluationScores.parse_raw(cached_result)
        return None
```

#### 6.4.2 分散キャッシュ一貫性

```python
class DistributedCacheManager:
    def __init__(self, redis_cluster):
        self.redis_cluster = redis_cluster
        self.cache_invalidation_queue = "cache_invalidation"
    
    def invalidate_related_caches(self, argument_id: str):
        # 関連するキャッシュキーを特定
        related_keys = [
            f"draft:{argument_id}",
            f"eval:{argument_id}:*",
            f"refinement:{argument_id}:*"
        ]
        
        # 無効化メッセージをキューに送信
        for key_pattern in related_keys:
            self.redis_cluster.lpush(
                self.cache_invalidation_queue,
                json.dumps({"pattern": key_pattern, "timestamp": time.time()})
            )
```

