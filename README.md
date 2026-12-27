# Vibe-Trading BacktestGuard

<p align="center"><img src="assets/social_preview.png" alt="Vibe-Trading-BacktestGuard banner" width="100%" /></p>

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![Zero Dependencies](https://img.shields.io/badge/Dependencies-zero-22c55e)](pyproject.toml)

**Pre-flight OHLCV data integrity auditor, look-ahead bias detector, transaction-cost stress tester, and live mandate safety gate** built for [HKUDS/Vibe-Trading](https://github.com/HKUDS/Vibe-Trading) strategies — authored by **Muhammad Zeeshan**.

![Transaction-Cost Stress Test Preview](assets/cost_stress.svg)

## Architecture

```mermaid
flowchart LR
    CSV["OHLCV + Signal CSV"] --> I["Integrity Audit (gaps, dupes, OHLC, jumps)"]
    CSV --> L["Look-Ahead Bias Check (same-bar vs lagged corr)"]
    CSV --> S["Cost Stress Test (0–50 bps)"]
    M["mandate.json"] --> G["Pre-Trade Safety Gate"]
    I & L & S & G --> R["Markdown Report + SVG Chart"]
```

## Quick Start

```bash
pip install -e .
backtest-guard demo-data --out data/strategy_demo.csv
backtest-guard audit data/strategy_demo.csv --mandate examples/safe_mandate.json --out-md docs/SAMPLE_AUDIT.md --out-svg assets/cost_stress.svg
```

## Attribution & Disclaimer
Not financial advice. Original MIT-licensed toolkit by **Muhammad Zeeshan**. Designed to complement [HKUDS/Vibe-Trading](https://github.com/HKUDS/Vibe-Trading) (MIT) — no upstream code is copied or redistributed. See [NOTICE.md](NOTICE.md).
