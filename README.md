# Medium Article Scraper

A robust, production-ready Python scraper for Medium articles. Designed to handle 58,000+ URLs efficiently with comprehensive error handling, progress tracking, and automatic checkpointing.

## Features

- ✅ **Robust Request Handling**: Automatic retries, timeouts, and random delays
- ✅ **User-Agent Rotation**: Rotates between multiple User-Agents to avoid detection
- ✅ **Progress Tracking**: Visual progress bar with tqdm
- ✅ **Checkpoint Saving**: Automatically saves progress every N articles
- ✅ **Resume Support**: Can resume from previous scraping session
- ✅ **Keyword Extraction**: Automatic keyword extraction using RAKE algorithm
- ✅ **Clean Output**: Well-formatted CSV output using pandas
- ✅ **Modular Design**: Easy to extend and customize
- ✅ **CLI Support**: Full command-line interface with many options

## Project Structure

```
project/
├── scraper/
│   ├── __init__.py         # Package initialization
│   ├── scraper.py          # Main scraping logic
│   ├── parser.py           # Medium HTML parsing functions
│   └── utils.py            # Helpers: request retry, keyword extraction
├── data/
│   ├── url_technology.csv  # Input URLs (or .xlsx)
│   └── 2112389scrapping_results.csv  # Output results
├── main.py                 # Entry point - runs entire scraper
├── requirements.txt        # Python dependencies
└── README.md               # This file
```

## Installation

### 1. Clone/Download the project

### 2. Create a virtual environment (recommended)

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Download NLTK data (required for keyword extraction)

```python
import nltk
nltk.download('punkt')
nltk.download('stopwords')
nltk.download('punkt_tab')
```

Or run this command:
```bash
python -c "import nltk; nltk.download('punkt'); nltk.download('stopwords'); nltk.download('punkt_tab')"
```

## Usage

### Basic Usage

```bash
# Run with default settings
python main.py --input url_technology.xlsx --output data/2112389scrapping_results.csv

# Or simply (uses defaults)
python main.py
```

### Test with Dry Run

```bash
# Test with first 3 URLs only
python main.py --input url_technology.xlsx --dry-run
```

### Resume Previous Session

```bash
# Resume from where you left off (enabled by default)
python main.py --input url_technology.xlsx --resume

# Start fresh (ignore previous progress)
python main.py --input url_technology.xlsx --no-resume
```

### Advanced Options

```bash
# Full command with all options
python main.py \
    --input url_technology.xlsx \
    --output data/2112389scrapping_results.csv \
    --checkpoint 50 \
    --keywords 15 \
    --min-delay 2.0 \
    --max-delay 5.0 \
    --timeout 45 \
    --verbose \
    --log-file scraping.log
```

### Command Line Options

| Option | Short | Default | Description |
|--------|-------|---------|-------------|
| `--input` | `-i` | `url_technology.xlsx` | Input file path (CSV or XLSX) |
| `--output` | `-o` | `data/2112389scrapping_results.csv` | Output CSV file path |
| `--dry-run` | `-d` | False | Test with first 3 URLs only |
| `--resume` | `-r` | True | Resume from previous progress |
| `--no-resume` | | False | Start fresh, ignore previous progress |
| `--checkpoint` | `-c` | 100 | Save every N articles |
| `--keywords` | `-k` | 10 | Number of keywords to extract |
| `--min-delay` | | 1.0 | Minimum delay between requests (seconds) |
| `--max-delay` | | 3.0 | Maximum delay between requests (seconds) |
| `--timeout` | `-t` | 30 | Request timeout (seconds) |
| `--workers` | `-w` | 1 | Concurrent workers (1 recommended) |
| `--verbose` | `-v` | False | Enable verbose output |
| `--log-file` | | None | Path to log file |
| `--limit` | | None | Limit number of URLs (for testing) |

## Output Format

The scraper extracts and saves the following fields for each article:

