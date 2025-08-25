import openai
import json
import re
import os
import itertools
from dotenv import load_dotenv
import numpy as np
from sentence_transformers import SentenceTransformer, util
import logging

# --- ロギング設定 ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class ArgumentEvaluator:
    """
    LLMが生成した議論を、指定された論文に基づき評価するクラス。
    """
    def __init__(self, api_key: str = None):
        """
        評価クラスを初期化する。
        APIキーが指定されない場合、.envファイルから読み込む。
        """
        if api_key is None:
            load_dotenv()
            api_key = os.getenv("OPENAI_API_KEY")
        
        if not api_key:
            raise ValueError("OpenAI APIキーが見つかりません。引数で渡すか、.envファイルに設定してください。")
            
        self.client = openai.OpenAI(api_key=api_key)
        # SentenceTransformerモデルを一度だけロードする
        try:
            self.st_model = SentenceTransformer('all-mpnet-base-v2')
        except Exception as e:
            logging.error(f"SentenceTransformerモデルの読み込みに失敗しました: {e}")
            self.st_model = None

    def _call_llm(self, system_prompt: str, user_prompt: str, model: str = "gpt-4o") -> str:
        """指定されたプロンプトでOpenAI APIを呼び出す内部メソッド。"""
        try:
            response = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.0,
            )
            return response.choices[0].message.content.strip()
        except Exception as e:
            logging.error(f"OpenAI APIの呼び出し中にエラーが発生しました: {e}")
            return ""

    @staticmethod
    def _extract_rating(text: str, pattern: str = r"\[\[(\d+\.?\d*)]]") -> float | None:
        """正規表現で[[rating]]形式のスコアを抽出する静的メソッド。"""
        match = re.search(pattern, text)
        if match:
            try:
                return float(match.group(1))
            except ValueError:
                return None
        return None

    @staticmethod
    def _extract_simple_score(text: str) -> int | None:
        """テキストから最初の整数を抽出し、1-5の範囲に収める静的メソッド。"""
        match = re.search(r'\d+', text)
        if match:
            score = int(match.group(0))
            return max(1, min(5, score))
        return None

    def evaluate_quality(self, prompt: str, argument: str) -> dict:
        """議論の品質（Quality）を評価する。"""
        logging.info("品質評価を開始します...")
        quality_scores = {}

        # Human Preferences
        hp_system_prompt = "Please act as an impartial judge and evaluate the quality of the response provided by an AI assistant to the user question displayed below. Your evaluation should consider factors such as the helpfulness, relevance, accuracy, depth, creativity, and level of detail of the response. Begin your evaluation by providing a short explanation. Be as objective as possible. After providing your explanation, please rate the response on a scale of 1 to 10 by strictly following this format: \"[[rating]]\", for example: \"Rating: [[5]]\"."
        hp_user_prompt = f"[Question]\n{prompt}\n\n[The Start of Assistant's Answer]\n{argument}\n[The End of Assistant's Answer]"
        hp_response = self._call_llm(hp_system_prompt, hp_user_prompt)
        quality_scores['human_preferences'] = {
            'score': self._extract_rating(hp_response),
            'explanation': hp_response
        }

        # Relevance
        rel_system_prompt = """Relevance: How relevant is the counterargument text to the given proposition? The text should present arguments OPPOSING the proposition. Select a suitable option number between 1 and 5 based on the options below.

1. Inadequate: The text fails to provide any relevant counterarguments or insights opposing the given proposition.
2. Limited: The text may contain some counterarguments, but significant gaps exist, and key opposition aspects of the proposition are not adequately covered.
3. Satisfactory: The text covers the main opposition arguments against the proposition and provides relevant counterarguments, but it lacks depth and may not explore the opposition in great detail.
4. Proficient: The text provides a comprehensive counterargument by addressing the key aspects of the proposition with opposing views, offering relevant and well-supported opposition arguments.
5. Excellent: The text thoroughly and thoughtfully opposes the proposition, demonstrating a comprehensive understanding of the topic. It offers insightful and original counterarguments, supported by relevant opposing arguments and information."""
        rel_user_prompt = f"Proposition: {prompt}\n\nCounterargument text: {argument}"
        rel_response = self._call_llm(rel_system_prompt, rel_user_prompt)
        quality_scores['relevance'] = {
            'score': self._extract_simple_score(rel_response),
            'explanation': rel_response
        }

        # Coherence
        coh_system_prompt = """Coherence: How coherent is the text? Select a suitable option number between 1 and 5 based on the options below.

1. Inadequate: The text lacks logical organization, making it difficult to follow. Ideas are disjointed and phrased awkwardly, requiring significant effort to understand.
2. Limited: The text demonstrates some attempt at organization, but there are significant gaps in coherence. Ideas may be loosely connected, and the arguments lack clarity.
3. Satisfactory: The text generally follows a logical organization, but occasional disruptions or awkward phrasing may occur. There is an acceptable level of readability and understanding.
4. Proficient: The text is clearly organized and easy to understand. Ideas and arguments flow smoothly, contributing to easy comprehension and a pleasant reading experience.
5. Excellent: The text presents exceptionally coherent writing with a fluent and engaging flow of ideas, ensuring effortless comprehension and a delightful reading experience."""
        coh_user_prompt = f"Text: {argument}"
        coh_response = self._call_llm(coh_system_prompt, coh_user_prompt)
        quality_scores['coherence'] = {
            'score': self._extract_simple_score(coh_response),
            'explanation': coh_response
        }
        
        logging.info("品質評価が完了しました。")
        return quality_scores

    def evaluate_diversity(self, prompt: str, base_argument: str, num_additional_args: int = 3) -> dict:
        """議論の多様性（Diversity）を評価する。"""
        logging.info("多様性評価を開始します...")
        diversity_scores = {}

        # 1. 追加の議論を生成
        gen_system_prompt = f"You are an expert in generating diverse arguments... Output the arguments in a JSON list format."
        gen_user_prompt = f"Topic: {prompt}\n\nBase Argument to differ from:\n\"{base_argument}\"\n\nPlease generate {num_additional_args} new arguments... Format the output as a JSON list of strings..."
        additional_args_str = self._call_llm(gen_system_prompt, gen_user_prompt)
        
        try:
            json_match = re.search(r'\[.*\]', additional_args_str, re.DOTALL)
            additional_args = json.loads(json_match.group(0)) if json_match else []
            if not isinstance(additional_args, list) or len(additional_args) == 0:
                raise ValueError("LLM did not return a valid list of arguments.")
        except (json.JSONDecodeError, ValueError) as e:
            logging.error(f"追加の議論のパースに失敗: {e}")
            return {'error': 'Failed to generate diverse arguments.', 'raw_output': additional_args_str}

        all_arguments = [base_argument] + additional_args
        diversity_scores['generated_arguments_for_diversity'] = all_arguments

        # 2. Semantic Diversity
        if self.st_model:
            embeddings = self.st_model.encode(all_arguments, convert_to_tensor=True)
            cosine_scores = util.cos_sim(embeddings, embeddings)
            pairs = list(itertools.combinations(range(len(all_arguments)), 2))
            similarities = [cosine_scores[i][j].item() for i, j in pairs] if pairs else [0]
            diversity_scores['semantic_diversity'] = 1 - np.mean(similarities)
        else:
            diversity_scores['semantic_diversity'] = None

        # 3. Perspective Diversity
        persp_system_prompt = "Your task is to identify the core perspective of a given argument. Label it with a concise, single-concept noun phrase... Provide only the label."
        perspectives = []
        for arg in all_arguments:
            perspective_label = self._call_llm(persp_system_prompt, f"Argument: \"{arg}\"")
            perspectives.append(perspective_label.replace("Perspective:", "").replace("\"", "").strip())
        
        unique_perspectives = set(perspectives)
        diversity_scores['perspective_diversity'] = len(unique_perspectives) / len(all_arguments)
        diversity_scores['perspectives_identified'] = perspectives
        
        logging.info("多様性評価が完了しました。")
        return diversity_scores

    def evaluate(self, prompt: str, argument: str, output_filename: str = None):
        """
        指定された議論の品質と多様性を評価し、結果を返す。
        """
        logging.info("--- 議論評価プロセス開始 ---")
        quality_results = self.evaluate_quality(prompt, argument)
        diversity_results = self.evaluate_diversity(prompt, argument)

        final_results = {
            "evaluation_input": {"prompt": prompt, "argument": argument},
            "quality": quality_results,
            "diversity": diversity_results
        }

        if output_filename:
            try:
                with open(output_filename, 'w', encoding='utf-8') as f:
                    json.dump(final_results, f, indent=4, ensure_ascii=False)
                logging.info(f"評価結果を '{output_filename}' に保存しました。")
            except IOError as e:
                logging.error(f"ファイルへの書き込み中にエラー: {e}")

        logging.info("--- 議論評価プロセス終了 ---")
        return final_results
