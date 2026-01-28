"""
Utility functions for the Medium scraper.

Contains:
- HTTP request handling with retries
- User-Agent rotation
- Keyword extraction using RAKE
- Clap count parsing
- Rate limiting helpers
"""

import time
import random
import logging
import re
from typing import Optional, List, Dict, Any
from urllib.parse import urlparse

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Configure logging
logger = logging.getLogger(__name__)

# List of User-Agents to rotate through
USER_AGENTS = [
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Ubuntu; Linux x86_64; rv:121.0) Gecko/20100101 Firefox/121.0',
]


def get_random_user_agent() -> str:
    """Return a random User-Agent string."""
    return random.choice(USER_AGENTS)


def create_session(max_retries: int = 3, backoff_factor: float = 0.5) -> requests.Session:
    """
    Create a requests session with retry configuration.
    
    Args:
        max_retries: Maximum number of retry attempts
        backoff_factor: Factor for exponential backoff between retries
        
    Returns:
        Configured requests.Session object
    """
    session = requests.Session()
    
    retry_strategy = Retry(
        total=max_retries,
        backoff_factor=backoff_factor,
        status_forcelist=[429, 500, 502, 503, 504],
        allowed_methods=["HEAD", "GET", "OPTIONS"]
    )
    
    adapter = HTTPAdapter(max_retries=retry_strategy)
    session.mount("http://", adapter)
    session.mount("https://", adapter)
    
    return session


def make_request(
    url: str,
    session: Optional[requests.Session] = None,
    timeout: int = 30,
    min_delay: float = 1.0,
    max_delay: float = 3.0
) -> Optional[requests.Response]:
    """
    Make a robust HTTP GET request with retries, timeout, and random delay.
    
    Args:
        url: URL to fetch
        session: Optional pre-configured session (creates new one if None)
        timeout: Request timeout in seconds
        min_delay: Minimum random delay before request
        max_delay: Maximum random delay before request
        
    Returns:
        Response object if successful, None otherwise
    """
    # Add random delay to avoid rate limiting
    delay = random.uniform(min_delay, max_delay)
    time.sleep(delay)
    
    # Create session if not provided
    if session is None:
        session = create_session()
    
    # More comprehensive headers to appear as a real browser
    headers = {
        'User-Agent': get_random_user_agent(),
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'Accept-Language': 'en-US,en;q=0.9',
        'Accept-Encoding': 'gzip, deflate, br',
        'Connection': 'keep-alive',
        'Upgrade-Insecure-Requests': '1',
        'Cache-Control': 'max-age=0',
        'Sec-Ch-Ua': '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"',
        'Sec-Ch-Ua-Mobile': '?0',
        'Sec-Ch-Ua-Platform': '"Windows"',
        'Sec-Fetch-Dest': 'document',
        'Sec-Fetch-Mode': 'navigate',
        'Sec-Fetch-Site': 'none',
        'Sec-Fetch-User': '?1',
        'Dnt': '1',
    }
    
    try:
        response = session.get(url, headers=headers, timeout=timeout, allow_redirects=True)
        response.raise_for_status()
        return response
    except requests.exceptions.Timeout:
        logger.warning(f"Timeout while fetching {url}")
        return None
    except requests.exceptions.TooManyRedirects:
        logger.warning(f"Too many redirects for {url}")
        return None
    except requests.exceptions.HTTPError as e:
        status_code = e.response.status_code if e.response else 'Unknown'
        logger.warning(f"HTTP error {status_code} for {url}")
        # For 403/429, try again with different headers
        if status_code in (403, 429):
            time.sleep(random.uniform(2, 5))
            headers['User-Agent'] = get_random_user_agent()
            try:
                response = session.get(url, headers=headers, timeout=timeout)
                if response.status_code == 200:
                    return response
            except:
                pass
        return None
    except requests.exceptions.ConnectionError:
        logger.warning(f"Connection error for {url}")
        return None
    except requests.exceptions.RequestException as e:
        logger.warning(f"Request failed for {url}: {str(e)}")
        return None


def parse_claps(clap_string: str) -> int:
    """
    Parse Medium clap count string to integer.
    
    Handles formats like:
    - "5K" -> 5000
    - "1.2K" -> 1200
    - "10M" -> 10000000
    - "500" -> 500
    
    Args:
        clap_string: String representation of clap count
        
    Returns:
        Integer clap count
    """
    if not clap_string:
        return 0
    
    # Clean the string
    clap_string = clap_string.strip().upper().replace(',', '')
    
    # Handle empty or non-numeric
    if not clap_string or clap_string == '--':
        return 0
    
    try:
        # Check for K (thousands)
        if 'K' in clap_string:
            number = float(clap_string.replace('K', ''))
            return int(number * 1000)
        
        # Check for M (millions)
        elif 'M' in clap_string:
            number = float(clap_string.replace('M', ''))
            return int(number * 1000000)
        
        # Plain number
        else:
            return int(float(clap_string))
            
    except (ValueError, TypeError):
        logger.debug(f"Could not parse clap count: {clap_string}")
        return 0


