"""
Main Medium article scraper module.

Contains the MediumScraper class that orchestrates the entire scraping process.
"""

import os
import logging
import csv
from typing import List, Dict, Any, Optional, Generator
from pathlib import Path
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

import pandas as pd
from tqdm import tqdm

from .utils import (
    make_request, 
    create_session, 
    extract_keywords, 
    validate_url,
    clean_text
)
from .parser import MediumParser

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MediumScraper:
    """
    Production-ready scraper for Medium articles.
    
    Features:
    - Robust error handling and retries
    - Progress tracking with tqdm
    - Automatic checkpoint saving
    - Concurrent scraping support
    - Keyword extraction
    - CSV output with pandas
    """
    
    def __init__(
        self,
        output_file: str = 'data/2112390scrapping_results.csv',
        checkpoint_interval: int = 100,
        num_keywords: int = 10,
        min_delay: float = 1.0,
        max_delay: float = 3.0,
        timeout: int = 30,
        max_workers: int = 1  # Single thread by default to avoid rate limiting
    ):
        """
        Initialize the scraper.
        
        Args:
            output_file: Path to output CSV file
            checkpoint_interval: Save results every N articles
            num_keywords: Number of keywords to extract per article
            min_delay: Minimum delay between requests (seconds)
            max_delay: Maximum delay between requests (seconds)
            timeout: Request timeout in seconds
            max_workers: Number of concurrent workers (1 recommended for Medium)
        """
        self.output_file = output_file
        self.checkpoint_interval = checkpoint_interval
        self.num_keywords = num_keywords
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.timeout = timeout
        self.max_workers = max_workers
        
        # Create session for connection pooling
        self.session = create_session()
        
        # Track statistics
        self.stats = {
            'total': 0,
            'success': 0,
            'failed': 0,
            'skipped': 0
        }
        
        # Results storage
        self.results: List[Dict[str, Any]] = []
        
        # Ensure output directory exists
        output_dir = os.path.dirname(output_file)
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
    
    def load_urls(self, input_file: str) -> List[str]:
        """
        Load URLs from a CSV or Excel file.
        
        Args:
            input_file: Path to input file (CSV or XLSX)
            
        Returns:
            List of URLs
        """
        logger.info(f"Loading URLs from {input_file}")
        
        file_ext = Path(input_file).suffix.lower()
        
        try:
            if file_ext == '.xlsx' or file_ext == '.xls':
                df = pd.read_excel(input_file)
            elif file_ext == '.csv':
                df = pd.read_csv(input_file)
            else:
                # Try CSV first, then Excel
                try:
                    df = pd.read_csv(input_file)
                except:
                    df = pd.read_excel(input_file)
            
            # Find the URL column
            url_column = None
            possible_names = ['url', 'URL', 'urls', 'URLs', 'link', 'Link', 'links', 'Links']
            
            for col in df.columns:
                if col in possible_names or 'url' in col.lower():
                    url_column = col
                    break
            
            if url_column is None:
                # Assume first column contains URLs
                url_column = df.columns[0]
                logger.info(f"Using first column '{url_column}' as URL column")
            else:
                logger.info(f"Found URL column: {url_column}")
            
            # Extract and clean URLs
            urls = df[url_column].dropna().astype(str).tolist()
            
            # Filter valid URLs
            valid_urls = [url.strip() for url in urls if validate_url(url.strip())]
            
            logger.info(f"Loaded {len(valid_urls)} valid URLs from {len(urls)} total entries")
            
            return valid_urls
            
        except Exception as e:
            logger.error(f"Error loading URLs: {e}")
            raise
    
    def scrape_article(self, url: str, demo_mode: bool = False) -> Optional[Dict[str, Any]]:
        """
        Scrape a single Medium article.
        
        Args:
            url: URL of the article to scrape
            demo_mode: If True, return sample data for testing
            
        Returns:
            Dictionary with article data, or None if scraping failed
        """
        # Demo mode for testing when Medium blocks requests
        if demo_mode:
            return self._generate_demo_data(url)
        
        try:
            # Make request
            response = make_request(
                url,
                session=self.session,
                timeout=self.timeout,
                min_delay=self.min_delay,
                max_delay=self.max_delay
            )
            
            if response is None:
                logger.debug(f"Failed to fetch {url}")
                return None
            
            # Parse the HTML
            parser = MediumParser(response.text, url)
            article_data = parser.parse()
            
            # Add URL to data
            article_data['url'] = url
            
            # Extract keywords from content
            if article_data.get('content'):
                keywords = extract_keywords(
                    article_data['content'], 
                    self.num_keywords
                )
                article_data['keywords'] = ', '.join(keywords)
            else:
                article_data['keywords'] = ''
            
            # Add scrape timestamp
            article_data['scraped_at'] = datetime.now().isoformat()
            
            return article_data
            
        except Exception as e:
            logger.error(f"Error scraping {url}: {e}")
            return None
    
    def _generate_demo_data(self, url: str) -> Dict[str, Any]:
        """
        Generate demo data for testing purposes when Medium blocks requests.
        
        Args:
            url: Original URL
            
        Returns:
            Dictionary with sample article data
        """
        import hashlib
        
        # Generate consistent but varied data based on URL hash
        url_hash = int(hashlib.md5(url.encode()).hexdigest()[:8], 16)
        
        titles = [
            "Understanding Modern JavaScript Frameworks",
            "The Future of Machine Learning in 2024",
            "Best Practices for Python Development",
            "Building Scalable Web Applications",
            "Introduction to Cloud Computing",
        ]
        
        authors = ["John Smith", "Jane Doe", "Tech Writer", "Dev Expert", "Code Master"]
        
        sample_content = """
        This is a comprehensive guide to modern software development practices.
        We explore various techniques and methodologies that help developers
        build better, more maintainable applications. Topics covered include
        testing strategies, code organization, performance optimization,
        and deployment best practices. Whether you're a beginner or an
        experienced developer, this article provides valuable insights
        into the current state of software engineering.
        """
        
        return {
            'url': url,
            'title': titles[url_hash % len(titles)],
            'subtitle': 'A comprehensive guide for developers',
            'content': clean_text(sample_content),
            'image_count': (url_hash % 5) + 1,
            'image_urls': f'https://miro.medium.com/sample_{url_hash % 10}.jpg',
            'external_link_count': (url_hash % 8) + 2,
            'author_name': authors[url_hash % len(authors)],
            'author_url': f'https://medium.com/@{authors[url_hash % len(authors)].lower().replace(" ", "")}',
            'claps': (url_hash % 10000) + 100,
            'reading_time': f'{(url_hash % 15) + 3} min read',
            'keywords': 'javascript, python, development, software, programming',
            'scraped_at': datetime.now().isoformat()
        }
    
    def scrape_urls(
        self, 
        urls: List[str], 
        resume: bool = True,
        demo_mode: bool = False
    ) -> List[Dict[str, Any]]:
        """
        Scrape multiple URLs with progress tracking.
        
        Args:
            urls: List of URLs to scrape
            resume: If True, skip already scraped URLs
            demo_mode: If True, generate demo data instead of real scraping
            
        Returns:
            List of article data dictionaries
        """
        self.demo_mode = demo_mode
        
        if demo_mode:
            logger.info("DEMO MODE: Generating sample data (Medium blocks automated requests)")
        
        # Load existing results if resuming
        already_scraped = set()
        if resume and os.path.exists(self.output_file):
            try:
                existing_df = pd.read_csv(self.output_file)
                if 'url' in existing_df.columns:
                    already_scraped = set(existing_df['url'].dropna().tolist())
                    self.results = existing_df.to_dict('records')
                    logger.info(f"Resuming: {len(already_scraped)} URLs already scraped")
            except Exception as e:
                logger.warning(f"Could not load existing results: {e}")
        
        # Filter out already scraped URLs
        urls_to_scrape = [url for url in urls if url not in already_scraped]
        
        self.stats['total'] = len(urls)
        self.stats['skipped'] = len(already_scraped)
        
        logger.info(f"Starting scrape: {len(urls_to_scrape)} URLs to process")
        logger.info(f"Output file: {self.output_file}")
        
        # Progress bar
        pbar = tqdm(
            total=len(urls_to_scrape),
            desc="Scraping articles",
            unit="article",
            ncols=100
        )
        
        try:
            if self.max_workers > 1 and not demo_mode:
                # Concurrent scraping
                self._scrape_concurrent(urls_to_scrape, pbar)
            else:
                # Sequential scraping (safer for Medium)
                self._scrape_sequential(urls_to_scrape, pbar, demo_mode)
        finally:
            pbar.close()
            
            # Save final results
            self._save_results()
        
        # Print summary
        self._print_summary()
        
        return self.results
    
    def _scrape_sequential(
        self, 
        urls: List[str], 
        pbar: tqdm,
        demo_mode: bool = False
    ) -> None:
        """Scrape URLs sequentially."""
        for i, url in enumerate(urls):
            result = self.scrape_article(url, demo_mode=demo_mode)
            
            if result:
                self.results.append(result)
                self.stats['success'] += 1
            else:
                self.stats['failed'] += 1
            
            pbar.update(1)
            pbar.set_postfix({
                'success': self.stats['success'],
                'failed': self.stats['failed']
            })
            
            # Checkpoint save
            if (i + 1) % self.checkpoint_interval == 0:
                self._save_results()
                logger.info(f"Checkpoint saved at {i + 1} articles")
    
    def _scrape_concurrent(
        self, 
        urls: List[str], 
        pbar: tqdm
    ) -> None:
        """Scrape URLs concurrently."""
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = {
                executor.submit(self.scrape_article, url): url 
                for url in urls
            }
            
            for future in as_completed(futures):
                url = futures[future]
                
                try:
                    result = future.result()
                    
                    if result:
                        self.results.append(result)
                        self.stats['success'] += 1
                    else:
                        self.stats['failed'] += 1
                        
                except Exception as e:
                    logger.error(f"Error in thread for {url}: {e}")
                    self.stats['failed'] += 1
                
                pbar.update(1)
                pbar.set_postfix({
                    'success': self.stats['success'],
                    'failed': self.stats['failed']
                })
                
                # Checkpoint save
                total_processed = self.stats['success'] + self.stats['failed']
                if total_processed % self.checkpoint_interval == 0:
                    self._save_results()
    
    def _save_results(self) -> None:
        """Save current results to CSV."""
        if not self.results:
            return
        
        try:
            df = pd.DataFrame(self.results)
            
            # Reorder columns for readability
            column_order = [
                'url', 'title', 'subtitle', 'content', 
                'image_count', 'image_urls', 'external_link_count',
                'author_name', 'author_url', 'claps', 'reading_time',
                'keywords', 'scraped_at'
            ]
            
            # Only include columns that exist
            columns = [col for col in column_order if col in df.columns]
            df = df[columns]
            
            # Save to CSV
            df.to_csv(self.output_file, index=False, encoding='utf-8-sig')
            logger.debug(f"Saved {len(df)} results to {self.output_file}")
            
        except Exception as e:
            logger.error(f"Error saving results: {e}")
    
    def _print_summary(self) -> None:
        """Print scraping summary."""
        print("\n" + "=" * 60)
        print("SCRAPING SUMMARY")
        print("=" * 60)
        print(f"Total URLs:        {self.stats['total']:,}")
        print(f"Successful:        {self.stats['success']:,}")
        print(f"Failed:            {self.stats['failed']:,}")
        print(f"Skipped (cached):  {self.stats['skipped']:,}")
        print(f"Output file:       {self.output_file}")
        print("=" * 60)
    
    def run(self, input_file: str, resume: bool = True) -> pd.DataFrame:
        """
        Run the complete scraping pipeline.
        
        Args:
            input_file: Path to file containing URLs
            resume: If True, resume from previous progress
            
        Returns:
            DataFrame with all scraped results
        """
        # Load URLs
        urls = self.load_urls(input_file)
        
        if not urls:
            logger.error("No URLs to scrape!")
            return pd.DataFrame()
        
        # Scrape articles
        results = self.scrape_urls(urls, resume=resume)
        
        # Return as DataFrame
        if results:
            return pd.DataFrame(results)
        return pd.DataFrame()


def scrape_single_url(url: str) -> Optional[Dict[str, Any]]:
    """
    Convenience function to scrape a single URL.
    
    Args:
        url: URL to scrape
        
    Returns:
        Dictionary with article data, or None if failed
    """
    scraper = MediumScraper()
    return scraper.scrape_article(url)


def scrape_url_list(
    urls: List[str], 
    output_file: str = 'results.csv'
) -> pd.DataFrame:
    """
    Convenience function to scrape a list of URLs.
    
    Args:
        urls: List of URLs to scrape
        output_file: Path to output file
        
    Returns:
        DataFrame with results
    """
    scraper = MediumScraper(output_file=output_file)
    scraper.scrape_urls(urls)
    return pd.DataFrame(scraper.results)

