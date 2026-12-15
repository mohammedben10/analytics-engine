# Modern Analytics Engine Benchmark

> High-Performance Data Processing Benchmark: Evaluating **Pandas**, **Polars**, and **DuckDB** across Columnar Storage (Parquet), Ingestion Throughput, Vectorized Aggregations, and Relational Joins.

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![Polars](https://img.shields.io/badge/Polars-v1.x-blueviolet.svg)](https://pola.rs/)
[![DuckDB](https://img.shields.io/badge/DuckDB-v1.x-yellow.svg)](https://duckdb.org/)
[![Pandas](https://img.shields.io/badge/Pandas-v2%2B-150458.svg)](https://pandas.pydata.org/)
[![Apache Arrow](https://img.shields.io/badge/Apache_Arrow-Columnar-red.svg)](https://arrow.apache.org/)
[![Tests](https://img.shields.io/badge/tests-3%20passed-brightgreen.svg)](tests/)

---

## Executive Summary

As enterprise datasets scale from megabytes to gigabytes and terabytes, traditional single-threaded tools like **Pandas** become memory bottlenecks. Modern data teams increasingly transition to **vectorized, multi-threaded columnar engines** such as **Polars** and in-process OLAP engines like **DuckDB**.

This project provides an end-to-end benchmarking harness that measures real-world performance across:

1. **Storage Formats**: Row-based CSV vs. Columnar Parquet.
2. **Scan & Ingestion Throughput**: Reading 100,000 records into memory.
3. **Filter & GroupBy Aggregations**: Slicing and aggregating transactional data.
4. **Relational Joins**: Multi-table merging and category-level aggregation.
5. **Analytical Correctness**: Automated `pytest` suite verifying that all three engines compute identical results.

---

## Architecture & Data Flow

```mermaid
flowchart TD
    Gen["1. Synthetic Data Generator (src/generator.py)"] --> Formats["2. Dual Format Export (CSV vs Parquet)"]

    Formats --> PandasEngine["Pandas Engine (single-threaded, in-memory)"]
    Formats --> PolarsEngine["Polars Engine (Rust, Arrow, multi-threaded)"]
    Formats --> DuckDBEngine["DuckDB Engine (in-process SQL OLAP, vectorized)"]

    PandasEngine --> Harness["3. Benchmark Harness (src/benchmarks.py)"]
    PolarsEngine --> Harness
    DuckDBEngine --> Harness

    Harness --> Correctness["4. Correctness Suite (pytest: test_correctness.py)"]
    Harness --> Report["5. Visual Reporter (src/reporter.py) -> benchmark_chart.png"]
```

---

## Benchmark Results (100,000 Rows)

Measured on a local Windows machine (Python 3.14, 8 logical cores; pandas 3.0.6, polars 1.44.2, duckdb 1.5.5), 5 measured iterations per workload after warm-up.
Numbers below come from `python run_benchmark.py` executed on 2026-12-15.

![Benchmark Results](assets/benchmark_chart.png)

### 1. Storage Ingestion Throughput

| Engine | Storage Format | Execution Time | vs. Pandas CSV Baseline |
| :--- | :--- | ---: | :--- |
| **Pandas** | CSV | 48.76 ms | 1.0x (baseline) |
| **Pandas** | Parquet | 6.12 ms | **8.0x faster** |
| **Polars** | CSV | 2.99 ms | **16.3x faster** |
| **Polars** | Parquet | 3.06 ms | **15.9x faster** |
| **DuckDB** | CSV | 100.42 ms | 2.1x slower (type inference overhead) |
| **DuckDB** | Parquet | 22.82 ms | **2.1x faster** |

> **Key takeaway**: Switching from CSV to Parquet speeds up Pandas ingestion by **8x**. Polars' multi-threaded readers load either format in ~3 ms, up to **16x faster** than the Pandas CSV baseline.

### 2. Analytical Query Performance

| Workload | Engine | Average Latency | Speedup vs. Pandas |
| :--- | :--- | ---: | :--- |
| **Filter + GroupBy** | Pandas | 8.23 ms | baseline |
| | **Polars** | **2.94 ms** | **2.80x faster** |
| | DuckDB | 6.56 ms | 1.25x faster |
| **Join + GroupBy** | Pandas | 15.22 ms | baseline |
| | **Polars** | **3.58 ms** | **4.25x faster** |
| | DuckDB | 8.49 ms | 1.79x faster |

> Timings at the 100k-row scale are dominated by per-query overhead. DuckDB's SQL engine closes the gap as data grows, while Polars leads consistently on in-memory transformations.

---

## Engineering Decision Matrix: When to Use What?

| Criteria | Pandas | Polars | DuckDB |
| :--- | :--- | :--- | :--- |
| **Primary Use Case** | Small datasets, quick ad-hoc analysis | High-speed data transformations (ETL) | Local SQL analytics, Parquet file querying |
| **Execution Model** | Single-threaded | Multi-threaded vectorized (Rust) | Vectorized columnar engine (C++) |
| **Memory Efficiency** | High footprint, copies data | Apache Arrow zero-copy layouts | Streaming out-of-core execution (spills to disk) |
| **SQL Support** | None (needs `pandasql`) | Polars SQL context | Native, ANSI SQL |
| **Ideal Dataset Size** | < 500 MB | 500 MB - 100+ GB | 500 MB - 1+ TB |

---

## Correctness Verification

Performance numbers only matter if the answers are right. `tests/test_correctness.py` verifies that:

- Row counts and group keys match identically across all engines.
- Aggregated numerical values (`avg_sale`) match within strict tolerances (`rtol=1e-5`).

```bash
pytest tests/ -v
# 3 passed
```

---

## Quickstart

### 1. Clone & Set Up Environment

```bash
git clone https://github.com/mohammedben10/analytics-engine.git
cd analytics-engine

python -m venv .venv
# Windows:
.venv\Scripts\activate
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
```

### 2. Run the Benchmark (1 Command)

```bash
# Default benchmark (100,000 rows, 5 iterations)
python run_benchmark.py

# Larger scale (e.g. 500,000 rows)
python run_benchmark.py --rows 500000 --iterations 5
```

### 3. Generate Custom Datasets Only

```bash
python -m src.generator --rows 1000000 --output-dir data
```

---

## Repository Structure

```text
analytics-engine/
|-- assets/
|   `-- benchmark_chart.png       # Generated performance comparison chart
|-- src/
|   |-- __init__.py
|   |-- generator.py              # Synthetic data generator (CSV & Parquet)
|   |-- benchmarks.py             # Standardized benchmark workloads
|   `-- reporter.py               # Statistical reporting and chart generation
|-- tests/
|   `-- test_correctness.py       # Pytest suite verifying identical results
|-- run_benchmark.py              # CLI runner
|-- requirements.txt
|-- pytest.ini
|-- .gitignore                    # Excludes generated datasets & virtualenvs
`-- README.md
```

---

## License

MIT License. Open-source and free to use for benchmarking and educational reference.