| Field | Description |
|-------|-------------|
| `url` | Original article URL |
| `title` | Article title |
| `subtitle` | Article subtitle/description |
| `content` | Full article text content |
| `image_count` | Number of images in the article |
| `image_urls` | Comma-separated list of image URLs |
| `external_link_count` | Number of external links |
| `author_name` | Author's name |
| `author_url` | Author's profile URL |
| `claps` | Number of claps (converted from "5K" → 5000) |
| `reading_time` | Estimated reading time |
| `keywords` | Auto-extracted keywords |
| `scraped_at` | Timestamp of when the article was scraped |

## Using as a Library

You can also use the scraper programmatically:

```python
from scraper import MediumScraper, scrape_single_url, scrape_url_list

# Option 1: Scrape a single URL
result = scrape_single_url('https://medium.com/@author/article-slug')
print(result)

# Option 2: Scrape a list of URLs
urls = [
    'https://medium.com/@author/article-1',
    'https://medium.com/@author/article-2',
]
results_df = scrape_url_list(urls, output_file='my_results.csv')

# Option 3: Use MediumScraper class directly
scraper = MediumScraper(
    output_file='results.csv',
    checkpoint_interval=50,
    min_delay=2.0,
    max_delay=4.0
)

# Load URLs from file
urls = scraper.load_urls('my_urls.csv')

# Scrape all URLs
scraper.scrape_urls(urls, resume=True)
```

## Adding New URLs

### Method 1: Add to existing input file

Simply add new URLs to your `url_technology.csv` or `url_technology.xlsx` file. The scraper will automatically skip already-scraped URLs when resuming.

### Method 2: Create a new input file

```bash
python main.py --input new_urls.csv --output new_results.csv
```

### Method 3: Programmatically

```python
from scraper import MediumScraper

scraper = MediumScraper(output_file='results.csv')
new_urls = ['https://medium.com/new-article-1', 'https://medium.com/new-article-2']
scraper.scrape_urls(new_urls, resume=True)  # Will append to existing results
```

## Handling Large-Scale Scraping (58,000+ URLs)

For scraping at scale:

1. **Use checkpoints**: The scraper saves progress every 100 articles by default
2. **Resume on failure**: If the script crashes, simply run it again with `--resume`
3. **Adjust delays**: Increase delays to avoid rate limiting:
   ```bash
   python main.py --min-delay 2.0 --max-delay 5.0
   ```
4. **Monitor progress**: Use `--verbose` for detailed logging
5. **Use log files**: Save logs for debugging:
   ```bash
   python main.py --log-file scraping.log
   ```

## Troubleshooting

### Common Issues

1. **Medium Blocking Requests (403 errors)**
   Medium has strong anti-bot protection (Cloudflare). If you get 403 errors:
   - Use `--demo` mode to test the scraper with sample data
   - Consider using a residential proxy service
   - Use Selenium/Playwright with a real browser
   - Add longer delays: `--min-delay 5.0 --max-delay 10.0`
   
   ```bash
   # Demo mode for testing
   python main.py --input url_technology.xlsx --demo --dry-run
   ```

2. **Rate Limiting (429 errors)**
   - Increase delay: `--min-delay 3.0 --max-delay 6.0`
   - Use single worker: `--workers 1`

3. **Timeout Errors**
   - Increase timeout: `--timeout 60`

4. **Memory Issues with Large Datasets**
   - Reduce checkpoint interval: `--checkpoint 50`
   - Process in batches using `--limit`

5. **NLTK Data Not Found**
   ```python
   import nltk
   nltk.download('punkt')
   nltk.download('stopwords')
   nltk.download('punkt_tab')
   ```

### Getting Help

```bash
python main.py --help
```

## Performance Tips

- Medium may rate-limit aggressive scraping. Using default delays (1-3 seconds) is recommended
- The scraper saves checkpoints, so long-running jobs can be safely interrupted
- For 58,000 URLs with 2-second average delay, expect ~32 hours runtime

## License

This project is for educational purposes. Please respect Medium's Terms of Service and robots.txt when scraping.

## Version History

- **v1.0.0** - Initial release with full feature set

