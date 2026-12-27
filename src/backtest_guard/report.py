"""Markdown & SVG chart reporter for BacktestGuard audits."""
from pathlib import Path


def render_cost_stress_svg(stress: list, out_path: Path) -> Path:
    w, h = 720, 300
    pad_l, pad_r, pad_t, pad_b = 64, 30, 48, 52
    pw, ph = w - pad_l - pad_r, h - pad_t - pad_b
    vals = [r["net_return_pct"] for r in stress]
    vmin = min(min(vals), -5.0)
    vmax = max(max(vals), 5.0)
    span = max(1.0, vmax - vmin)

    def y_pos(v):
        return pad_t + ph - ((v - vmin) / span) * ph

    y0 = y_pos(0.0)
    bar_w = pw / max(1, len(stress)) * 0.55
    gap = pw / max(1, len(stress))

    bars_svg = []
    for i, r in enumerate(stress):
        x = pad_l + i * gap + (gap - bar_w) / 2.0
        yv = y_pos(r["net_return_pct"])
        top = min(yv, y0)
        bh = max(2.0, abs(y0 - yv))
        col = "#22c55e" if r["net_return_pct"] >= 0 else "#ef4444"
        bars_svg.append(f'<rect x="{x:.1f}" y="{top:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" rx="5" fill="{col}"/>')
        bars_svg.append(f'<text x="{x + bar_w/2:.1f}" y="{top - 6:.1f}" text-anchor="middle" fill="#e2e8f0" font-size="11">{r["net_return_pct"]:+.1f}%</text>')
        bars_svg.append(f'<text x="{x + bar_w/2:.1f}" y="{h - 22}" text-anchor="middle" fill="#94a3b8" font-size="12">{r["cost_bps"]} bps</text>')

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">
  <rect width="{w}" height="{h}" rx="12" fill="#0f172a"/>
  <text x="{pad_l}" y="28" fill="#f8fafc" font-family="system-ui,sans-serif" font-size="16" font-weight="700">Transaction-Cost Stress Test — Net Return vs. Round-Trip Cost</text>
  <line x1="{pad_l}" y1="{y0:.1f}" x2="{w - pad_r}" y2="{y0:.1f}" stroke="#64748b" stroke-width="1.5" stroke-dasharray="4,4"/>
  <text x="{pad_l - 8}" y="{y0 + 4:.1f}" text-anchor="end" fill="#94a3b8" font-size="11">0%</text>
  <g font-family="system-ui,sans-serif">{''.join(bars_svg)}</g>
  <text x="{w/2:.0f}" y="{h - 4}" text-anchor="middle" fill="#64748b" font-family="system-ui,sans-serif" font-size="10">Vibe-Trading BacktestGuard · Muhammad Zeeshan</text>
</svg>
"""
    p = Path(out_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(svg, encoding="utf-8")
    return p


def render_audit_markdown(integrity: dict, bias: dict, stress: list, mandate_res: dict) -> str:
    lines = [
        "# BacktestGuard Pre-Flight Audit Report",
        "",
        "## Summary Verdict",
        f"- **OHLCV Data Integrity:** {'PASS' if integrity['passed'] else 'FAIL'} ({integrity['bars']} bars, {integrity['issue_count']} issues)",
        f"- **Look-Ahead Bias Check:** {'PASS' if bias['passed'] else 'WARNING'} (same-bar corr `{bias['same_bar_corr']:+.4f}` vs lagged `{bias['lagged_corr']:+.4f}`)",
        f"- **Execution Cost Survival:** {sum(1 for r in stress if r['viable'])}/{len(stress)} scenarios profitable",
        f"- **Live Mandate Safety:** {'PASS' if mandate_res['passed'] else 'FAIL'}",
        "",
        "## Cost Stress Test",
        "| Round-Trip Cost | Trades | Net Return | Sharpe | Max Drawdown | Viable |",
        "|---:|---:|---:|---:|---:|:---:|",
    ]
    for r in stress:
        lines.append(
            f"| {r['cost_bps']} bps | {r['trades']} | {r['net_return_pct']:+.2f}% | "
            f"{r['sharpe']:.2f} | {r['max_drawdown_pct']:.2f}% | {'Yes' if r['viable'] else 'No'} |"
        )
    if integrity["issues"]:
        lines += ["", "## Data Integrity Issues", *[f"- {i}" for i in integrity["issues"]]]
    if bias.get("warnings"):
        lines += ["", "## Bias Warnings", *[f"- {w}" for w in bias["warnings"]]]
    if mandate_res["errors"]:
        lines += ["", "## Mandate Safety Errors", *[f"- {e}" for e in mandate_res["errors"]]]
    lines += ["", "> *Research guardrail report only — not investment advice.*", ""]
    return "\n".join(lines)
