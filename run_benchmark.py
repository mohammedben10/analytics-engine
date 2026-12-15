"""1-Command CLI Runner for Modern Analytics Engine Benchmark.

Executes end-to-end data generation, multi-engine benchmarking (Pandas vs Polars vs DuckDB),
statistical comparison, and automated visualization export.
"""

import argparse
import sys
from pathlib import Path
import pandas as pd
import polars as pl

# Ensure UTF-8 console output on Windows
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


from src.generator import generate_benchmark_data
from src.benchmarks import (
    run_ingestion_benchmarks,
    run_filter_groupby_benchmarks,
    run_join_benchmarks,
)
from src.reporter import print_summary_table, generate_benchmark_chart


def run_pipeline(rows: int = 100_000, iterations: int = 5, output_chart: str = "assets/benchmark_chart.png"):
    data_dir = Path("data")
    data_dir.mkdir(parents=True, exist_ok=True)

    print(f"\n[1/4] Generating synthetic datasets ({rows:,} rows)...")
    files = generate_benchmark_data(num_sales=rows, num_products=50, output_dir=str(data_dir))
    sales_csv = str(files["sales_csv"])
    sales_parquet = str(files["sales_parquet"])
    prod_csv = str(files["products_csv"])
    prod_parquet = str(files["products_parquet"])
    print("      + Datasets ready (CSV & Parquet).")

    print("\n[2/4] Loading in-memory representations for compute tests...")
    sales_df = pd.read_parquet(sales_parquet)
    prod_df = pd.read_parquet(prod_parquet)
    sales_pl = pl.read_parquet(sales_parquet)
    prod_pl = pl.read_parquet(prod_parquet)
    print("      + In-memory frames ready.")

    print(f"\n[3/4] Running benchmarks ({iterations} iterations per workload)...")
    # Workload 1: Ingestion
    ingest_results = run_ingestion_benchmarks(sales_csv, sales_parquet, iterations=iterations)

    # Workload 2: Filter + GroupBy
    filter_results, _ = run_filter_groupby_benchmarks(
        sales_df, sales_pl, sales_parquet, iterations=iterations
    )

    # Workload 3: Join + GroupBy
    join_results, _ = run_join_benchmarks(
        sales_df, prod_df, sales_pl, prod_pl, sales_parquet, prod_parquet, iterations=iterations
    )

    compute_results = filter_results + join_results

    # Report results
    print_summary_table(ingest_results, compute_results, num_rows=rows)

    print("\n[4/4] Exporting benchmark visualization...")
    generate_benchmark_chart(
        ingest_results=ingest_results,
        compute_results=compute_results,
        output_path=output_chart,
        num_rows=rows,
    )
    print("\n[+] Benchmark completed successfully!\n")


def main():
    parser = argparse.ArgumentParser(
        description="Run high-performance benchmarks comparing Pandas, Polars, and DuckDB."
    )
    parser.add_argument(
        "--rows",
        type=int,
        default=100_000,
        help="Number of sales rows to benchmark (e.g. 100000, 1000000)",
    )
    parser.add_argument(
        "--iterations",
        type=int,
        default=5,
        help="Number of iterations to average (default: 5)",
    )
    parser.add_argument(
        "--chart",
        type=str,
        default="assets/benchmark_chart.png",
        help="Path where benchmark chart should be saved",
    )
    args = parser.parse_args()

    run_pipeline(rows=args.rows, iterations=args.iterations, output_chart=args.chart)


if __name__ == "__main__":
    main()
