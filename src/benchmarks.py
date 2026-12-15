"""Core benchmark suites comparing Pandas, Polars, and DuckDB.

Tests 3 fundamental analytical workloads:
1. File Ingestion (CSV vs Parquet)
2. Filter & GroupBy Aggregation
3. Relational Join & Aggregation
"""

import time
from dataclasses import dataclass
from typing import Any, Callable
import duckdb
import pandas as pd
import polars as pl


@dataclass
class BenchmarkResult:
    engine: str
    workload: str
    duration_ms: float
    result_data: Any = None


def time_execution(fn: Callable[[], Any], iterations: int = 3, warmup: int = 1) -> tuple[float, Any]:
    """Execute a function multiple times and return the average elapsed time in ms and the output."""
    for _ in range(warmup):
        fn()

    times = []
    result = None
    for _ in range(iterations):
        t0 = time.perf_counter()
        result = fn()
        t1 = time.perf_counter()
        times.append((t1 - t0) * 1000.0)

    avg_ms = sum(times) / len(times)
    return avg_ms, result


# ---------------------------------------------------------
# Workload 1: File Ingestion (CSV vs Parquet)
# ---------------------------------------------------------
def run_ingestion_benchmarks(
    csv_file: str, parquet_file: str, iterations: int = 3
) -> list[BenchmarkResult]:
    """Compare CSV and Parquet ingestion times across engines."""
    results = []

    # Pandas
    ms_pd_csv, _ = time_execution(lambda: pd.read_csv(csv_file), iterations)
    ms_pd_pq, _ = time_execution(lambda: pd.read_parquet(parquet_file), iterations)
    results.append(BenchmarkResult("Pandas", "Ingest CSV", ms_pd_csv))
    results.append(BenchmarkResult("Pandas", "Ingest Parquet", ms_pd_pq))

    # Polars
    ms_pl_csv, _ = time_execution(lambda: pl.read_csv(csv_file), iterations)
    ms_pl_pq, _ = time_execution(lambda: pl.read_parquet(parquet_file), iterations)
    results.append(BenchmarkResult("Polars", "Ingest CSV", ms_pl_csv))
    results.append(BenchmarkResult("Polars", "Ingest Parquet", ms_pl_pq))

    # DuckDB (Scanning to DataFrame)
    ms_duck_csv, _ = time_execution(
        lambda: duckdb.sql(f"SELECT * FROM read_csv('{csv_file}')").df(), iterations
    )
    ms_duck_pq, _ = time_execution(
        lambda: duckdb.sql(f"SELECT * FROM read_parquet('{parquet_file}')").df(), iterations
    )
    results.append(BenchmarkResult("DuckDB", "Ingest CSV", ms_duck_csv))
    results.append(BenchmarkResult("DuckDB", "Ingest Parquet", ms_duck_pq))

    return results


# ---------------------------------------------------------
# Workload 2: Filter & GroupBy Aggregation
# Query: WHERE sale_amount > 100 GROUP BY region -> AVG(sale_amount)
# ---------------------------------------------------------
def run_filter_groupby_pandas(sales_df: pd.DataFrame) -> pd.DataFrame:
    filtered = sales_df[sales_df["sale_amount"] > 100.0]
    res = filtered.groupby("region", as_index=False)["sale_amount"].mean()
    res.columns = ["region", "avg_sale"]
    return res.sort_values("region").reset_index(drop=True)


def run_filter_groupby_polars(sales_pl: pl.DataFrame) -> pd.DataFrame:
    res = (
        sales_pl.filter(pl.col("sale_amount") > 100.0)
        .group_by("region")
        .agg(pl.col("sale_amount").mean().alias("avg_sale"))
        .sort("region")
    )
    return res.to_pandas()


def run_filter_groupby_duckdb(parquet_file: str) -> pd.DataFrame:
    query = f"""
        SELECT 
            region, 
            AVG(sale_amount) AS avg_sale
        FROM read_parquet('{parquet_file}')
        WHERE sale_amount > 100.0
        GROUP BY region
        ORDER BY region
    """
    return duckdb.sql(query).df()


