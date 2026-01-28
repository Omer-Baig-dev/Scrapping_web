"""
Data Loader Module

Loads and cleans scraped article data from CSV file.
"""

import pandas as pd
import logging
from pathlib import Path
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class DataLoader:
    """Loads and processes article data from CSV."""
    
    def __init__(self, csv_path: str):
        """
        Initialize the data loader.
        
        Args:
            csv_path: Path to the CSV file containing scraped articles
        """
        self.csv_path = csv_path
        self.data: pd.DataFrame = None
        
    def load(self) -> pd.DataFrame:
        """
        Load data from CSV file.
        
        Returns:
            DataFrame with article data
        """
        try:
            # Resolve path - check both relative and absolute
            csv_file = Path(self.csv_path)
            if not csv_file.is_absolute():
                # Try relative to current directory
                csv_file = Path(__file__).parent.parent / csv_file
                if not csv_file.exists():
                    # Try relative to project root
                    csv_file = Path(__file__).parent.parent.parent / self.csv_path
            
            if not csv_file.exists():
                raise FileNotFoundError(f"CSV file not found: {self.csv_path}")
            
            logger.info(f"Loading data from: {csv_file}")
            self.data = pd.read_csv(csv_file)
            
            # Clean and prepare data
            self._clean_data()
            
            logger.info(f"Loaded {len(self.data)} articles")
            return self.data
            
        except Exception as e:
            logger.error(f"Error loading data: {e}")
            raise
    
    def _clean_data(self) -> None:
        """Clean and prepare the data for processing."""
        # Ensure required columns exist
        required_columns = ['title', 'url', 'claps', 'keywords', 'content']
        missing_columns = [col for col in required_columns if col not in self.data.columns]
        
        if missing_columns:
            raise ValueError(f"Missing required columns: {missing_columns}")
        
        # Fill NaN values
        self.data['title'] = self.data['title'].fillna('')
        self.data['content'] = self.data['content'].fillna('')
        self.data['keywords'] = self.data['keywords'].fillna('')
        self.data['claps'] = pd.to_numeric(self.data['claps'], errors='coerce').fillna(0).astype(int)
        
        # Combine content and keywords for better search
        # We'll use content as primary text, keywords as additional context
        self.data['search_text'] = (
            self.data['title'].astype(str) + ' ' + 
            self.data['content'].astype(str) + ' ' + 
            self.data['keywords'].astype(str)
        )
        
        # Remove rows with empty search text
        self.data = self.data[self.data['search_text'].str.strip() != ''].copy()
        
        # Reset index
        self.data.reset_index(drop=True, inplace=True)
        
        logger.info(f"Cleaned data: {len(self.data)} articles remaining")
    
    def get_articles(self) -> List[Dict[str, Any]]:
        """
        Get all articles as a list of dictionaries.
        
        Returns:
            List of article dictionaries with required fields
        """
        if self.data is None:
            raise ValueError("Data not loaded. Call load() first.")
        
        articles = []
        for _, row in self.data.iterrows():
            articles.append({
                'title': str(row['title']),
                'url': str(row['url']),
                'claps': int(row['claps']),
                'keywords': str(row['keywords']),
                'content': str(row['content']),
                'search_text': str(row['search_text'])
            })
        
        return articles


