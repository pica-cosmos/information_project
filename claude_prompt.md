### 達成したい機能
- コマンドラインで、議論のテーマが主張の形式で与えられる（例：～という政策を導入すべきである）
- それぞれ異なるペルソナを持つ 5体のAI Agentが、、主張に対する反論レポート（各1000字程度）を生成する。

### それぞれの機能の達成方法
- 前提：C:\WorkSpace\AI_mediator\AMERICANO\argument_generator.py をベースにしたい。一方で「何人生成するのか？」などはカスタマイズできるようにしたいので、「一体の主張を生成する」部分を一つのクラスにして、「ペルソナ生成・選定」「5回、それぞれのペルソナごとに主張を生成する」事などは、別のクラスに分割した方が拡張性が高い。
- ペルソナの生成＆5個に選定：C:\WorkSpace\LLM4ArgGen\debate2write_arg_gen.py における generate_one メソッドでの STEP1 が殆ど活用できる。generate_one メソッドでは、ペルソナ生成・選定時に「ペルソナの主張・なぜそのペルソナを選んだのか？」も併せて生成するが、それは C:\WorkSpace\AI_mediator\AMERICANO\argument_generator.py における、_generate_and_select_claim と全く同じ機能である。そのためこの機能は、debate2write_arg_gen.py を多少改変しながら実装すること。
- 反論レポート（1000字程度）の生成：C:\WorkSpace\AI_mediator\AMERICANO\argument_generator.py のフレームワークを使う。_generate_and_select_claim の部分のみ上記のように変更して、その他の部分は現状維持で行く。
- 反論レポートの出力先：各ペルソナごとに整理して、一つのJSONファイルに纏める。

### その他
- プロンプトの形式などは、 C:\WorkSpace\LLM4ArgGen プロジェクトに合わせるように（例：{input_proposition}##input_propositionの埋め込み）
    - このようにシンプルな形式が望ましい：input_prompt = self.critic_persona_creation_prompt.replace("##input_proposition", proposition) 

- メソッドの仕様など、C:\WorkSpace\LLM4ArgGen との互換性がなるべくあると良いが、無理に互換性を高める必要はない。