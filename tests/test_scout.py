"""Offline tests: replay the bundled cache, assert structure + provenance."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import scout

ROOT = os.path.join(os.path.dirname(__file__), "..")
BONK = "DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263"


def test_offline_bonk():
    f = scout.Fetcher(os.path.join(ROOT, "samples", "cache"), offline=True)
    r = scout.investigate(BONK, f)
    facts = r["facts"]
    assert facts["mint"] == BONK
    assert facts["symbol"] == "BONK"
    assert facts["onchain_supply"] > 0
    assert 0 <= facts["risk_score"] <= 100
    assert r["sources"], "provenance log must not be empty"
    assert all(s["url"].startswith("http") for s in r["sources"])
    md = scout.render_md(r)
    assert "Risk score" in md and "## Sources" in md


def test_fmt_usd():
    assert scout.fmt_usd(None) == "n/a"
    assert scout.fmt_usd(1_500_000) == "$1.50M"
