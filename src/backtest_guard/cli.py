"""CLI entry point for Vibe-Trading BacktestGuard."""
import argparse
import json
from pathlib import Path

from .checks import audit_ohlcv_integrity, check_mandate, detect_lookahead_bias, generate_demo_bars, load_bars, stress_test_costs
from .report import render_audit_markdown, render_cost_stress_svg


def main(argv=None):
    parser = argparse.ArgumentParser(description="Pre-flight safety auditor for Vibe-Trading backtests & mandates.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_demo = sub.add_parser("demo-data", help="Generate synthetic OHLCV + signal CSV.")
    p_demo.add_argument("--out", type=Path, default=Path("data/strategy_demo.csv"))

    p_audit = sub.add_parser("audit", help="Run integrity, look-ahead, cost-stress, and mandate checks.")
    p_audit.add_argument("csv_path", type=Path)
    p_audit.add_argument("--mandate", type=Path, default=None)
    p_audit.add_argument("--out-md", type=Path, default=None)
    p_audit.add_argument("--out-svg", type=Path, default=None)

    args = parser.parse_args(argv)
    if args.cmd == "demo-data":
        out = generate_demo_bars(args.out)
        print(f"Wrote {out}")
    elif args.cmd == "audit":
        bars = load_bars(args.csv_path)
        integrity = audit_ohlcv_integrity(bars)
        bias = detect_lookahead_bias(bars)
        stress = stress_test_costs(bars)
        mandate = (
            json.loads(args.mandate.read_text(encoding="utf-8"))
            if args.mandate
            else {
                "kill_switch_enabled": True,
                "max_position_pct": 10.0,
                "max_daily_loss_pct": 2.0,
                "max_leverage": 1.0,
                "max_orders_per_day": 10,
                "require_human_approval": True,
            }
        )
        mres = check_mandate(mandate)
        md = render_audit_markdown(integrity, bias, stress, mres)
        if args.out_md:
            args.out_md.parent.mkdir(parents=True, exist_ok=True)
            args.out_md.write_text(md, encoding="utf-8")
        if args.out_svg:
            render_cost_stress_svg(stress, args.out_svg)
        print(md)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
