"""
FastAPI Application

Main API entry point for article search service.
"""

import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional, List

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from data_loader import DataLoader
from model import SimilarityModel
from search_engine import SearchEngine

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global variables for loaded data and model
search_engine: Optional[SearchEngine] = None
model: Optional[SimilarityModel] = None
articles: List[dict] = []


# Pydantic models for request/response
class SearchRequest(BaseModel):
    """Search request model."""
    text: Optional[str] = Field(None, description="Raw text query")
    keywords: Optional[List[str]] = Field(None, description="List of keywords")
    
    class Config:
        json_schema_extra = {
            "example": {
                "text": "machine learning tutorial"
            },
            "example2": {
                "keywords": ["python", "deep learning", "cnn"]
            }
        }


class ArticleResult(BaseModel):
    """Article result model."""
    title: str
    url: str
    claps: int
    similarity: float


class SearchResponse(BaseModel):
    """Search response model."""
    results: List[ArticleResult]


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize data and model on startup, cleanup on shutdown."""
    global search_engine, model, articles
    
    # Startup
    try:
        print("\n" + "=" * 60)
        print("  MEDIUM ARTICLE SEARCH API - STARTING UP")
        print("=" * 60)
        logger.info("Starting API initialization...")
        
        # Determine CSV path
        csv_path = "data/2112390scrapping_results.csv"
        
        # Try multiple path resolutions
        csv_file = Path(csv_path)
        if not csv_file.exists():
            # Try relative to api directory
            csv_file = Path(__file__).parent.parent / csv_path
        if not csv_file.exists():
            # Try absolute path
            csv_file = Path(__file__).parent / csv_path
        
        if not csv_file.exists():
            error_msg = f"CSV file not found: {csv_path}\nTried paths:\n  - {Path(csv_path).absolute()}\n  - {Path(__file__).parent.parent / csv_path}\n  - {Path(__file__).parent / csv_path}"
            print(f"\n[ERROR] {error_msg}")
            raise FileNotFoundError(error_msg)
        
        print(f"\n[STEP 1/4] Loading data from: {csv_file}")
        logger.info(f"Loading data from: {csv_file}")
        
        # Load data
        loader = DataLoader(str(csv_file))
        loader.load()
        articles = loader.get_articles()
        
        print(f"[STEP 1/4] ✓ Loaded {len(articles)} articles")
        logger.info(f"Loaded {len(articles)} articles")
        
        # Initialize model
        print(f"\n[STEP 2/4] Initializing similarity model...")
        print("[INFO] This will download the model (~80MB) if not already cached.")
        logger.info("Initializing similarity model...")
        model = SimilarityModel(model_name="all-MiniLM-L6-v2")
        print("[STEP 2/4] ✓ Model loaded successfully")
        
        # Compute embeddings
        print(f"\n[STEP 3/4] Computing article embeddings...")
        print("[INFO] This is the longest step. Please wait...")
        logger.info("Computing article embeddings (this may take a few minutes)...")
        model.compute_embeddings(articles)
        print("[STEP 3/4] ✓ Embeddings computed")
        
        # Initialize search engine
        print(f"\n[STEP 4/4] Initializing search engine...")
        logger.info("Initializing search engine...")
        search_engine = SearchEngine(model, articles)
        print("[STEP 4/4] ✓ Search engine ready")
        
        print("\n" + "=" * 60)
        print("  API INITIALIZATION COMPLETE!")
        print("=" * 60)
        print(f"✓ {len(articles)} articles loaded and indexed")
        print("✓ API is ready to accept requests")
        print("=" * 60 + "\n")
        logger.info("API initialization complete!")
        
    except KeyboardInterrupt:
        print("\n[WARNING] Startup interrupted by user")
        logger.warning("Startup interrupted by user")
        raise
    except Exception as e:
        error_msg = f"Error during startup: {e}"
        print(f"\n[ERROR] {error_msg}")
        print("\nTroubleshooting:")
        print("1. Check that the CSV file exists at: data/2112390scrapping_results.csv")
        print("2. Ensure you have internet connection (for model download)")
        print("3. Check available disk space and memory")
        logger.error(error_msg, exc_info=True)
        raise
    
    yield  # Application runs here
    
    # Shutdown (if needed)
    logger.info("Shutting down API...")
    print("\n[INFO] API shutting down...")


# Initialize FastAPI app with lifespan
app = FastAPI(
    title="Medium Article Search API",
    description="REST API for searching similar Medium articles using semantic similarity",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify allowed origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/", response_class=HTMLResponse)
async def root():
    """Web interface for article search."""
    html_content = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Medium Article Search</title>
        <style>
            * {{
                margin: 0;
                padding: 0;
                box-sizing: border-box;
            }}
            body {{
                font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                min-height: 100vh;
                padding: 20px;
            }}
            .container {{
                max-width: 1200px;
                margin: 0 auto;
            }}
            .header {{
                text-align: center;
                color: white;
                margin-bottom: 30px;
            }}
            .header h1 {{
                font-size: 2.5em;
                margin-bottom: 10px;
                text-shadow: 2px 2px 4px rgba(0,0,0,0.2);
            }}
            .header p {{
                font-size: 1.1em;
                opacity: 0.9;
            }}
            .search-box {{
                background: white;
                border-radius: 15px;
                padding: 30px;
                box-shadow: 0 10px 40px rgba(0,0,0,0.2);
                margin-bottom: 30px;
            }}
            .tabs {{
                display: flex;
                gap: 10px;
                margin-bottom: 20px;
                border-bottom: 2px solid #e0e0e0;
            }}
            .tab {{
                padding: 12px 24px;
                background: none;
                border: none;
                cursor: pointer;
                font-size: 16px;
                color: #666;
                border-bottom: 3px solid transparent;
                transition: all 0.3s;
            }}
            .tab.active {{
                color: #667eea;
                border-bottom-color: #667eea;
                font-weight: 600;
            }}
            .tab-content {{
                display: none;
            }}
            .tab-content.active {{
                display: block;
            }}
            .form-group {{
                margin-bottom: 20px;
            }}
            .form-group label {{
                display: block;
                margin-bottom: 8px;
                color: #333;
                font-weight: 500;
            }}
            .form-group input, .form-group textarea {{
                width: 100%;
                padding: 12px;
                border: 2px solid #e0e0e0;
                border-radius: 8px;
                font-size: 16px;
                transition: border-color 0.3s;
            }}
            .form-group input:focus, .form-group textarea:focus {{
                outline: none;
                border-color: #667eea;
            }}
            .form-group textarea {{
                min-height: 100px;
                resize: vertical;
            }}
            .keywords-input {{
                display: flex;
                gap: 10px;
                flex-wrap: wrap;
            }}
            .keyword-tag {{
                background: #667eea;
                color: white;
                padding: 6px 12px;
                border-radius: 20px;
                display: flex;
                align-items: center;
                gap: 8px;
                font-size: 14px;
            }}
            .keyword-tag .remove {{
                cursor: pointer;
                font-weight: bold;
            }}
            .search-btn {{
                background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                color: white;
                border: none;
                padding: 14px 32px;
                font-size: 18px;
                border-radius: 8px;
                cursor: pointer;
                width: 100%;
                font-weight: 600;
                transition: transform 0.2s, box-shadow 0.2s;
            }}
            .search-btn:hover {{
                transform: translateY(-2px);
                box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
            }}
            .search-btn:active {{
                transform: translateY(0);
            }}
            .search-btn:disabled {{
                opacity: 0.6;
                cursor: not-allowed;
            }}
            .results {{
                background: white;
                border-radius: 15px;
                padding: 30px;
                box-shadow: 0 10px 40px rgba(0,0,0,0.2);
                display: none;
            }}
            .results.show {{
                display: block;
            }}
            .results-header {{
                margin-bottom: 20px;
                color: #333;
            }}
            .result-item {{
                border: 1px solid #e0e0e0;
                border-radius: 10px;
                padding: 20px;
                margin-bottom: 15px;
                transition: all 0.3s;
            }}
            .result-item:hover {{
                box-shadow: 0 5px 15px rgba(0,0,0,0.1);
                transform: translateY(-2px);
            }}
            .result-title {{
                font-size: 1.3em;
                color: #333;
                margin-bottom: 10px;
            }}
            .result-title a {{
                color: #667eea;
                text-decoration: none;
            }}
            .result-title a:hover {{
                text-decoration: underline;
            }}
            .result-meta {{
                display: flex;
                gap: 20px;
                color: #666;
                font-size: 0.9em;
            }}
            .result-meta span {{
                display: flex;
                align-items: center;
                gap: 5px;
            }}
            .similarity-badge {{
                background: #667eea;
                color: white;
                padding: 4px 12px;
                border-radius: 12px;
                font-size: 0.85em;
                font-weight: 600;
            }}
            .loading {{
                text-align: center;
                padding: 40px;
                color: #666;
            }}
            .spinner {{
                border: 4px solid #f3f3f3;
                border-top: 4px solid #667eea;
                border-radius: 50%;
                width: 40px;
                height: 40px;
                animation: spin 1s linear infinite;
                margin: 0 auto 20px;
            }}
            @keyframes spin {{
                0% {{ transform: rotate(0deg); }}
                100% {{ transform: rotate(360deg); }}
            }}
            .error {{
                background: #fee;
                color: #c33;
                padding: 15px;
                border-radius: 8px;
                margin-bottom: 20px;
                border: 1px solid #fcc;
            }}
            .api-info {{
                text-align: center;
                margin-top: 20px;
                color: white;
                opacity: 0.8;
            }}
            .api-info a {{
                color: white;
                text-decoration: underline;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="header">
                <h1>🔍 Medium Article Search</h1>
                <p>Search through {len(articles) if articles else 0:,} articles using semantic similarity</p>
            </div>
            
            <div class="search-box">
                <div class="tabs">
                    <button class="tab active" onclick="switchTab('text')">Search by Text</button>
                    <button class="tab" onclick="switchTab('keywords')">Search by Keywords</button>
                </div>
                
                <div id="text-tab" class="tab-content active">
                    <div class="form-group">
                        <label for="search-text">Enter your search query:</label>
                        <textarea id="search-text" placeholder="e.g., machine learning tutorial for beginners"></textarea>
                    </div>
                </div>
                
                <div id="keywords-tab" class="tab-content">
                    <div class="form-group">
                        <label for="keyword-input">Enter keywords (press Enter to add):</label>
                        <input type="text" id="keyword-input" placeholder="e.g., python, deep learning, neural networks" onkeypress="addKeyword(event)">
                        <div id="keywords-list" class="keywords-input" style="margin-top: 10px;"></div>
                    </div>
                </div>
                
                <button class="search-btn" onclick="performSearch()">Search Articles</button>
            </div>
            
            <div id="results" class="results">
                <div class="results-header">
                    <h2>Search Results</h2>
                </div>
                <div id="results-content"></div>
            </div>
            
            <div class="api-info">
                <p>API Status: <strong>Healthy</strong> | <a href="/docs" target="_blank">API Documentation</a> | <a href="/health" target="_blank">Health Check</a></p>
            </div>
        </div>
        
        <script>
            let keywords = [];
            
            function switchTab(tab) {{
                document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
                document.querySelectorAll('.tab-content').forEach(c => c.classList.remove('active'));
                
                if (tab === 'text') {{
                    document.querySelector('.tab').classList.add('active');
                    document.getElementById('text-tab').classList.add('active');
                }} else {{
                    document.querySelectorAll('.tab')[1].classList.add('active');
                    document.getElementById('keywords-tab').classList.add('active');
                }}
            }}
            
            function addKeyword(event) {{
                if (event.key === 'Enter') {{
                    event.preventDefault();
                    const input = document.getElementById('keyword-input');
                    const keyword = input.value.trim();
                    if (keyword && !keywords.includes(keyword)) {{
                        keywords.push(keyword);
                        updateKeywordsDisplay();
                        input.value = '';
                    }}
                }}
            }}
            
            function removeKeyword(keyword) {{
                keywords = keywords.filter(k => k !== keyword);
                updateKeywordsDisplay();
            }}
            
            function updateKeywordsDisplay() {{
                const container = document.getElementById('keywords-list');
                container.innerHTML = keywords.map(k => `
                    <div class="keyword-tag">
                        ${{k}}
                        <span class="remove" onclick="removeKeyword('${{k}}')">×</span>
                    </div>
                `).join('');
            }}
            
            async function performSearch() {{
                const resultsDiv = document.getElementById('results');
                const resultsContent = document.getElementById('results-content');
                const searchBtn = document.querySelector('.search-btn');
                
                // Get active tab
                const isTextTab = document.getElementById('text-tab').classList.contains('active');
                
                let requestBody = {{}};
                if (isTextTab) {{
                    const text = document.getElementById('search-text').value.trim();
                    if (!text) {{
                        alert('Please enter a search query');
                        return;
                    }}
                    requestBody.text = text;
                }} else {{
                    if (keywords.length === 0) {{
                        alert('Please add at least one keyword');
                        return;
                    }}
                    requestBody.keywords = keywords;
                }}
                
                // Show loading
                searchBtn.disabled = true;
                searchBtn.textContent = 'Searching...';
                resultsDiv.classList.add('show');
                resultsContent.innerHTML = `
                    <div class="loading">
                        <div class="spinner"></div>
                        <p>Searching articles...</p>
                    </div>
                `;
                
                try {{
                    const response = await fetch('/search', {{
                        method: 'POST',
                        headers: {{
                            'Content-Type': 'application/json',
                        }},
                        body: JSON.stringify(requestBody)
                    }});
                    
                    if (!response.ok) {{
                        const error = await response.json();
                        throw new Error(error.detail || 'Search failed');
                    }}
                    
                    const data = await response.json();
                    displayResults(data.results);
                }} catch (error) {{
                    resultsContent.innerHTML = `
                        <div class="error">
                            <strong>Error:</strong> ${{error.message}}
                        </div>
                    `;
                }} finally {{
                    searchBtn.disabled = false;
                    searchBtn.textContent = 'Search Articles';
                }}
            }}
            
            function displayResults(results) {{
                const resultsContent = document.getElementById('results-content');
                
                if (results.length === 0) {{
                    resultsContent.innerHTML = '<p>No results found.</p>';
                    return;
                }}
                
                resultsContent.innerHTML = results.map(result => `
                    <div class="result-item">
                        <div class="result-title">
                            <a href="${{result.url}}" target="_blank">${{result.title}}</a>
                        </div>
                        <div class="result-meta">
                            <span>👏 ${{result.claps.toLocaleString()}} claps</span>
                            <span class="similarity-badge">${{(result.similarity * 100).toFixed(1)}}% match</span>
                        </div>
                    </div>
                `).join('');
            }}
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.get("/api/health")
async def api_health():
    """Health check endpoint (JSON)."""
    return {
        "message": "API is running.",
        "status": "healthy",
        "articles_loaded": len(articles) if articles else 0
    }


@app.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    """
    Search for similar articles.
    
    Accepts either:
    - text: Raw text query
    - keywords: List of keywords
    
    Returns top 10 articles ranked by similarity and claps.
    """
    global search_engine
    
    if search_engine is None:
        raise HTTPException(status_code=503, detail="Search engine not initialized")
    
    # Validate input
    if not request.text and not request.keywords:
        raise HTTPException(
            status_code=400, 
            detail="Either 'text' or 'keywords' must be provided"
        )
    
    if request.keywords and len(request.keywords) == 0:
        raise HTTPException(
            status_code=400,
            detail="Keywords list cannot be empty"
        )
    
    try:
        # Perform search
        results = search_engine.search(
            text=request.text,
            keywords=request.keywords,
            top_k=10
        )
        
        return SearchResponse(results=results)
        
    except Exception as e:
        logger.error(f"Search error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Search failed: {str(e)}")


@app.get("/health")
async def health():
    """Detailed health check."""
    return {
        "status": "healthy",
        "articles_loaded": len(articles) if articles else 0,
        "model_loaded": model is not None,
        "search_engine_ready": search_engine is not None
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

