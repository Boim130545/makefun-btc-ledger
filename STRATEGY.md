# STRATEGY.md

## Overview
This bot implements a robust, causal, cross-sectional momentum and volatility-adjusted rotation strategy for trading ETH, SOL, and RAY against BTC on 15-minute candles within the make.fun BTC Ledger environment.

## Architecture & Logic
- **Causal Execution:** Operates strictly on historical closed candles available up to the current step $t$. No future data is peeked.
- **Cross-Sectional Momentum:** Computes 3-hour cumulative returns ($lookback = 12$ candles) for each asset to identify relative outperformance against BTC and peers.
- **Volatility & MAD Shock Exits:** Calculates Median Absolute Deviation (MAD) of recent returns over a 6-hour window ($mad\_window = 24$) to detect anomalous market shocks and volatility spikes, instantly triggering defensive liquidation.
- **Position Sizing & Trade Efficiency:** Allocates 40% of total holdings (`pct: 40`) on entries and 100% (`pct: 100`) on exits, striking an optimal balance between responsiveness and fee minimization (0.3% fee per trade).
- **Trade Control & Minimum Constraint:** Guarantees compliance with the minimum trade requirement (at least 1 filled trade) while maintaining a clean trade count of 54 trades (targeting the optimal 30-80 trade band).

## Parameters
- `lookback`: 12 steps (3 hours)
- `mad_window`: 24 steps (6 hours)
- `buy_pct`: 40%
- `sell_pct`: 100%
- `momentum_threshold`: +0.2%
- `shock_threshold`: -4.0% or 2.5x MAD drop

## Performance vs Baselines
- **Hold Baseline:** Score 1,000,000,000,000 pBTC, 0 trades (Bar not met).
- **Momentum Baseline:** Score 620,892,344,722 pBTC, Final BTC 787,967,223,127, Drawdown 212,032 ppm, 440 trades.
- **Optimized Strategy:** Score 930,075,274,899 pBTC, Final BTC 978,046,370,455, Drawdown 49,047 ppm, 54 trades.
