"""
Dual diversity evaluator for comparing outputs from two identical runs
of the same model. Uses embedding-based semantic diversity calculation.
"""

import openai
import numpy as np
from typing import List, Dict, Any
import logging
import os
from dotenv import load_dotenv


class DualDiversityEvaluator:
    """Evaluates diversity between outputs from two identical model runs."""
    
    def __init__(self, api_key: str = None):
        """
        Initialize diversity evaluator with OpenAI API.
        
        Args:
            api_key: OpenAI API key. If None, loads from environment.
        """
        if api_key is None:
            load_dotenv()
            api_key = os.getenv("OPENAI_API_KEY")
        
        if not api_key:
            raise ValueError("OpenAI API key is required for diversity evaluation")
        
        self.client = openai.OpenAI(api_key=api_key)
        self.logger = logging.getLogger(__name__)
        
    def calculate_semantic_diversity(self, text1: str, text2: str) -> Dict[str, Any]:
        """
        Calculate semantic diversity between two texts using embeddings.
        
        Args:
            text1: First text to compare
            text2: Second text to compare
            
        Returns:
            Dictionary containing diversity metrics
        """
        try:
            # Get embeddings for both texts
            embeddings = self._get_embeddings([text1, text2])
            
            if len(embeddings) != 2:
                return {"error": "Failed to get embeddings for both texts"}
            
            # Calculate cosine similarity
            embedding1 = np.array(embeddings[0])
            embedding2 = np.array(embeddings[1])
            
            # Normalize embeddings
            embedding1_norm = embedding1 / np.linalg.norm(embedding1)
            embedding2_norm = embedding2 / np.linalg.norm(embedding2)
            
            # Cosine similarity
            cosine_similarity = np.dot(embedding1_norm, embedding2_norm)
            
            # Diversity is 1 - similarity
            semantic_diversity = 1.0 - cosine_similarity
            
            return {
                "semantic_diversity": float(semantic_diversity),
                "cosine_similarity": float(cosine_similarity),
                "embedding_model": "text-embedding-3-small",
                "text1_length": len(text1.split()),
                "text2_length": len(text2.split())
            }
            
        except Exception as e:
            self.logger.error(f"Semantic diversity calculation failed: {e}")
            return {"error": f"Semantic diversity calculation failed: {e}"}
    
    def calculate_argument_set_diversity(self, arguments1: List[str], 
                                       arguments2: List[str]) -> Dict[str, Any]:
        """
        Calculate diversity between two sets of arguments.
        
        Args:
            arguments1: List of arguments from first run
            arguments2: List of arguments from second run
            
        Returns:
            Dictionary containing diversity metrics for argument sets
        """
        try:
            if not arguments1 or not arguments2:
                return {"error": "Both argument sets must be non-empty"}
            
            # Get embeddings for all arguments
            all_texts = arguments1 + arguments2
            embeddings = self._get_embeddings(all_texts)
            
            if len(embeddings) != len(all_texts):
                return {"error": "Failed to get embeddings for all arguments"}
            
            # Split embeddings back
            emb1 = embeddings[:len(arguments1)]
            emb2 = embeddings[len(arguments1):]
            
            # Calculate within-set similarities
            within_set1_sim = self._calculate_within_set_similarity(emb1)
            within_set2_sim = self._calculate_within_set_similarity(emb2)
            
            # Calculate between-set similarity
            between_sets_sim = self._calculate_between_sets_similarity(emb1, emb2)
            
            return {
                "within_set1_similarity": within_set1_sim,
                "within_set2_similarity": within_set2_sim,
                "between_sets_similarity": between_sets_sim,
                "within_set1_diversity": 1.0 - within_set1_sim,
                "within_set2_diversity": 1.0 - within_set2_sim,
                "between_sets_diversity": 1.0 - between_sets_sim,
                "num_arguments_set1": len(arguments1),
                "num_arguments_set2": len(arguments2),
                "embedding_model": "text-embedding-3-small"
            }
            
        except Exception as e:
            self.logger.error(f"Argument set diversity calculation failed: {e}")
            return {"error": f"Argument set diversity calculation failed: {e}"}
    
    def _get_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Get embeddings for a list of texts using OpenAI API."""
        try:
            response = self.client.embeddings.create(
                model="text-embedding-3-small",
                input=texts
            )
            
            embeddings = [data.embedding for data in response.data]
            return embeddings
            
        except Exception as e:
            self.logger.error(f"Failed to get embeddings: {e}")
            return []
    
    def _calculate_within_set_similarity(self, embeddings: List[List[float]]) -> float:
        """Calculate average pairwise similarity within a set of embeddings."""
        if len(embeddings) < 2:
            return 0.0
        
        embeddings_np = np.array(embeddings)
        
        # Normalize embeddings
        norms = np.linalg.norm(embeddings_np, axis=1, keepdims=True)
        normalized_embeddings = embeddings_np / norms
        
        # Calculate pairwise similarities
        similarities = []
        for i in range(len(normalized_embeddings)):
            for j in range(i + 1, len(normalized_embeddings)):
                sim = np.dot(normalized_embeddings[i], normalized_embeddings[j])
                similarities.append(sim)
        
        return float(np.mean(similarities)) if similarities else 0.0
    
    def _calculate_between_sets_similarity(self, embeddings1: List[List[float]], 
                                         embeddings2: List[List[float]]) -> float:
        """Calculate average similarity between two sets of embeddings."""
        if not embeddings1 or not embeddings2:
            return 0.0
        
        embeddings1_np = np.array(embeddings1)
        embeddings2_np = np.array(embeddings2)
        
        # Normalize embeddings
        norms1 = np.linalg.norm(embeddings1_np, axis=1, keepdims=True)
        norms2 = np.linalg.norm(embeddings2_np, axis=1, keepdims=True)
        
        normalized_emb1 = embeddings1_np / norms1
        normalized_emb2 = embeddings2_np / norms2
        
        # Calculate all cross-similarities
        similarities = []
        for emb1 in normalized_emb1:
            for emb2 in normalized_emb2:
                sim = np.dot(emb1, emb2)
                similarities.append(sim)
        
        return float(np.mean(similarities)) if similarities else 0.0
    
    def evaluate_dual_run_diversity(self, first_synthesis: str, second_synthesis: str,
                                  first_arguments: List[str], second_arguments: List[str]) -> Dict[str, Any]:
        """
        Comprehensive diversity evaluation between two runs.
        
        Args:
            first_synthesis: Final synthesis from first run
            second_synthesis: Final synthesis from second run  
            first_arguments: Individual arguments from first run
            second_arguments: Individual arguments from second run
            
        Returns:
            Complete diversity evaluation results
        """
        results = {
            "synthesis_diversity": self.calculate_semantic_diversity(first_synthesis, second_synthesis),
            "argument_sets_diversity": self.calculate_argument_set_diversity(first_arguments, second_arguments)
        }
        
        return results