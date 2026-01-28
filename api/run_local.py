"""
Quick start script for local development.

This script starts the API server with proper configuration.
"""

import uvicorn

if __name__ == "__main__":
    print("=" * 60)
    print("Starting Medium Article Search API")
    print("=" * 60)
    print("API will be available at: http://localhost:8000")
    print("API Documentation: http://localhost:8000/docs")
    print("=" * 60)
    print()
    print("⚠️  IMPORTANT: First startup will take 5-10 minutes!")
    print()
    print("The startup process includes:")
    print("  1. Loading CSV data (~30 seconds)")
    print("  2. Downloading SentenceTransformer model (~1-2 minutes)")
    print("     (Only on first run, cached afterwards)")
    print("  3. Computing embeddings for all articles (~3-5 minutes)")
    print("     (This is the longest step - please be patient!)")
    print()
    print("💡 TIP: Do NOT interrupt the startup process!")
    print("   The embeddings computation shows progress updates.")
    print("   Wait for 'API INITIALIZATION COMPLETE!' message.")
    print("=" * 60)
    print()
    print("Starting server...")
    print()
    
    try:
        uvicorn.run(
            "app:app",
            host="0.0.0.0",
            port=8000,
            reload=False,  
            log_level="info"
        )
    except KeyboardInterrupt:
        print("\n\n[INFO] Server stopped by user")
    except Exception as e:
        print(f"\n[ERROR] Server error: {e}")
        raise

