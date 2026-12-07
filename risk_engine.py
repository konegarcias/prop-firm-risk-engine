"""
Prop Firm Risk Engine
Open-source calculation engine for futures prop firm rules:
- Micro-futures contract sizing (MNQ, MYM, MGC, M2K)
- End-of-Day (EOD) Trailing Drawdown & MLL lock logic
- Consistency rule validation & target profit projection
"""

from dataclasses import dataclass
from math import floor
from typing import Dict, List


CONTRACT_SPECS: Dict[str, Dict[str, float]] = {
    "MNQ": {"tick_size": 0.25, "tick_value": 0.50, "point_value": 2.00},
    "MYM": {"tick_size": 1.00, "tick_value": 0.50, "point_value": 0.50},
    "MGC": {"tick_size": 0.10, "tick_value": 1.00, "point_value": 10.00},
    "M2K": {"tick_size": 0.10, "tick_value": 0.50, "point_value": 5.00},
}


@dataclass
class EODDrawdownState:
    initial_balance: float
    max_trailing_drawdown: float
    lock_threshold: float
    highest_eod_balance: float
    current_mll: float
    is_locked: bool = False

    @classmethod
    def create(
        cls,
        initial_balance: float,
        max_trailing_drawdown: float,
        lock_offset: float = 100.0,
    ) -> "EODDrawdownState":
        return cls(
            initial_balance=initial_balance,
            max_trailing_drawdown=max_trailing_drawdown,
            lock_threshold=initial_balance + max_trailing_drawdown + lock_offset,
            highest_eod_balance=initial_balance,
            current_mll=initial_balance - max_trailing_drawdown,
            is_locked=False,
        )

    def update_eod(self, eod_balance: float) -> float:
        """Updates the Minimum Liquidation Level (MLL) at session close."""
        if eod_balance > self.highest_eod_balance:
            self.highest_eod_balance = eod_balance

        if not self.is_locked:
            if self.highest_eod_balance >= self.lock_threshold:
                self.current_mll = self.initial_balance
                self.is_locked = True
            else:
                self.current_mll = self.highest_eod_balance - self.max_trailing_drawdown

        return round(self.current_mll, 2)


def calculate_position_size(
    symbol: str,
    max_risk_usd: float,
    stop_loss_points: float,
    commission_per_contract: float = 1.24,
) -> int:
    """Calculates maximum micro contracts allowed within a strict USD risk limit."""
    spec = CONTRACT_SPECS.get(symbol.upper())
    if not spec:
        raise ValueError(f"Unsupported symbol: {symbol}. Available: {list(CONTRACT_SPECS.keys())}")
    if stop_loss_points <= 0 or max_risk_usd <= 0:
        return 0

    risk_per_contract = (stop_loss_points * spec["point_value"]) + commission_per_contract
    return max(0, floor(max_risk_usd / risk_per_contract))


def evaluate_consistency(
    daily_pnls: List[float],
    max_consistency_ratio: float = 0.40,
) -> Dict[str, float | bool]:
    """
    Evaluates prop firm consistency rules (e.g., 40% or 50% max single-day profit share)
    and computes the exact additional profit required if the threshold is exceeded.
    """
    total_profit = sum(daily_pnls)
    if total_profit <= 0:
        return {
            "total_profit": round(total_profit, 2),
            "best_day": 0.0,
            "current_ratio": 0.0,
            "passed": False,
            "required_total_profit": 0.0,
            "additional_profit_needed": 0.0,
        }

    best_day = max(daily_pnls)
    current_ratio = best_day / total_profit
    passed = current_ratio <= max_consistency_ratio

    required_total = best_day / max_consistency_ratio
    additional_needed = max(0.0, required_total - total_profit)

    return {
        "total_profit": round(total_profit, 2),
        "best_day": round(best_day, 2),
        "current_ratio": round(current_ratio, 4),
        "passed": passed,
        "required_total_profit": round(required_total, 2),
        "additional_profit_needed": round(additional_needed, 2),
    }


if __name__ == "__main__":
    contracts = calculate_position_size("MNQ", max_risk_usd=120.0, stop_loss_points=15.0)
    print(f"Max MNQ contracts for $120 risk / 15pt SL: {contracts}")

    account = EODDrawdownState.create(initial_balance=25000.0, max_trailing_drawdown=1000.0)
    print(f"MLL after +$600 EOD:${account.update_eod(25600.0)}")
    print(f"MLL after +$1,200 EOD (Locked):${account.update_eod(26200.0)}")

    consistency = evaluate_consistency([650.0, 280.0, 320.0], max_consistency_ratio=0.40)
    print(f"Consistency check (40% rule): {consistency}")
