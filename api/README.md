# Medium Article Search API

A REST API for searching similar Medium articles using semantic similarity with SentenceTransformer embeddings.

## Features

- **Semantic Search**: Uses SentenceTransformer (`all-MiniLM-L6-v2`) for high-quality text embeddings
- **Smart Ranking**: Combines similarity score with article claps using weighted scoring
- **Flexible Queries**: Accepts either raw text or keyword lists
- **Fast Performance**: Pre-computed embeddings for instant search results

## API Endpoints

### GET `/`
Health check endpoint.

**Response:**
```json
{
  "message": "API is running.",
  "status": "healthy",
  "articles_loaded": 58098
}
```

### POST `/search`
Search for similar articles.

**Request Body:**
```json
{
  "text": "machine learning tutorial"
}
```

OR

```json
{
  "keywords": ["python", "deep learning", "cnn"]
}
```

**Response:**
```json
{
  "results": [
    {
      "title": "Building Scalable Web Applications",
      "url": "https://medium.com/...",
      "claps": 1200,
      "similarity": 0.89
    }
  ]
}
```

## Local Development

### Prerequisites
- Python 3.8+
- pip

### Installation

1. **Navigate to the api directory:**
```bash
cd api
```

2. **Create a virtual environment (recommended):**
```bash
python -m venv venv
```

3. **Activate virtual environment:**
   - Windows: `venv\Scripts\activate`
   - Linux/Mac: `source venv/bin/activate`

4. **Install dependencies:**
```bash
pip install -r requirements.txt
```

5. **Ensure CSV file is in the correct location:**
   - The CSV file should be at: `../data/2112390scrapping_results.csv` (relative to api directory)
   - Or place it in the `api` directory and update the path in `app.py`

6. **Run the API:**

   **Option A: Using the run script (recommended):**
   ```bash
   python run_local.py
   ```

   **Option B: Using uvicorn directly:**
   ```bash
   uvicorn app:app --host 0.0.0.0 --port 8000 --reload
   ```

   **Option C: Using app.py:**
   ```bash
   python app.py
   ```

7. **Test the API:**
   
   **Option A: Using the test script:**
   ```bash
   # In a new terminal
   python test_api.py
   ```
   
   **Option B: Using curl:**
   ```bash
   # Health check
   curl http://localhost:8000/
   
   # Search with text
   curl -X POST "http://localhost:8000/search" \
     -H "Content-Type: application/json" \
     -d '{"text": "machine learning"}'
   
   # Search with keywords
   curl -X POST "http://localhost:8000/search" \
     -H "Content-Type: application/json" \
     -d '{"keywords": ["python", "deep learning"]}'
   ```
   
   **Option C: Using browser:**
   - API docs (Swagger UI): http://localhost:8000/docs
   - Alternative docs (ReDoc): http://localhost:8000/redoc
   - Health check: http://localhost:8000/

## Deployment to Render.com

### Step 1: Prepare Your Project

1. **Ensure your project structure:**
```
project/
├── api/
│   ├── app.py
│   ├── model.py
│   ├── search_engine.py
│   ├── data_loader.py
│   ├── requirements.txt
│   └── README.md
├── data/
│   └── 2112390scrapping_results.csv
└── README.md (optional)
```

### Step 2: Create a Render Account

