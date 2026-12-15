"""Report generator and visualization for Analytics Engine benchmarks."""

from pathlib import Path
import sys
import matplotlib.pyplot as plt
import numpy as np
from src.benchmarks import BenchmarkResult

if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def print_summary_table(
    ingest_results: list[BenchmarkResult],
    compute_results: list[BenchmarkResult],
    num_rows: int,
):
    """Print an attractive summary table to stdout."""
    print("\n" + "=" * 70)
    print(f" [*] ANALYTICS ENGINE BENCHMARK RESULTS ({num_rows:,} rows)")
    print("=" * 70)

    # 1. File Ingestion
    print("\n[+] 1. FILE INGESTION (Lower is better):")

    print("-" * 50)
    print(f"{'Engine':<12} | {'Format':<10} | {'Time (ms)':<12} | {'vs Pandas CSV':<15}")
    print("-" * 50)
    pd_csv_time = next(r.duration_ms for r in ingest_results if r.engine == "Pandas" and "CSV" in r.workload)

    for r in ingest_results:
        fmt = "CSV" if "CSV" in r.workload else "Parquet"
        speedup = pd_csv_time / r.duration_ms if r.duration_ms > 0 else 1.0
        speedup_str = f"{speedup:.1f}x faster" if speedup >= 1.0 else f"{1.0/speedup:.1f}x slower"
        print(f"{r.engine:<12} | {fmt:<10} | {r.duration_ms:>8.2f} ms | {speedup_str:<15}")

    # 2. Analytical Computations
    print("\n[+] 2. ANALYTICAL QUERIES (Lower is better):")
    print("-" * 50)
    print(f"{'Workload':<18} | {'Engine':<10} | {'Time (ms)':<12} | {'Speedup':<12}")
    print("-" * 50)

    for workload in ["Filter + GroupBy", "Join + GroupBy"]:
        subset = [r for r in compute_results if r.workload == workload]
        pd_item = next(r for r in subset if r.engine == "Pandas")
        pd_time = pd_item.duration_ms

        for r in subset:
            speedup = pd_time / r.duration_ms if r.duration_ms > 0 else 1.0
            badge = "Baseline" if r.engine == "Pandas" else f"{speedup:.2f}x faster"
            print(f"{r.workload:<18} | {r.engine:<10} | {r.duration_ms:>8.2f} ms | {badge:<12}")
        print("-" * 50)


def generate_benchmark_chart(
    ingest_results: list[BenchmarkResult],
    compute_results: list[BenchmarkResult],
    output_path: str = "assets/benchmark_chart.png",
    num_rows: int = 100_000,
):
    """Generate and save high-resolution benchmark visualization."""
    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6), dpi=300)
    plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")

    colors = {
        "Pandas": "#4A90E2",
        "Polars": "#50E3C2",
        "DuckDB": "#F5A623",
    }

    # --- Subplot 1: Analytical Queries ---
    workloads = ["Filter + GroupBy", "Join + GroupBy"]
    engines = ["Pandas", "Polars", "DuckDB"]
    x = np.arange(len(workloads))
    width = 0.25

    for i, engine in enumerate(engines):
        times = []
        for wl in workloads:
            match = next((r.duration_ms for r in compute_results if r.engine == engine and r.workload == wl), 0.0)
            times.append(match)
        bars = ax1.bar(x + (i - 1) * width, times, width, label=engine, color=colors[engine], edgecolor="black", linewidth=0.5)
        # Add labels
        for bar in bars:
            height = bar.get_height()
            if height > 0:
                ax1.annotate(f"{height:.1f}ms",
                             xy=(bar.get_x() + bar.get_width() / 2, height),
                             xytext=(0, 3), textcoords="offset points",
                             ha="center", va="bottom", fontsize=9, fontweight="bold")

    ax1.set_title(f"Query Processing Speed ({num_rows:,} rows)", fontsize=13, fontweight="bold", pad=12)
    ax1.set_ylabel("Execution Time (milliseconds)", fontsize=11)
    ax1.set_xticks(x)
    ax1.set_xticklabels(workloads, fontsize=11, fontweight="bold")
    ax1.legend(frameon=True, facecolor="white", edgecolor="none")
    ax1.grid(axis="y", linestyle="--", alpha=0.5)

    # --- Subplot 2: File Ingestion (CSV vs Parquet) ---
    formats = ["Ingest CSV", "Ingest Parquet"]
    x2 = np.arange(len(formats))
    for i, engine in enumerate(engines):
        times = []
        for fmt in formats:
            match = next((r.duration_ms for r in ingest_results if r.engine == engine and r.workload == fmt), 0.0)
            times.append(match)
        bars = ax2.bar(x2 + (i - 1) * width, times, width, label=engine, color=colors[engine], edgecolor="black", linewidth=0.5)
        for bar in bars:
            height = bar.get_height()
            if height > 0:
                ax2.annotate(f"{height:.1f}ms",
                             xy=(bar.get_x() + bar.get_width() / 2, height),
                             xytext=(0, 3), textcoords="offset points",
                             ha="center", va="bottom", fontsize=9, fontweight="bold")

    ax2.set_title("Storage Ingestion: CSV vs Parquet", fontsize=13, fontweight="bold", pad=12)
    ax2.set_ylabel("Execution Time (milliseconds)", fontsize=11)
    ax2.set_xticks(x2)
    ax2.set_xticklabels(["CSV Ingestion", "Parquet Ingestion"], fontsize=11, fontweight="bold")
    ax2.legend(frameon=True, facecolor="white", edgecolor="none")
    ax2.grid(axis="y", linestyle="--", alpha=0.5)

    fig.suptitle("Modern Analytics Benchmark: Pandas vs Polars vs DuckDB", fontsize=15, fontweight="bold", y=0.98)
    plt.tight_layout()
    plt.savefig(out, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"[+] Chart successfully generated: {out}")
