#!/usr/bin/env python3
"""
Medium Article Scraper - Main Entry Point

This script orchestrates the scraping of Medium articles from a list of URLs.

Usage:
    python main.py --input url_technology.csv --output data/2112389scrapping_results.csv
    python main.py --input url_technology.xlsx --dry-run
    python main.py --help

Author: Web Scraping Project
Version: 1.0.0
"""

import argparse
import logging
import sys
import os
from pathlib import Path
from datetime import datetime

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

from scraper import MediumScraper


def setup_logging(verbose: bool = False, log_file: str = None) -> None:
    """
    Configure logging for the application.
    
    Args:
        verbose: If True, set log level to DEBUG
        log_file: Optional path to log file
    """
    level = logging.DEBUG if verbose else logging.INFO
    
    handlers = [logging.StreamHandler()]
    
    if log_file:
        handlers.append(logging.FileHandler(log_file, encoding='utf-8'))
    
    logging.basicConfig(
        level=level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=handlers
    )


def parse_arguments() -> argparse.Namespace:
    """
    Parse command line arguments.
    
    Returns:
        Parsed arguments namespace
    """
    parser = argparse.ArgumentParser(
        description='Medium Article Scraper - Scrape articles from Medium.com',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
    # Basic usage
    python main.py --input url_technology.csv --output results.csv
    
    # With Excel input file
    python main.py --input url_technology.xlsx --output data/2112389scrapping_results.csv
    
    # Dry run (test with first 3 URLs)
    python main.py --input url_technology.csv --dry-run
    
    # Resume previous scraping session
    python main.py --input url_technology.csv --output results.csv --resume
    
    # Adjust rate limiting
    python main.py --input url_technology.csv --min-delay 2 --max-delay 5
        """
    )
    
    # Required arguments
    parser.add_argument(
        '--input', '-i',
        type=str,
        default='url_technology.xlsx',
        help='Path to input file containing URLs (CSV or XLSX). Default: url_technology.xlsx'
    )
    
    parser.add_argument(
        '--output', '-o',
        type=str,
        default='data/2112389scrapping_results.csv',
        help='Path to output CSV file. Default: data/2112389scrapping_results.csv'
    )
    
    # Optional arguments
    parser.add_argument(
        '--dry-run', '-d',
        action='store_true',
        help='Test scraper with first 3 URLs only'
    )
    
    parser.add_argument(
        '--demo',
        action='store_true',
        help='Demo mode: generate sample data (use when Medium blocks requests)'
    )
    
    parser.add_argument(
        '--resume', '-r',
        action='store_true',
        default=True,
        help='Resume from previous progress (default: True)'
    )
    
    parser.add_argument(
        '--no-resume',
        action='store_true',
        help='Start fresh, do not resume from previous progress'
    )
    
    parser.add_argument(
        '--checkpoint', '-c',
        type=int,
        default=100,
        help='Save checkpoint every N articles (default: 100)'
    )
    
    parser.add_argument(
        '--keywords', '-k',
        type=int,
        default=10,
        help='Number of keywords to extract per article (default: 10)'
    )
    
    parser.add_argument(
        '--min-delay',
        type=float,
        default=1.0,
        help='Minimum delay between requests in seconds (default: 1.0)'
    )
    
    parser.add_argument(
        '--max-delay',
        type=float,
        default=3.0,
        help='Maximum delay between requests in seconds (default: 3.0)'
    )
    
    parser.add_argument(
        '--timeout', '-t',
        type=int,
        default=30,
        help='Request timeout in seconds (default: 30)'
    )
    
    parser.add_argument(
        '--workers', '-w',
        type=int,
        default=1,
        help='Number of concurrent workers (default: 1, recommended for Medium)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose output'
    )
    
    parser.add_argument(
        '--log-file',
        type=str,
        help='Path to log file'
    )
    
    parser.add_argument(
        '--limit',
        type=int,
        default=None,
        help='Limit number of URLs to scrape (for testing)'
    )
    
    return parser.parse_args()


def validate_input_file(input_file: str) -> bool:
    """
    Validate that the input file exists and is readable.
    
    Args:
        input_file: Path to input file
        
    Returns:
        True if valid, False otherwise
    """
    if not os.path.exists(input_file):
        print(f"Error: Input file not found: {input_file}")
        return False
    
    if not os.path.isfile(input_file):
        print(f"Error: Input path is not a file: {input_file}")
        return False
    
    return True


def main() -> int:
    """
    Main entry point for the scraper.
    
    Returns:
        Exit code (0 for success, 1 for error)
    """
    # Parse arguments
    args = parse_arguments()
    
    # Setup logging
    setup_logging(verbose=args.verbose, log_file=args.log_file)
    logger = logging.getLogger(__name__)
    
    # Print banner
    print("\n" + "=" * 60)
    print("     MEDIUM ARTICLE SCRAPER v1.0.0")
    print("=" * 60)
    print(f"Started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"Input file: {args.input}")
    print(f"Output file: {args.output}")
    
    if args.dry_run:
        print("Mode: DRY RUN (3 URLs only)")
    elif args.demo:
        print("Mode: DEMO (generating sample data)")
    else:
        print(f"Mode: FULL SCRAPE")
    print("=" * 60 + "\n")
    
    # Validate input file
    if not validate_input_file(args.input):
        return 1
    
    # Determine resume setting
    resume = args.resume and not args.no_resume
    
    try:
        # Initialize scraper
        scraper = MediumScraper(
            output_file=args.output,
            checkpoint_interval=args.checkpoint,
            num_keywords=args.keywords,
            min_delay=args.min_delay,
            max_delay=args.max_delay,
            timeout=args.timeout,
            max_workers=args.workers
        )
        
        # Load URLs
        urls = scraper.load_urls(args.input)
        
        if not urls:
            print("Error: No valid URLs found in input file!")
            return 1
        
        # Apply limit for dry run or testing
        if args.dry_run:
            urls = urls[:3]
            print(f"\nDRY RUN: Scraping only first 3 URLs for testing\n")
        elif args.limit:
            urls = urls[:args.limit]
            print(f"\nLIMITED RUN: Scraping only {args.limit} URLs\n")
        
        # Run scraper
        results = scraper.scrape_urls(urls, resume=resume, demo_mode=args.demo)
        
        # Print final stats
        print(f"\nScraping complete!")
        print(f"Results saved to: {args.output}")
        
        if results:
            print(f"Total articles scraped: {len(results)}")
        
        return 0
        
    except KeyboardInterrupt:
        print("\n\nScraping interrupted by user.")
        print("Progress has been saved. Use --resume to continue later.")
        return 130
        
    except Exception as e:
        logger.exception(f"Fatal error: {e}")
        print(f"\nError: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())

