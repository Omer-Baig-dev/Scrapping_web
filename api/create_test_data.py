"""
Helper script to create a smaller test dataset for faster testing.

This creates a subset of the original CSV for quick testing.
"""

import pandas as pd
from pathlib import Path

def create_test_dataset(input_csv: str, output_csv: str, n_samples: int = 1000):
    """
    Create a smaller test dataset from the full CSV.
    
    Args:
        input_csv: Path to full CSV file
        output_csv: Path to save test CSV
        n_samples: Number of articles to include
    """
    print(f"Loading data from: {input_csv}")
    df = pd.read_csv(input_csv)
    
    print(f"Original dataset: {len(df)} articles")
    
    # Take a sample (prefer articles with more claps for better testing)
    df_sorted = df.sort_values('claps', ascending=False)
    df_sample = df_sorted.head(n_samples).copy()
    
    # Also add some random samples for diversity
    df_random = df.sample(min(500, len(df) - n_samples), random_state=42)
    df_combined = pd.concat([df_sample, df_random]).drop_duplicates().head(n_samples)
    
    print(f"Test dataset: {len(df_combined)} articles")
    
    # Save
    output_path = Path(output_csv)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    df_combined.to_csv(output_path, index=False)
    
    print(f"Saved test dataset to: {output_csv}")
    print(f"\nTo use this for testing, update app.py line 88:")
    print(f'  csv_path = "{output_csv}"')

if __name__ == "__main__":
    # Default paths
    input_csv = "../data/2112390scrapping_results.csv"
    output_csv = "data/test_2112390scrapping_results.csv"
    
    # Create test dataset with 1000 articles
    create_test_dataset(input_csv, output_csv, n_samples=1000)
    
    print("\n" + "=" * 60)
    print("Test dataset created successfully!")
    print("=" * 60)
    print("\nNote: For production, use the full dataset.")
    print("This test dataset is only for faster local development.")


