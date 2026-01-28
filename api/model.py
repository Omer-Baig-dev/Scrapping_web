"""
Similarity Model Module

Handles text embeddings and similarity computation using SentenceTransformer.
"""

import logging
import numpy as np
from typing import List, Union
from sentence_transformers import SentenceTransformer

logger = logging.getLogger(__name__)


class SimilarityModel:
    """Manages embeddings and similarity computations."""
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        """
        Initialize the similarity model.
        
        Args:
            model_name: Name of the SentenceTransformer model to use
        """
        self.model_name = model_name
        self.model: SentenceTransformer = None
        self.article_embeddings: np.ndarray = None
        self._load_model()
    
    def _load_model(self) -> None:
        """Load the SentenceTransformer model."""
        try:
            logger.info(f"Loading SentenceTransformer model: {self.model_name}")
            self.model = SentenceTransformer(self.model_name)
            logger.info("Model loaded successfully")
        except Exception as e:
            logger.error(f"Error loading model: {e}")
            raise
    
    def encode_texts(self, texts: List[str]) -> np.ndarray:
        """
        Encode texts into embeddings.
        
        Args:
            texts: List of text strings to encode
            
        Returns:
            Numpy array of embeddings (n_texts, embedding_dim)
        """
        if self.model is None:
            raise ValueError("Model not loaded")
        
        try:
            embeddings = self.model.encode(
                texts,
                convert_to_numpy=True,
                show_progress_bar=False,
                normalize_embeddings=True  # Normalize for cosine similarity
            )
            return embeddings
        except Exception as e:
            logger.error(f"Error encoding texts: {e}")
            raise
    
    def compute_embeddings(self, articles: List[dict]) -> None:
        """
        Compute and store embeddings for all articles.
        
        Args:
            articles: List of article dictionaries with 'search_text' field
        """
        try:
            texts = [article['search_text'] for article in articles]
            logger.info(f"Computing embeddings for {len(texts)} articles...")
            print(f"\n[INFO] Computing embeddings for {len(texts)} articles...")
            print("[INFO] This may take several minutes. Please be patient...")
            
            # Process in batches to show progress
            batch_size = 1000
            all_embeddings = []
            
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                batch_num = (i // batch_size) + 1
                total_batches = (len(texts) + batch_size - 1) // batch_size
                
                print(f"[INFO] Processing batch {batch_num}/{total_batches} ({len(batch)} articles)...")
                logger.info(f"Processing batch {batch_num}/{total_batches}")
                
                batch_embeddings = self.encode_texts(batch)
                all_embeddings.append(batch_embeddings)
            
            # Concatenate all batches
            import numpy as np
            self.article_embeddings = np.vstack(all_embeddings)
            
            logger.info(f"Embeddings computed: shape {self.article_embeddings.shape}")
            print(f"[INFO] ✓ Embeddings computed successfully! Shape: {self.article_embeddings.shape}")
        except Exception as e:
            logger.error(f"Error computing embeddings: {e}")
            print(f"[ERROR] Failed to compute embeddings: {e}")
            raise
    
    def encode_query(self, text: str = None, keywords: List[str] = None) -> np.ndarray:
        """
        Encode a search query into an embedding.
        
        Args:
            text: Raw text query (optional)
            keywords: List of keywords (optional)
            
        Returns:
            Query embedding vector
        """
        if text is None and keywords is None:
            raise ValueError("Either 'text' or 'keywords' must be provided")
        
        # Combine text and keywords
        if text and keywords:
            query = text + ' ' + ' '.join(keywords)
        elif text:
            query = text
        elif keywords:
            query = ' '.join(keywords)
        else:
            query = ''
        
        if not query.strip():
            raise ValueError("Query cannot be empty")
        
        embedding = self.encode_texts([query])
        return embedding[0]  # Return single embedding vector
    
    def cosine_similarity(self, query_embedding: np.ndarray) -> np.ndarray:
        """
        Compute cosine similarity between query and all articles.
        
        Args:
            query_embedding: Query embedding vector
            
        Returns:
            Array of similarity scores for each article
        """
        if self.article_embeddings is None:
            raise ValueError("Article embeddings not computed. Call compute_embeddings() first.")
        
        # Cosine similarity: dot product of normalized vectors
        # Since embeddings are normalized, cosine similarity = dot product
        similarities = np.dot(self.article_embeddings, query_embedding)
        
        return similarities

