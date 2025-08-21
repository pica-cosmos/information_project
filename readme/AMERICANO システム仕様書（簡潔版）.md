# AMERICANO システム仕様書（簡潔版）
## 議論生成のための談話駆動分解とエージェント相互作用フレームワーク

**作成者**: Manus AI  
**作成日**: 2025年8月21日  
**バージョン**: 1.0  

---

## 目次

1. [概要](#概要)
2. [システム構成](#システム構成)
3. [ファイル構成](#ファイル構成)
4. [コンポーネント仕様](#コンポーネント仕様)
5. [プロンプト設計](#プロンプト設計)
6. [実装ガイドライン](#実装ガイドライン)
7. [使用方法](#使用方法)

---

## 1. 概要

### 1.1 システム目標

AMERICANOは、与えられた命題に対する説得力のある反駁論を自動生成するシステムです。議論理論に基づく談話構造を利用し、以下の4つの順次アクションで議論を生成します：

1. **Claim Generation**: 命題に反駁する主張を生成
2. **Reasoning Generation**: 主張を支持する論理的推論を生成  
3. **Concession Generation**: 元命題への譲歩・認識を生成
4. **Argument Generation**: 各コンポーネントを統合して最終議論を生成

### 1.2 技術的特徴

- **談話駆動分解**: 議論を構造化されたコンポーネントに分解
- **ゼロショットプロンプティング**: モデル訓練不要
- **シンプルな構成**: Pythonスクリプトとテキストファイルのみ
- **OpenAI API連携**: GPT-4等の大規模言語モデルを活用

---

## 2. システム構成

### 2.1 アーキテクチャ概要

```
Input Proposition
       ↓
┌─────────────────┐
│ Generation      │
│ Agent           │
├─────────────────┤
│ 1. Claim Gen    │
│ 2. Reasoning Gen│
│ 3. Concession   │
│ 4. Argument Gen │
└─────────────────┘
       ↓
Final Counterargument
```

### 2.2 主要コンポーネント

- **ArgumentGenerator**: メインの議論生成クラス
- **PromptManager**: プロンプトテンプレート管理
- **LLMService**: OpenAI API連携
- **ArgumentComponents**: 議論コンポーネントのデータ構造

---

## 3. ファイル構成

```
americano/
├── main.py                 # メインエントリーポイント
├── argument_generator.py   # 議論生成の中核ロジック
├── llm_service.py         # OpenAI API連携
├── prompt_manager.py      # プロンプト管理
├── data_models.py         # データ構造定義
├── config.py              # 設定管理
├── requirements.txt       # 依存関係
├── prompts/               # プロンプトテンプレート
│   ├── claim_generation.txt
│   ├── claim_ranking.txt
│   ├── reasoning_generation.txt
│   ├── concession_generation.txt
│   └── argument_generation.txt
├── examples/              # 使用例
│   ├── sample_input.txt
│   └── sample_output.txt
└── README.md              # 使用方法
```

---

## 4. コンポーネント仕様

### 4.1 ArgumentGenerator クラス

```python
class ArgumentGenerator:
    def __init__(self, llm_service, prompt_manager):
        self.llm_service = llm_service
        self.prompt_manager = prompt_manager
        self.num_claim_candidates = 5
        self.num_ranking_votes = 3
    
    def generate_counterargument(self, proposition: str) -> ArgumentResult:
        """メインの議論生成メソッド"""
        # 1. 主張生成
        claim = self.generate_claim(proposition)
        
        # 2. 推論生成
        reasoning = self.generate_reasoning(proposition, claim)
        
        # 3. 譲歩生成
        concession = self.generate_concession(proposition, claim, reasoning)
        
        # 4. 最終議論生成
        final_argument = self.generate_final_argument(
            proposition, claim, reasoning, concession
        )
        
        return ArgumentResult(
            claim=claim,
            reasoning=reasoning,
            concession=concession,
            final_argument=final_argument
        )
```

### 4.2 主要メソッド仕様

#### 4.2.1 generate_claim()

```python
def generate_claim(self, proposition: str) -> str:
    """
    複数の主張候補を生成し、ランキングにより最適な主張を選択
    
    Args:
        proposition: 入力命題
        
    Returns:
        選択された最適な主張
    """
    # 複数候補生成
    candidates = []
    for i in range(self.num_claim_candidates):
        prompt = self.prompt_manager.get_claim_generation_prompt(proposition)
        candidate = self.llm_service.generate(prompt)
        candidates.append(candidate)
    
    # ランキングによる選択
    best_claim = self.rank_and_select_claims(proposition, candidates)
    return best_claim
```

#### 4.2.2 generate_reasoning()

```python
def generate_reasoning(self, proposition: str, claim: str) -> str:
    """
    主張を支持する詳細な論理的推論を生成
    
    Args:
        proposition: 入力命題
        claim: 生成された主張
        
    Returns:
        論理的推論
    """
    prompt = self.prompt_manager.get_reasoning_generation_prompt(
        proposition, claim
    )
    reasoning = self.llm_service.generate(prompt)
    return reasoning
```

#### 4.2.3 generate_concession()

```python
def generate_concession(self, proposition: str, claim: str, reasoning: str) -> str:
    """
    元命題への譲歩・認識を生成
    
    Args:
        proposition: 入力命題
        claim: 生成された主張
        reasoning: 生成された推論
        
    Returns:
        譲歩・認識
    """
    prompt = self.prompt_manager.get_concession_generation_prompt(
        proposition, claim, reasoning
    )
    concession = self.llm_service.generate(prompt)
    return concession
```

### 4.3 LLMService クラス

```python
class LLMService:
    def __init__(self, api_key: str, model: str = "gpt-4"):
        self.client = OpenAI(api_key=api_key)
        self.model = model
        self.default_params = {
            "temperature": 0.7,
            "max_tokens": 512,
            "top_p": 1.0
        }
    
    def generate(self, prompt: str, **kwargs) -> str:
        """
        LLMを使用してテキストを生成
        
        Args:
            prompt: 入力プロンプト
            **kwargs: 追加パラメータ
            
        Returns:
            生成されたテキスト
        """
        params = {**self.default_params, **kwargs}
        
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            **params
        )
        
        return response.choices[0].message.content.strip()
```

### 4.4 PromptManager クラス

```python
class PromptManager:
    def __init__(self, prompts_dir: str = "prompts"):
        self.prompts_dir = prompts_dir
        self.templates = self.load_templates()
    
    def load_templates(self) -> Dict[str, str]:
        """プロンプトテンプレートをファイルから読み込み"""
        templates = {}
        template_files = [
            "claim_generation.txt",
            "claim_ranking.txt", 
            "reasoning_generation.txt",
            "concession_generation.txt",
            "argument_generation.txt"
        ]
        
        for file_name in template_files:
            file_path = os.path.join(self.prompts_dir, file_name)
            with open(file_path, 'r', encoding='utf-8') as f:
                template_name = file_name.replace('.txt', '')
                templates[template_name] = f.read()
        
        return templates
    
    def get_claim_generation_prompt(self, proposition: str) -> str:
        """主張生成用プロンプトを生成"""
        template = self.templates["claim_generation"]
        return template.format(proposition=proposition)
```

### 4.5 データモデル

```python
from dataclasses import dataclass
from typing import List, Optional

@dataclass
class ArgumentComponents:
    claim: str
    reasoning: str
    concession: str
    final_argument: str

@dataclass
class ArgumentResult:
    proposition: str
    components: ArgumentComponents
    generation_time: float
    metadata: Optional[dict] = None

@dataclass
class GenerationConfig:
    num_claim_candidates: int = 5
    num_ranking_votes: int = 3
    temperature: float = 0.7
    max_tokens: int = 512
    model: str = "gpt-4"
```

---

## 5. プロンプト設計

### 5.1 主張生成プロンプト (claim_generation.txt)

```
Background: Given a proposition: {proposition}
We want to generate a counterargument to refute the proposition.

Task: Generate a short claim to refute the proposition: {proposition}

Requirements:
- The claim should directly oppose the given proposition
- Keep it concise and clear (1-2 sentences)
- Focus on the main point of disagreement
- Ensure the claim is arguable and can be supported with reasoning

Claim:
```

### 5.2 主張ランキングプロンプト (claim_ranking.txt)

```
Task: Given a proposition and several claims which try to refute the proposition, please select the best claim that can be used to generate a counterargument against the proposition.

Proposition: {proposition}

Claims:
{claims}

Please select the best claim based on:
1. Relevance to the proposition
2. Potential for strong argumentation
3. Clarity and directness
4. Logical soundness

Best claim:
```

### 5.3 推論生成プロンプト (reasoning_generation.txt)

```
Background: Given a proposition: {proposition}
We want to generate a counterargument to refute the proposition.

Now you are given a claim of the counterargument, please generate a detailed reasoning with coherent logic flow to support the claim.

Claim: {claim}

Requirements:
- Provide logical, coherent reasoning
- Include evidence or examples where appropriate
- Ensure the reasoning directly supports the claim
- Maintain clear logical flow
- Be persuasive and well-structured

Reasoning:
```

### 5.4 譲歩生成プロンプト (concession_generation.txt)

```
Background: Given a proposition: {proposition}
We want to generate a counterargument to refute the proposition.

Given a claim and a reasoning of the counterargument, we want to generate a short and brief concession to deal with potential dissenters and predict problems that might weaken the claim and reasoning.

Claim: {claim}
Reasoning: {reasoning}

Requirements:
- Acknowledge potential counterarguments or limitations
- Show understanding of opposing viewpoints
- Maintain the strength of your main argument
- Be brief and focused
- Demonstrate balanced thinking

Concession:
```

### 5.5 最終議論生成プロンプト (argument_generation.txt)

```
Background: Given a proposition: {proposition}
We want to generate a counterargument to refute the proposition.

Please organize the following components into a coherent, persuasive counterargument:

Claim: {claim}
Reasoning: {reasoning}
Concession: {concession}

Requirements:
- Create a well-structured, flowing argument
- Integrate all components naturally
- Maintain logical coherence throughout
- Ensure persuasive impact
- Use appropriate discourse markers
- Keep the argument focused and clear

Final Counterargument:
```

---

## 6. 実装ガイドライン

### 6.1 環境設定

**requirements.txt**
```
openai>=1.0.0
python-dotenv>=1.0.0
dataclasses-json>=0.6.0
```

**config.py**
```python
import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
    DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "gpt-4")
    PROMPTS_DIR = os.getenv("PROMPTS_DIR", "prompts")
    
    # Generation parameters
    NUM_CLAIM_CANDIDATES = int(os.getenv("NUM_CLAIM_CANDIDATES", "5"))
    NUM_RANKING_VOTES = int(os.getenv("NUM_RANKING_VOTES", "3"))
    TEMPERATURE = float(os.getenv("TEMPERATURE", "0.7"))
    MAX_TOKENS = int(os.getenv("MAX_TOKENS", "512"))
```

### 6.2 エラーハンドリング

```python
class AmericanoException(Exception):
    """Base exception for Americano system"""
    pass

class LLMServiceException(AmericanoException):
    """Exception for LLM service errors"""
    pass

class PromptManagerException(AmericanoException):
    """Exception for prompt management errors"""
    pass

def handle_llm_error(func):
    """Decorator for LLM error handling"""
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            raise LLMServiceException(f"LLM service error: {str(e)}")
    return wrapper
```

### 6.3 ログ設定

```python
import logging

def setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('americano.log'),
            logging.StreamHandler()
        ]
    )
    
    return logging.getLogger('americano')
```

---

## 7. 使用方法

### 7.1 基本的な使用例

**main.py**
```python
from argument_generator import ArgumentGenerator
from llm_service import LLMService
from prompt_manager import PromptManager
from config import Config
import time

def main():
    # 初期化
    llm_service = LLMService(Config.OPENAI_API_KEY, Config.DEFAULT_MODEL)
    prompt_manager = PromptManager(Config.PROMPTS_DIR)
    generator = ArgumentGenerator(llm_service, prompt_manager)
    
    # 議論生成
    proposition = "People shouldn't change gender"
    
    print(f"Generating counterargument for: {proposition}")
    start_time = time.time()
    
    result = generator.generate_counterargument(proposition)
    
    generation_time = time.time() - start_time
    
    # 結果表示
    print(f"\n=== Generated Counterargument ===")
    print(f"Proposition: {proposition}")
    print(f"\nClaim: {result.components.claim}")
    print(f"\nReasoning: {result.components.reasoning}")
    print(f"\nConcession: {result.components.concession}")
    print(f"\nFinal Argument: {result.components.final_argument}")
    print(f"\nGeneration Time: {generation_time:.2f} seconds")

if __name__ == "__main__":
    main()
```

### 7.2 コマンドライン使用

```bash
# 環境変数設定
export OPENAI_API_KEY="your-api-key-here"

# 実行
python main.py

# または引数で命題を指定
python main.py --proposition "Voting should be mandatory"
```

### 7.3 設定ファイル (.env)

```
OPENAI_API_KEY=your-api-key-here
DEFAULT_MODEL=gpt-4
PROMPTS_DIR=prompts
NUM_CLAIM_CANDIDATES=5
NUM_RANKING_VOTES=3
TEMPERATURE=0.7
MAX_TOKENS=512
```

### 7.4 出力例

```
=== Generated Counterargument ===
Proposition: People shouldn't change gender

Claim: Individuals should not be prohibited from changing their gender, as it is a personal choice that ought to be respected and constitutes a fundamental aspect of one's identity.

Reasoning: Denying someone the right to undergo a gender transition infringes upon their basic human rights, as it disregards their autonomy and deprives them of their freedom to make decisions about their own body and identity. Research has demonstrated that the positive effects of gender transition have significantly increased in recent years, due to advancements in surgical techniques and enhanced social support.

Concession: Although some may argue that changing one's gender is an act of rebellion and contravenes traditional values and norms, this argument does not negate the essential right of individuals to determine how they express themselves and live their lives as they deem fit.

Final Argument: The assertion that people shouldn't change gender fails to recognize the fundamental human right to self-determination and personal autonomy. Individuals should not be prohibited from changing their gender, as it represents a deeply personal choice that ought to be respected and constitutes a fundamental aspect of one's identity. Denying someone the right to undergo a gender transition infringes upon their basic human rights, disregarding their autonomy and depriving them of their freedom to make decisions about their own body and identity. Research has consistently demonstrated that the positive effects of gender transition have significantly increased in recent years, due to advancements in surgical techniques and enhanced social support systems. While some may argue that changing one's gender contravenes traditional values and norms, this perspective does not negate the essential right of individuals to determine how they express themselves and live their lives as they deem fit. This is a fundamental human right that must be acknowledged and protected in any progressive society.

Generation Time: 28.45 seconds
```

---

## 参考文献

[1] Hu, Z., Chan, H. P., & Yin, Y. (2024). AMERICANO: Argument Generation with Discourse-driven Decomposition and Agent Interaction. In Proceedings of the International Conference on Natural Language Generation (INLG).

[2] GitHub Repository: https://github.com/Derekkk/LLM4ArgGen

