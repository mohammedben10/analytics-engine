"""Tests verifying analytical correctness across Pandas, Polars, and DuckDB.

Crucial for data engineering integrity: confirms that performance optimizations
do not compromise mathematical or analytical accuracy.
"""

import numpy as np
import pandas as pd
import polars as pl
import pytest

from src.generator import generate_benchmark_data
from src.benchmarks import (
    run_filter_groupby_pandas,
    run_filter_groupby_polars,
    run_filter_groupby_duckdb,
    run_join_pandas,
    run_join_polars,
    run_join_duckdb,
)


@pytest.fixture(scope="session")
def benchmark_data(tmp_path_factory):
    tmp_dir = tmp_path_factory.mktemp("test_data")
    files = generate_benchmark_data(num_sales=5_000, num_products=10, output_dir=str(tmp_dir), seed=123)
    return files


def test_data_generation(benchmark_data):
    """Verify generated files exist and contain valid data."""
    for key, path in benchmark_data.items():
        assert path.exists(), f"File {key} does not exist"
        assert path.stat().st_size > 0, f"File {key} is empty"

    df = pd.read_csv(benchmark_data["sales_csv"])
    assert len(df) == 5_000
    assert set(df.columns) == {"product_id", "sale_amount", "region"}


def test_filter_groupby_correctness(benchmark_data):
    """Verify Pandas, Polars, and DuckDB produce identical Filter + GroupBy results."""
    sales_df = pd.read_parquet(benchmark_data["sales_parquet"])
    sales_pl = pl.read_parquet(benchmark_data["sales_parquet"])
    parquet_path = str(benchmark_data["sales_parquet"])

    res_pd = run_filter_groupby_pandas(sales_df)
    res_pl = run_filter_groupby_polars(sales_pl)
    res_duck = run_filter_groupby_duckdb(parquet_path)

    # 1. Compare row counts and categories
    assert len(res_pd) == len(res_pl) == len(res_duck)
    assert list(res_pd["region"]) == list(res_pl["region"]) == list(res_duck["region"])

    # 2. Compare numerical values within float tolerance
    np.testing.assert_allclose(
        res_pd["avg_sale"].values,
        res_pl["avg_sale"].values,
        rtol=1e-5,
        err_msg="Polars Filter+GroupBy output does not match Pandas baseline",
    )
    np.testing.assert_allclose(
        res_pd["avg_sale"].values,
        res_duck["avg_sale"].values,
        rtol=1e-5,
        err_msg="DuckDB Filter+GroupBy output does not match Pandas baseline",
    )


def test_join_groupby_correctness(benchmark_data):
    """Verify Pandas, Polars, and DuckDB produce identical Join + GroupBy results."""
    sales_df = pd.read_parquet(benchmark_data["sales_parquet"])
    prod_df = pd.read_parquet(benchmark_data["products_parquet"])
    sales_pl = pl.read_parquet(benchmark_data["sales_parquet"])
    prod_pl = pl.read_parquet(benchmark_data["products_parquet"])
    sales_path = str(benchmark_data["sales_parquet"])
    prod_path = str(benchmark_data["products_parquet"])

    res_pd = run_join_pandas(sales_df, prod_df)
    res_pl = run_join_polars(sales_pl, prod_pl)
    res_duck = run_join_duckdb(sales_path, prod_path)

    # 1. Compare categories
    assert list(res_pd["category"]) == list(res_pl["category"]) == list(res_duck["category"])

    # 2. Compare numerical values within float tolerance
    np.testing.assert_allclose(
        res_pd["avg_sale"].values,
        res_pl["avg_sale"].values,
        rtol=1e-5,
        err_msg="Polars Join+GroupBy output does not match Pandas baseline",
    )
    np.testing.assert_allclose(
        res_pd["avg_sale"].values,
        res_duck["avg_sale"].values,
        rtol=1e-5,
        err_msg="DuckDB Join+GroupBy output does not match Pandas baseline",
    )