def run_filter_groupby_benchmarks(
    sales_df: pd.DataFrame,
    sales_pl: pl.DataFrame,
    parquet_file: str,
    iterations: int = 5,
) -> tuple[list[BenchmarkResult], dict[str, pd.DataFrame]]:
    """Compare Filter + GroupBy performance across engines."""
    results = []
    outputs = {}

    ms_pd, res_pd = time_execution(lambda: run_filter_groupby_pandas(sales_df), iterations)
    results.append(BenchmarkResult("Pandas", "Filter + GroupBy", ms_pd, res_pd))
    outputs["Pandas"] = res_pd

    ms_pl, res_pl = time_execution(lambda: run_filter_groupby_polars(sales_pl), iterations)
    results.append(BenchmarkResult("Polars", "Filter + GroupBy", ms_pl, res_pl))
    outputs["Polars"] = res_pl

    ms_duck, res_duck = time_execution(lambda: run_filter_groupby_duckdb(parquet_file), iterations)
    results.append(BenchmarkResult("DuckDB", "Filter + GroupBy", ms_duck, res_duck))
    outputs["DuckDB"] = res_duck

    return results, outputs


# ---------------------------------------------------------
# Workload 3: Relational Join & Aggregation
# Query: JOIN sales with products ON product_id GROUP BY category -> AVG(sale_amount)
# ---------------------------------------------------------
def run_join_pandas(sales_df: pd.DataFrame, prod_df: pd.DataFrame) -> pd.DataFrame:
    merged = sales_df.merge(prod_df, on="product_id")
    res = merged.groupby("category", as_index=False)["sale_amount"].mean()
    res.columns = ["category", "avg_sale"]
    return res.sort_values("category").reset_index(drop=True)


def run_join_polars(sales_pl: pl.DataFrame, prod_pl: pl.DataFrame) -> pd.DataFrame:
    res = (
        sales_pl.join(prod_pl, on="product_id")
        .group_by("category")
        .agg(pl.col("sale_amount").mean().alias("avg_sale"))
        .sort("category")
    )
    return res.to_pandas()


def run_join_duckdb(sales_parquet: str, prod_parquet: str) -> pd.DataFrame:
    query = f"""
        SELECT 
            p.category, 
            AVG(s.sale_amount) AS avg_sale
        FROM read_parquet('{sales_parquet}') s
        JOIN read_parquet('{prod_parquet}') p ON s.product_id = p.product_id
        GROUP BY p.category
        ORDER BY p.category
    """
    return duckdb.sql(query).df()


def run_join_benchmarks(
    sales_df: pd.DataFrame,
    prod_df: pd.DataFrame,
    sales_pl: pl.DataFrame,
    prod_pl: pl.DataFrame,
    sales_parquet: str,
    prod_parquet: str,
    iterations: int = 5,
) -> tuple[list[BenchmarkResult], dict[str, pd.DataFrame]]:
    """Compare Join + GroupBy performance across engines."""
    results = []
    outputs = {}

    ms_pd, res_pd = time_execution(lambda: run_join_pandas(sales_df, prod_df), iterations)
    results.append(BenchmarkResult("Pandas", "Join + GroupBy", ms_pd, res_pd))
    outputs["Pandas"] = res_pd

    ms_pl, res_pl = time_execution(lambda: run_join_polars(sales_pl, prod_pl), iterations)
    results.append(BenchmarkResult("Polars", "Join + GroupBy", ms_pl, res_pl))
    outputs["Polars"] = res_pl

    ms_duck, res_duck = time_execution(
        lambda: run_join_duckdb(sales_parquet, prod_parquet), iterations
    )
    results.append(BenchmarkResult("DuckDB", "Join + GroupBy", ms_duck, res_duck))
    outputs["DuckDB"] = res_duck

    return results, outputs