1. Go to [render.com](https://render.com)
2. Sign up for a free account
3. Verify your email

### Step 3: Create a New Web Service

1. **Click "New +" → "Web Service"**

2. **Connect your repository:**
   - Connect GitHub/GitLab/Bitbucket
   - Select your repository
   - Or use "Public Git repository" and paste your repo URL

3. **Configure the service:**

   **Name:** `medium-article-search-api` (or your preferred name)

   **Environment:** `Python 3`

   **Region:** Choose closest to you (e.g., `Oregon (US West)`)

   **Branch:** `main` (or your default branch)

   **Root Directory:** `api` (if your API code is in the `api` folder)

   **Build Command:**
   ```bash
   pip install -r requirements.txt
   ```

   **Start Command:**
   ```bash
   uvicorn app:app --host 0.0.0.0 --port $PORT
   ```

   **Note:** Render automatically sets the `$PORT` environment variable.

### Step 4: Upload CSV File

**Option A: Include CSV in Git Repository (Recommended for small files)**
- Commit the CSV file to your repository
- Ensure it's in the `data/` directory relative to your project root
- Update the path in `app.py` if needed

**Option B: Use Render Disk (For large files)**
1. After deployment, go to your service settings
2. Enable "Persistent Disk"
3. Upload CSV via SSH or use a file upload script
4. Update the CSV path in your code

**Option C: Use External Storage (Best for production)**
- Upload CSV to AWS S3, Google Cloud Storage, or similar
- Update `data_loader.py` to fetch from URL
- Add credentials as environment variables

### Step 5: Environment Variables (Optional)

If you need to configure paths or settings:

1. Go to your service → **Environment**
2. Add variables:
   - `CSV_PATH`: Path to your CSV file
   - `MODEL_NAME`: SentenceTransformer model name (default: `all-MiniLM-L6-v2`)

### Step 6: Deploy

1. Click **"Create Web Service"**
2. Render will:
   - Clone your repository
   - Install dependencies
   - Start your API
3. Wait for deployment (first deployment takes 5-10 minutes due to model download)

### Step 7: Verify Deployment

1. **Check logs:**
   - Go to your service → **Logs**
   - Look for "Application startup complete"

2. **Test the API:**
   - Your API URL: `https://your-service-name.onrender.com`
   - Health check: `https://your-service-name.onrender.com/`
   - API docs: `https://your-service-name.onrender.com/docs`

3. **Test search:**
```bash
curl -X POST "https://your-service-name.onrender.com/search" \
  -H "Content-Type: application/json" \
  -d '{"text": "machine learning"}'
```

## Important Notes

### Free Tier Limitations

- **Spinning down**: Free services spin down after 15 minutes of inactivity
- **First request**: May take 30-60 seconds to wake up
- **Memory**: 512MB RAM limit (should be sufficient for this API)
- **CPU**: Shared CPU (may be slower during peak times)

### Performance Optimization

1. **Model Loading**: The model loads on startup (takes 1-2 minutes)
2. **Embeddings**: Pre-computed on startup (takes 2-5 minutes for 58K articles)
3. **Total startup time**: 5-10 minutes for first deployment

### Troubleshooting

**Issue: CSV file not found**
- Check the path in `app.py` (line ~60)
- Ensure CSV is committed to repository
- Check Root Directory setting in Render

**Issue: Out of memory**
- Reduce number of articles loaded
- Use a smaller model (e.g., `all-MiniLM-L6-v2` is already small)
- Consider upgrading to paid plan

**Issue: Slow startup**
- Normal for first deployment (model + embeddings)
- Subsequent deployments are faster (cached model)

**Issue: Service keeps spinning down**
- Use a monitoring service (e.g., UptimeRobot) to ping your API every 10 minutes
- Or upgrade to paid plan for always-on service

## Alternative Deployment: Railway.app

### Quick Setup

1. Go to [railway.app](https://railway.app)
2. Sign up with GitHub
3. Click "New Project" → "Deploy from GitHub repo"
4. Select your repository
5. Railway auto-detects Python and installs dependencies
6. Set start command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
7. Upload CSV via Railway's file system or include in repo

## Alternative Deployment: Deta.sh

1. Install Deta CLI: `npm i -g deta`
2. Login: `deta login`
3. Create micro: `deta new --python`
4. Copy API files to `.deta` directory
5. Deploy: `deta deploy`
6. Upload CSV via Deta Drive or include in deployment

## API Documentation

Once deployed, visit:
- **Swagger UI**: `https://your-api-url/docs`
- **ReDoc**: `https://your-api-url/redoc`

## License

This project is part of an academic assignment.

