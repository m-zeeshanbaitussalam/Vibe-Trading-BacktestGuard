"""OHLCV data audit, look-ahead bias check, cost stress test, and mandate guardrails."""
import csv
import math
from pathlib import Path
import random


def load_bars(path: Path) -> list:
    rows = []
    with Path(path).open(encoding="utf-8") as f:
        for idx, r in enumerate(csv.DictReader(f), start=2):
            rows.append({
                "row": idx,
                "date": r["date"].strip(),
                "open": float(r["open"]),
                "high": float(r["high"]),
                "low": float(r["low"]),
                "close": float(r["close"]),
                "volume": float(r.get("volume", 0.0)),
                "signal": float(r.get("signal", 0.0)),  # optional: -1, 0, +1
            })
    return rows


def generate_demo_bars(path: Path, days: int = 200, seed: int = 11) -> Path:
    rng = random.Random(seed)
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    price = 100.0
    closes = [price]
    with p.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["date", "open", "high", "low", "close", "volume", "signal"])
        for i in range(days):
            ret = rng.gauss(0.0006, 0.014)
            o = price
            c = max(1.0, o * (1.0 + ret))
            hi = max(o, c) * (1.0 + abs(rng.gauss(0, 0.004)))
            lo = min(o, c) * (1.0 - abs(rng.gauss(0, 0.004)))
            vol = int(500_000 * (0.8 + rng.random() * 0.5))
            # Simple momentum signal computed strictly from past bars (no look-ahead)
            sig = 1.0 if len(closes) >= 10 and closes[-1] > sum(closes[-10:]) / 10.0 else 0.0
            w.writerow([f"2026-{(i//28)+1:02d}-{(i%28)+1:02d}", f"{o:.2f}", f"{hi:.2f}", f"{lo:.2f}", f"{c:.2f}", vol, f"{sig:.0f}"])
            closes.append(c)
            price = c
    return p


def audit_ohlcv_integrity(bars: list) -> dict:
    issues = []
    seen_dates = set()
    prev_date = ""
    prev_close = None

    for b in bars:
        d = b["date"]
        if d in seen_dates:
            issues.append(f"row {b['row']}: duplicate date '{d}'")
        seen_dates.add(d)
        if prev_date and d < prev_date:
            issues.append(f"row {b['row']}: unsorted date '{d}' < '{prev_date}'")
        prev_date = d

        if b["high"] < b["low"]:
            issues.append(f"row {b['row']}: high ({b['high']}) < low ({b['low']})")
        if not (b["low"] - 1e-6 <= b["open"] <= b["high"] + 1e-6):
            issues.append(f"row {b['row']}: open outside [low, high]")
        if not (b["low"] - 1e-6 <= b["close"] <= b["high"] + 1e-6):
            issues.append(f"row {b['row']}: close outside [low, high]")
        if b["volume"] < 0:
            issues.append(f"row {b['row']}: negative volume")
        if prev_close and prev_close > 0:
            jump = abs(b["close"] / prev_close - 1.0)
            if jump > 0.40:
                issues.append(f"row {b['row']}: extreme jump ({jump*100:.1f}%) — check split/bad tick")
        prev_close = b["close"]

    return {"bars": len(bars), "passed": len(issues) == 0, "issue_count": len(issues), "issues": issues[:50]}


def _corr(xs: list, ys: list) -> float:
    n = len(xs)
    if n < 5:
        return 0.0
    mx, my = sum(xs) / n, sum(ys) / n
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    dx = math.sqrt(sum((x - mx) ** 2 for x in xs))
    dy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return num / (dx * dy) if dx > 1e-12 and dy > 1e-12 else 0.0


