"""
Search Engine Module

Handles article ranking and search logic.
"""

import logging
import numpy as np
from typing import List, Dict, Any, Union
from model import SimilarityModel

logger = logging.getLogger(__name__)


class SearchEngine:
    """Manages article search and ranking."""
    
    def __init__(self, model: SimilarityModel, articles: List[Dict[str, Any]]):
        """
        Initialize the search engine.
        
        Args:
            model: SimilarityModel instance with computed embeddings
            articles: List of article dictionaries
        """
        self.model = model
        self.articles = articles
        
        if len(articles) != len(model.article_embeddings):
            raise ValueError("Number of articles must match number of embeddings")
    
    def search(
        self, 
        text: str = None, 
        keywords: List[str] = None, 
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """
        Search for similar articles.
        
        Args:
            text: Raw text query (optional)
            keywords: List of keywords (optional)
            top_k: Number of top results to return (default: 10)
            
        Returns:
            List of top articles with similarity scores, sorted by weighted score
        """
        try:
            # Encode query
            query_embedding = self.model.encode_query(text=text, keywords=keywords)
            
            # Compute similarities
            similarities = self.model.cosine_similarity(query_embedding)
            
            # Compute weighted scores: similarity * log(claps + 1)
            claps = np.array([article['claps'] for article in self.articles])
            weighted_scores = similarities * np.log1p(claps)  # log1p(x) = log(x + 1)
            
            # Get top K indices
            top_indices = np.argsort(weighted_scores)[::-1][:top_k]
            
            # Build results
            results = []
            for idx in top_indices:
                article = self.articles[idx]
                results.append({
                    'title': article['title'],
                    'url': article['url'],
                    'claps': int(article['claps']),
                    'similarity': float(similarities[idx])
                })
            
            logger.info(f"Search completed: {len(results)} results returned")
            return results
            
        except Exception as e:
            logger.error(f"Error during search: {e}")
            raise


