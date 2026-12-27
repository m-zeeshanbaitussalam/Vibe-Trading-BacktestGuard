import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from backtest_guard.checks import (
    audit_ohlcv_integrity,
    check_mandate,
    detect_lookahead_bias,
    generate_demo_bars,
    load_bars,
    stress_test_costs,
)
from backtest_guard.report import render_audit_markdown, render_cost_stress_svg


class BacktestGuardTests(unittest.TestCase):
    def test_full_audit_and_svg(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "demo.csv"
            generate_demo_bars(p, days=200, seed=11)
            bars = load_bars(p)
            integ = audit_ohlcv_integrity(bars)
            self.assertTrue(integ["passed"])
            bias = detect_lookahead_bias(bars)
            self.assertTrue(bias["passed"])
            stress = stress_test_costs(bars)
            self.assertEqual(len(stress), 5)
            # Higher fees must reduce net return
            self.assertGreaterEqual(stress[0]["net_return_pct"], stress[-1]["net_return_pct"])
            svg = render_cost_stress_svg(stress, Path(tmp) / "stress.svg")
            self.assertTrue(svg.is_file())
            md = render_audit_markdown(integ, bias, stress, check_mandate({
                "kill_switch_enabled": True, "max_position_pct": 10, "max_daily_loss_pct": 2,
                "max_leverage": 1.0, "max_orders_per_day": 10, "require_human_approval": True,
            }))
            self.assertIn("BacktestGuard Pre-Flight Audit Report", md)

    def test_detects_lookahead_leak(self):
        bars = []
        price = 100.0
        for i in range(60):
            ret = 0.02 if i % 2 == 0 else -0.02
            nxt = price * (1.0 + ret)
            # Leaked signal knows future return!
            sig = 1.0 if ret > 0 else -1.0
            bars.append({"row": i + 2, "date": f"D{i:03d}", "open": price, "high": max(price, nxt),
                         "low": min(price, nxt), "close": nxt, "volume": 1000, "signal": sig})
            price = nxt
        res = detect_lookahead_bias(bars)
        self.assertFalse(res["passed"])

    def test_rejects_unsafe_mandate(self):
        res = check_mandate({"kill_switch_enabled": False, "max_position_pct": 80, "max_daily_loss_pct": 15,
                             "max_leverage": 5.0, "max_orders_per_day": 200, "require_human_approval": False})
        self.assertFalse(res["passed"])
        self.assertEqual(len(res["errors"]), 6)


if __name__ == "__main__":
    unittest.main()