def extract_keywords(text: str, num_keywords: int = 10) -> List[str]:
    """
    Extract keywords from text using RAKE (Rapid Automatic Keyword Extraction).
    
    Falls back to simple frequency-based extraction if RAKE fails.
    
    Args:
        text: Text to extract keywords from
        num_keywords: Maximum number of keywords to extract
        
    Returns:
        List of keyword strings
    """
    if not text or len(text.strip()) < 10:
        return []
    
    try:
        from rake_nltk import Rake
        
        # Initialize RAKE
        rake = Rake(
            min_length=1,
            max_length=3,
            include_repeated_phrases=False
        )
        
        # Extract keywords
        rake.extract_keywords_from_text(text)
        
        # Get ranked phrases (returns list of (score, phrase) tuples)
        ranked_phrases = rake.get_ranked_phrases()
        
        # Return top keywords
        keywords = ranked_phrases[:num_keywords]
        
        # Clean keywords
        cleaned = []
        for kw in keywords:
            # Remove extra whitespace and filter out very short keywords
            kw = ' '.join(kw.split())
            if len(kw) > 2 and not kw.isdigit():
                cleaned.append(kw)
        
        return cleaned[:num_keywords]
        
    except ImportError:
        logger.warning("rake-nltk not installed, using fallback keyword extraction")
        return _fallback_keyword_extraction(text, num_keywords)
    except Exception as e:
        logger.warning(f"RAKE extraction failed: {e}, using fallback")
        return _fallback_keyword_extraction(text, num_keywords)


def _fallback_keyword_extraction(text: str, num_keywords: int = 10) -> List[str]:
    """
    Simple frequency-based keyword extraction as fallback.
    
    Args:
        text: Text to extract keywords from
        num_keywords: Maximum number of keywords to extract
        
    Returns:
        List of keyword strings
    """
    # Common English stopwords
    stopwords = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
        'of', 'with', 'by', 'from', 'as', 'is', 'was', 'are', 'were', 'been',
        'be', 'have', 'has', 'had', 'do', 'does', 'did', 'will', 'would',
        'could', 'should', 'may', 'might', 'must', 'shall', 'can', 'need',
        'it', 'its', 'this', 'that', 'these', 'those', 'i', 'you', 'he',
        'she', 'we', 'they', 'what', 'which', 'who', 'whom', 'when', 'where',
        'why', 'how', 'all', 'each', 'every', 'both', 'few', 'more', 'most',
        'other', 'some', 'such', 'no', 'nor', 'not', 'only', 'own', 'same',
        'so', 'than', 'too', 'very', 'just', 'also', 'now', 'here', 'there',
        'then', 'if', 'else', 'about', 'into', 'through', 'during', 'before',
        'after', 'above', 'below', 'between', 'under', 'again', 'further',
        'once', 'up', 'down', 'out', 'off', 'over', 'any', 'because', 'until',
        'while', 'your', 'their', 'our', 'his', 'her', 'my', 'me', 'him',
        'them', 'us', 'one', 'two', 'first', 'new', 'get', 'like', 'make',
        'see', 'know', 'take', 'come', 'think', 'look', 'want', 'give', 'use',
        'find', 'tell', 'ask', 'work', 'seem', 'feel', 'try', 'leave', 'call',
    }
    
    # Tokenize and clean
    words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())
    
    # Count word frequencies
    word_freq: Dict[str, int] = {}
    for word in words:
        if word not in stopwords:
            word_freq[word] = word_freq.get(word, 0) + 1
    
    # Sort by frequency and return top keywords
    sorted_words = sorted(word_freq.items(), key=lambda x: x[1], reverse=True)
    return [word for word, freq in sorted_words[:num_keywords]]


def is_external_link(url: str, base_domain: str = 'medium.com') -> bool:
    """
    Check if a URL is an external link (not Medium).
    
    Args:
        url: URL to check
        base_domain: Base domain to compare against
        
    Returns:
        True if external, False otherwise
    """
    if not url:
        return False
    
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        
        # Skip empty, javascript, mailto, and anchor links
        if not domain or domain.startswith(('javascript:', 'mailto:')):
            return False
        
        # Check if it's not a Medium domain
        return base_domain not in domain
        
    except Exception:
        return False


def clean_text(text: str) -> str:
    """
    Clean and normalize text content.
    
    Args:
        text: Raw text to clean
        
    Returns:
        Cleaned text
    """
    if not text:
        return ""
    
    # Remove extra whitespace
    text = ' '.join(text.split())
    
    # Remove special characters that might cause CSV issues
    text = text.replace('\r', ' ').replace('\n', ' ')
    
    # Remove multiple spaces
    text = re.sub(r'\s+', ' ', text)
    
    return text.strip()


def validate_url(url: str) -> bool:
    """
    Validate if a URL is properly formatted.
    
    Args:
        url: URL to validate
        
    Returns:
        True if valid, False otherwise
    """
    if not url or not isinstance(url, str):
        return False
    
    try:
        parsed = urlparse(url)
        return all([parsed.scheme in ('http', 'https'), parsed.netloc])
    except Exception:
        return False


def format_reading_time(time_str: str) -> str:
    """
    Normalize reading time string format.
    
    Args:
        time_str: Raw reading time string
        
    Returns:
        Normalized reading time string
    """
    if not time_str:
        return ""
    
    # Clean and normalize
    time_str = time_str.strip().lower()
    
    # Extract number
    match = re.search(r'(\d+)', time_str)
    if match:
        minutes = match.group(1)
        return f"{minutes} min read"
    
    return time_str

