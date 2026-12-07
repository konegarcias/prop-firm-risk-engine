# Prop Firm Risk Engine

An open-source quantitative risk management library built for retail futures and CFD traders operating under proprietary trading firm rules.

## Features

- **Micro-Futures Position Sizing:** Exact contract calculation for `MNQ`, `MYM`, `MGC`, and `M2K` accounting for tick/point values and round-turn commissions.
- **End-of-Day (EOD) Trailing Drawdown Tracker:** Models Minimum Liquidation Level (MLL) progression and automatic breakeven lock thresholds.
- **Consistency Rule Validator:** Evaluates single-day profit concentration (40% / 50% rules) and computes exact additional profit targets required before payout eligibility.

## Quick Start

```python
from risk_engine import calculate_position_size, EODDrawdownState, evaluate_consistency

# 1. Calculate micro contracts within risk budget
contracts = calculate_position_size("MNQ", max_risk_usd=120.0, stop_loss_points=15.0)

# 2. Track EOD trailing drawdown and MLL lock
account = EODDrawdownState.create(initial_balance=25000.0, max_trailing_drawdown=1000.0)
new_mll = account.update_eod(25600.0)

# 3. Validate consistency rule before payout request
status = evaluate_consistency([650.0, 280.0, 320.0], max_consistency_ratio=0.40)
