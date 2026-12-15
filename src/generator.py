"""Synthetic Data Generator for Analytics Engine Benchmarks.

Generates realistic sales and product reference datasets in both CSV and Parquet formats.
"""

from pathlib import Path
import argparse
import sys
import numpy as np
import pandas as pd

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass



def generate_benchmark_data(
    num_sales: int = 100_000,
    num_products: int = 50,
    output_dir: str = ".",
    seed: int = 42,
) -> dict[str, Path]:
    """Generate sales and product reference datasets.

    Args:
        num_sales: Number of sales records to generate.
        num_products: Number of unique products to generate.
        output_dir: Directory where CSV and Parquet files will be saved.
        seed: Random seed for deterministic reproducibility.

    Returns:
        Dictionary mapping file type labels to their output Path objects.
    """
    np.random.seed(seed)
    out_path = Path(output_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    # 1. Product Reference Data
    categories = ["Electronics", "Clothing", "Food", "Toys", "Home"]
    products_df = pd.DataFrame(
        {
            "product_id": np.arange(1, num_products + 1),
            "category": np.random.choice(categories, num_products),
            "price_tier": np.random.choice(["Budget", "Standard", "Premium"], num_products),
        }
    )

    prod_csv = out_path / "products_ref.csv"
    prod_parquet = out_path / "products_ref.parquet"
    products_df.to_csv(prod_csv, index=False)
    products_df.to_parquet(prod_parquet, index=False)

    # 2. Sales Transaction Data
    regions = ["North", "South", "East", "West"]
    sales_df = pd.DataFrame(
        {
            "product_id": np.random.randint(1, num_products + 1, num_sales),
            "sale_amount": np.random.uniform(5.0, 500.0, num_sales).round(2),
            "region": np.random.choice(regions, num_sales),
        }
    )

    sales_csv = out_path / "sales.csv"
    sales_parquet = out_path / "sales.parquet"
    sales_df.to_csv(sales_csv, index=False)
    sales_df.to_parquet(sales_parquet, index=False)

    return {
        "sales_csv": sales_csv,
        "sales_parquet": sales_parquet,
        "products_csv": prod_csv,
        "products_parquet": prod_parquet,
    }


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic data for analytics benchmarking.")
    parser.add_argument("--rows", type=int, default=100_000, help="Number of sales rows (default: 100,000)")
    parser.add_argument("--products", type=int, default=50, help="Number of products (default: 50)")
    parser.add_argument("--output-dir", type=str, default=".", help="Directory to save data files")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducibility")
    args = parser.parse_args()

    print(f"Generating {args.rows:,} sales rows and {args.products} products...")
    files = generate_benchmark_data(
        num_sales=args.rows,
        num_products=args.products,
        output_dir=args.output_dir,
        seed=args.seed,
    )
    for label, path in files.items():
        size_mb = path.stat().st_size / (1024 * 1024)
        print(f"  ✓ {label}: {path.name} ({size_mb:.2f} MB)")
    print("Data generation complete!")


if __name__ == "__main__":
    main()
