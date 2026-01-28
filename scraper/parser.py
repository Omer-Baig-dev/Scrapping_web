"""
Medium article HTML parser.

Contains functions to extract all required information from Medium article pages.
"""

import re
import logging
from typing import Dict, List, Optional, Any
from urllib.parse import urljoin

from bs4 import BeautifulSoup

from .utils import parse_claps, is_external_link, clean_text, format_reading_time

# Configure logging
logger = logging.getLogger(__name__)


class MediumParser:
    """
    Parser for Medium article HTML pages.
    
    Extracts:
    - Title
    - Subtitle
    - Full text content
    - Image count and URLs
    - External links count
    - Author name and profile URL
    - Clap count
    - Reading time
    """
    
    def __init__(self, html: str, url: str):
        """
        Initialize parser with HTML content.
        
        Args:
            html: Raw HTML content of the page
            url: URL of the article (for resolving relative links)
        """
        self.soup = BeautifulSoup(html, 'html.parser')
        self.url = url
        
    def parse(self) -> Dict[str, Any]:
        """
        Parse the article and extract all information.
        
        Returns:
            Dictionary containing all extracted article data
        """
        return {
            'title': self.get_title(),
            'subtitle': self.get_subtitle(),
            'content': self.get_content(),
            'image_count': self.get_image_count(),
            'image_urls': self.get_image_urls(),
            'external_link_count': self.get_external_link_count(),
            'author_name': self.get_author_name(),
            'author_url': self.get_author_url(),
            'claps': self.get_claps(),
            'reading_time': self.get_reading_time(),
        }
    
    def get_title(self) -> str:
        """Extract article title."""
        # Try multiple selectors for title
        selectors = [
            'h1[data-testid="storyTitle"]',
            'article h1',
            'h1.pw-post-title',
            'h1.graf--title',
            'h1[class*="title"]',
            'meta[property="og:title"]',
            'title',
        ]
        
        for selector in selectors:
            if selector.startswith('meta'):
                element = self.soup.select_one(selector)
                if element and element.get('content'):
                    return clean_text(element['content'])
            else:
                element = self.soup.select_one(selector)
                if element and element.get_text(strip=True):
                    return clean_text(element.get_text(strip=True))
        
        return ""
    
    def get_subtitle(self) -> str:
        """Extract article subtitle/description."""
        # Try multiple selectors for subtitle
        selectors = [
            'h2[data-testid="storySubtitle"]',
            'article h2:first-of-type',
            'h2.pw-subtitle-paragraph',
            'h2.graf--subtitle',
            'p.graf--subtitle',
            'h2[class*="subtitle"]',
            'meta[property="og:description"]',
            'meta[name="description"]',
        ]
        
        for selector in selectors:
            if selector.startswith('meta'):
                element = self.soup.select_one(selector)
                if element and element.get('content'):
                    return clean_text(element['content'])
            else:
                element = self.soup.select_one(selector)
                if element and element.get_text(strip=True):
                    text = element.get_text(strip=True)
                    # Avoid returning the title as subtitle
                    title = self.get_title()
                    if text != title:
                        return clean_text(text)
        
        return ""
    
    def get_content(self) -> str:
        """Extract full article text content."""
        # Try to find the main article content
        article_selectors = [
            'article',
            'div[class*="postArticle-content"]',
            'div.section-content',
            'div[class*="story-content"]',
            'main',
        ]
        
        content_parts = []
        
        for selector in article_selectors:
            article = self.soup.select_one(selector)
            if article:
                # Get all paragraph text
                paragraphs = article.find_all(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'li', 'blockquote'])
                
                for p in paragraphs:
                    text = p.get_text(strip=True)
                    if text and len(text) > 1:
                        content_parts.append(text)
                
                if content_parts:
                    break
        
        # Join and clean the content
        full_content = ' '.join(content_parts)
        return clean_text(full_content)
    
    def get_image_count(self) -> int:
        """Count images in the article."""
        return len(self._get_article_images())
    
    def get_image_urls(self) -> str:
        """Get comma-separated list of image URLs."""
        images = self._get_article_images()
        return ', '.join(images) if images else ""
    
    def _get_article_images(self) -> List[str]:
        """Get list of image URLs from the article."""
        image_urls = []
        
        # Find article container
        article = self.soup.select_one('article') or self.soup
        
        # Find all images
        for img in article.find_all('img'):
            src = img.get('src') or img.get('data-src') or img.get('data-original')
            
            if src:
                # Skip small icons and tracking pixels
                if self._is_valid_image(img, src):
                    # Resolve relative URLs
                    full_url = urljoin(self.url, src)
                    if full_url not in image_urls:
                        image_urls.append(full_url)
        
        # Also check for figure/picture elements
        for figure in article.find_all(['figure', 'picture']):
            # Check source elements
            for source in figure.find_all('source'):
                srcset = source.get('srcset', '')
                if srcset:
                    # Extract first URL from srcset
                    first_url = srcset.split(',')[0].split()[0]
                    full_url = urljoin(self.url, first_url)
                    if full_url not in image_urls:
                        image_urls.append(full_url)
        
        return image_urls
    
    def _is_valid_image(self, img, src: str) -> bool:
        """Check if image is a valid article image (not icon/tracking pixel)."""
        # Skip common tracking/icon patterns
        skip_patterns = [
            'pixel', 'tracking', 'beacon', '1x1',
            'icon', 'logo', 'avatar', 'stat',
            'spacer', 'blank', 'transparent'
        ]
        
        src_lower = src.lower()
        for pattern in skip_patterns:
            if pattern in src_lower:
                return False
        
        # Check dimensions if available
        width = img.get('width', '')
        height = img.get('height', '')
        
        try:
            if width and int(width) < 50:
                return False
            if height and int(height) < 50:
                return False
        except (ValueError, TypeError):
            pass
        
        return True
    
    def get_external_link_count(self) -> int:
        """Count external links in the article."""
        external_count = 0
        
        article = self.soup.select_one('article') or self.soup
        
        for link in article.find_all('a', href=True):
            href = link['href']
            if is_external_link(href):
                external_count += 1
        
        return external_count
    
    def get_author_name(self) -> str:
        """Extract author name."""
        # Try multiple selectors
        selectors = [
            'a[data-testid="authorName"]',
            'a[rel="author"]',
            'span[data-testid="authorName"]',
            'a[class*="author"]',
            'meta[name="author"]',
            'meta[property="article:author"]',
            '[class*="author"] a',
            '[class*="Author"] a',
        ]
        
        for selector in selectors:
            if selector.startswith('meta'):
                element = self.soup.select_one(selector)
                if element and element.get('content'):
                    return clean_text(element['content'])
            else:
                element = self.soup.select_one(selector)
                if element:
                    text = element.get_text(strip=True)
                    if text and len(text) > 1:
                        return clean_text(text)
        
        # Try JSON-LD structured data
        author = self._get_from_json_ld('author')
        if author:
            if isinstance(author, dict):
                return author.get('name', '')
            return str(author)
        
        return ""
    
    def get_author_url(self) -> str:
        """Extract author profile URL."""
        # Try multiple selectors
        selectors = [
            'a[data-testid="authorName"]',
            'a[rel="author"]',
            'a[class*="author"]',
            '[class*="author"] a',
            '[class*="Author"] a',
        ]
        
        for selector in selectors:
            element = self.soup.select_one(selector)
            if element and element.get('href'):
                href = element['href']
                return urljoin(self.url, href)
        
        # Try JSON-LD
        author = self._get_from_json_ld('author')
        if author and isinstance(author, dict):
            return author.get('url', '')
        
        return ""
    
    def get_claps(self) -> int:
        """Extract clap count."""
        # Try multiple selectors
        selectors = [
            'button[data-testid="clapCount"]',
            'span[class*="clapCount"]',
            'button[class*="clap"] span',
            '[class*="clap"] span',
            '[aria-label*="clap"]',
        ]
        
        for selector in selectors:
            element = self.soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                if text:
                    claps = parse_claps(text)
                    if claps > 0:
                        return claps
                
                # Check aria-label for clap count
                aria = element.get('aria-label', '')
                if aria:
                    match = re.search(r'([\d,.]+[KMkm]?)', aria)
                    if match:
                        return parse_claps(match.group(1))
        
        return 0
    
    def get_reading_time(self) -> str:
        """Extract reading time."""
        # Try multiple selectors
        selectors = [
            'span[data-testid="storyReadTime"]',
            'span[class*="readingTime"]',
            '[class*="reading-time"]',
            '[class*="readTime"]',
            '[aria-label*="min read"]',
        ]
        
        for selector in selectors:
            element = self.soup.select_one(selector)
            if element:
                text = element.get_text(strip=True)
                if text and ('min' in text.lower() or re.search(r'\d', text)):
                    return format_reading_time(text)
                
                # Check aria-label
                aria = element.get('aria-label', '')
                if aria:
                    return format_reading_time(aria)
        
        # Look for common patterns in text
        for span in self.soup.find_all('span'):
            text = span.get_text(strip=True)
            if re.match(r'^\d+\s*min\s*read$', text, re.IGNORECASE):
                return format_reading_time(text)
        
        return ""
    
    def _get_from_json_ld(self, key: str) -> Optional[Any]:
        """
        Extract data from JSON-LD structured data.
        
        Args:
            key: Key to look for in JSON-LD data
            
        Returns:
            Value if found, None otherwise
        """
        import json
        
        for script in self.soup.find_all('script', type='application/ld+json'):
            try:
                data = json.loads(script.string)
                
                # Handle array of items
                if isinstance(data, list):
                    for item in data:
                        if key in item:
                            return item[key]
                elif isinstance(data, dict):
                    if key in data:
                        return data[key]
                    
                    # Check @graph
                    if '@graph' in data:
                        for item in data['@graph']:
                            if key in item:
                                return item[key]
            except (json.JSONDecodeError, TypeError):
                continue
        
        return None


def parse_article(html: str, url: str) -> Dict[str, Any]:
    """
    Convenience function to parse an article.
    
    Args:
        html: Raw HTML content
        url: Article URL
        
    Returns:
        Dictionary with parsed article data
    """
    parser = MediumParser(html, url)
    return parser.parse()

