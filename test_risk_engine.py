import unittest
from risk_engine import (
    EODDrawdownState,
    calculate_position_size,
    evaluate_consistency,
)


class TestPropFirmRiskEngine(unittest.TestCase):
    def test_mnq_position_sizing(self):
        # 15 pts * $2/pt = $30 + $1.24 commission = $31.24 per contract -> max 3 for $100 risk
        contracts = calculate_position_size("MNQ", max_risk_usd=100.0, stop_loss_points=15.0)
        self.assertEqual(contracts, 3)

    def test_mgc_position_sizing_zero_when_risk_too_small(self):
        contracts = calculate_position_size("MGC", max_risk_usd=10.0, stop_loss_points=5.0)
        self.assertEqual(contracts, 0)

    def test_eod_drawdown_trailing_and_lock(self):
        state = EODDrawdownState.create(initial_balance=25000.0, max_trailing_drawdown=1000.0)
        self.assertEqual(state.current_mll, 24000.0)

        # Trails upward before lock threshold ($26,100)
        mll_day_1 = state.update_eod(25500.0)
        self.assertEqual(mll_day_1, 24500.0)
        self.assertFalse(state.is_locked)

        # Locks at initial balance once threshold is reached
        mll_day_2 = state.update_eod(26150.0)
        self.assertEqual(mll_day_2, 25000.0)
        self.assertTrue(state.is_locked)

    def test_consistency_rule_validation(self):
        failed = evaluate_consistency([700.0, 200.0, 100.0], max_consistency_ratio=0.40)
        self.assertFalse(failed["passed"])
        self.assertEqual(failed["required_total_profit"], 1750.0)
        self.assertEqual(failed["additional_profit_needed"], 750.0)

        passed = evaluate_consistency([400.0, 350.0, 300.0], max_consistency_ratio=0.40)
        self.assertTrue(passed["passed"])
        self.assertEqual(passed["additional_profit_needed"], 0.0)


if __name__ == "__main__":
    unittest.main()