def detect_lookahead_bias(bars: list) -> dict:
    """Compare same-bar signal correlation with next-bar return vs lagged return."""
    if len(bars) < 20:
        return {"passed": True, "note": "insufficient bars", "same_bar_corr": 0.0, "lagged_corr": 0.0}
    sigs = [b["signal"] for b in bars[:-1]]
    rets_same = [bars[i]["close"] / bars[i - 1]["close"] - 1.0 for i in range(1, len(bars))]
    same_corr = _corr(sigs, rets_same)
    lag_sigs = [b["signal"] for b in bars[:-2]]
    lag_rets = [bars[i]["close"] / bars[i - 1]["close"] - 1.0 for i in range(2, len(bars))]
    lag_corr = _corr(lag_sigs, lag_rets)

    suspicious = (
        abs(same_corr) >= 0.70
        or (abs(same_corr) > 0.35 and abs(same_corr) > abs(lag_corr) * 2.0)
    )
    warnings = []
    if suspicious:
        warnings.append(
            f"HIGH LOOK-AHEAD RISK: same-bar corr={same_corr:+.3f} vs lagged corr={lag_corr:+.3f}. "
            "Verify signals only use information known BEFORE bar close."
        )
    return {
        "passed": not suspicious,
        "same_bar_corr": round(same_corr, 4),
        "lagged_corr": round(lag_corr, 4),
        "warnings": warnings,
    }


def stress_test_costs(bars: list, bps_levels=(0, 5, 15, 30, 50)) -> list:
    """Evaluate strategy net return, Sharpe, and max drawdown across round-trip cost levels (bps)."""
    results = []
    for bps in bps_levels:
        fee = bps / 10000.0
        eq = 1.0
        peak = 1.0
        max_dd = 0.0
        prev_sig = 0.0
        trades = 0
        strat_rets = []
        for i in range(1, len(bars)):
            sig = bars[i - 1]["signal"]  # Strictly causal: trade on previous bar's signal
            gross_ret = bars[i]["close"] / bars[i - 1]["close"] - 1.0
            turnover = abs(sig - prev_sig)
            if turnover > 0:
                trades += 1
            cost = turnover * (fee / 2.0)
            net_ret = sig * gross_ret - cost
            eq *= 1.0 + net_ret
            peak = max(peak, eq)
            max_dd = min(max_dd, eq / peak - 1.0)
            strat_rets.append(net_ret)
            prev_sig = sig

        n = max(1, len(strat_rets))
        mean_r = sum(strat_rets) / n
        var_r = sum((r - mean_r) ** 2 for r in strat_rets) / max(1, n - 1)
        vol = math.sqrt(var_r * 252.0)
        ann_ret = mean_r * 252.0
        sharpe = ann_ret / vol if vol > 1e-9 else 0.0
        results.append({
            "cost_bps": bps,
            "trades": trades,
            "net_return_pct": round((eq - 1.0) * 100.0, 2),
            "sharpe": round(sharpe, 2),
            "max_drawdown_pct": round(max_dd * 100.0, 2),
            "viable": (eq - 1.0) > 0.0,
        })
    return results


def check_mandate(mandate: dict) -> dict:
    """Validate live-trading safety guardrails before connecting any broker channel."""
    errors = []
    if not mandate.get("kill_switch_enabled", False):
        errors.append("kill_switch_enabled must be true")
    if float(mandate.get("max_position_pct", 100)) > 20.0:
        errors.append("max_position_pct exceeds safe cap (20%)")
    if float(mandate.get("max_daily_loss_pct", 100)) > 3.0:
        errors.append("max_daily_loss_pct exceeds safe cap (3%)")
    if float(mandate.get("max_leverage", 10)) > 1.5:
        errors.append("max_leverage exceeds conservative cap (1.5x)")
    if int(mandate.get("max_orders_per_day", 999)) > 25:
        errors.append("max_orders_per_day exceeds safe cap (25)")
    if not mandate.get("require_human_approval", False):
        errors.append("require_human_approval should be true for experimental broker connectors")
    return {"passed": len(errors) == 0, "errors": errors, "mandate": mandate}
