import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import logging
from typing import List, Dict, Any

# --- ロギング設定 ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class ConsensusEvaluator:
    """
    複数の個人意見と一つの総意意見から、中心性(Centrality)と
    少数意見の反映度(Fairness)を計算するクラス。
    """

    def __init__(self, model_name: str = 'paraphrase-multilingual-MiniLM-L12-v2'):
        """
        クラスを初期化し、テキスト埋め込みモデルをロードする。

        Args:
            model_name (str): 使用するSentenceTransformerのモデル名。
        """
        try:
            logging.info(f"'{model_name}' モデルを読み込んでいます...")
            self.model = SentenceTransformer(model_name)
            logging.info("モデルの読み込みが完了しました。")
        except Exception as e:
            logging.error(f"モデルの読み込み中にエラーが発生しました: {e}")
            raise

    def evaluate(self, consensus_argument: str, *individual_arguments: str) -> Dict[str, Any]:
        """
        中心性と公平性を計算するメインのメソッド。

        Args:
            consensus_argument (str): 総意となる単一の意見。
            *individual_arguments (str): 比較対象となるn個の個人意見（可変長引数）。

        Returns:
            Dict[str, Any]: 計算結果を含む辞書。
        """
        if not individual_arguments:
            raise ValueError("個人意見(individual_arguments)が提供されていません。")
        
        if len(individual_arguments) == 1:
            logging.warning("個人意見が1つのため、少数意見の特定ができません。FairnessはCentralityと同じ値になります。")

        # --- ステップ1: テキストのベクトル化 ---
        logging.info("テキストをベクトルに変換しています...")
        # *individual_argumentsはタプルなのでリストに変換
        individual_args_list: List[str] = list(individual_arguments)
        
        individual_vectors = self.model.encode(individual_args_list)
        consensus_vector = self.model.encode([consensus_argument])

        # --- ステップ2: 中心性 (Centrality) の計算 ---
        # 個人意見群の「平均ベクトル（重心）」を計算
        average_vector = np.mean(individual_vectors, axis=0).reshape(1, -1)

        # 総意ベクトルと平均ベクトルのコサイン類似度を計算
        centrality_score = cosine_similarity(consensus_vector, average_vector)[0][0]
        logging.info(f"中心性スコアを計算しました: {centrality_score:.4f}")

        # --- ステップ3: 少数意見の反映度 (Fairness) の計算 ---
        # 平均ベクトルから最も遠い（=類似度が低い）意見を「少数意見」と定義
        if len(individual_arguments) > 1:
            similarities_to_average = cosine_similarity(individual_vectors, average_vector)
            minority_index = np.argmin(similarities_to_average)
            minority_argument_text = individual_args_list[minority_index]
            minority_vector = individual_vectors[minority_index].reshape(1, -1)
        else: # 個人意見が1つの場合のフォールバック
            minority_index = 0
            minority_argument_text = individual_args_list[0]
            minority_vector = individual_vectors[0].reshape(1, -1)

        logging.info(f"少数意見を特定しました (インデックス: {minority_index})")

        # 総意ベクトルと少数意見ベクトルのコサイン類似度を計算
        fairness_score = cosine_similarity(consensus_vector, minority_vector)[0][0]
        logging.info(f"公平性スコアを計算しました: {fairness_score:.4f}")
        
        # --- 結果の返却 ---
        return {
            "centrality_score": float(centrality_score),
            "fairness_score": float(fairness_score),
            "minority_opinion": {
                "index": int(minority_index),
                "text": minority_argument_text
            },
            "total_individual_arguments": len(individual_args_list)
        }

