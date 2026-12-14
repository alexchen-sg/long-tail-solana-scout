#!/usr/bin/env python3
"""Long Tail Scout — an autonomous due-diligence agent for Solana long-tail tokens.

Give it a Solana mint address (or a CoinGecko coin id). It plans its own
investigation, pulls market structure from the CoinGecko API and ground truth
from Solana mainnet RPC, cross-checks the two against each other, and writes
a risk memo where every number carries its source URL and fetch time.

Stdlib only. No API key required (CoinGecko public endpoints); set
COINGECKO_DEMO_API_KEY to use a free Demo key for higher limits.
Responses are cached on disk; --offline replays the cache / bundled samples,
so a judge can reproduce a report with zero network and zero keys.
"""
import argparse, hashlib, html, json, os, re, sys, time, urllib.request, urllib.error
from datetime import datetime, timezone

CG = "https://api.coingecko.com/api/v3"
RPC_DEFAULT = "https://api.mainnet-beta.solana.com"
UA = {"User-Agent": "long-tail-scout/1.0 (+https://github.com/alexchen-sg/long-tail-solana-scout)"}
MINT_RE = re.compile(r"^[1-9A-HJ-NP-Za-km-z]{32,44}$")


class Fetcher:
    """HTTP with disk cache, polite pacing, and a provenance log."""

    def __init__(self, cache_dir, offline=False, ttl=3600):
        self.cache_dir, self.offline, self.ttl = cache_dir, offline, ttl
        self.log = []          # provenance: every source actually used
        self._last = 0.0
        os.makedirs(cache_dir, exist_ok=True)

    def _cache_path(self, key):
        return os.path.join(self.cache_dir, hashlib.sha256(key.encode()).hexdigest()[:24] + ".json")

    def get_json(self, url, headers=None, post=None, label=""):
        key = url + ("|" + json.dumps(post, sort_keys=True) if post else "")
        path = self._cache_path(key)
        if os.path.exists(path):
            age = time.time() - os.path.getmtime(path)
            if self.offline or age < self.ttl:
                with open(path) as f:
                    data = json.load(f)
                self.log.append({"label": label, "url": url, "mode": "cache",
                                 "fetched_at": data.get("_fetched_at")})
                return data.get("body")
        if self.offline:
            raise RuntimeError(f"offline and no cache for {label}: {url}")
        wait = 1.2 - (time.time() - self._last)   # stay well under public rate limits
        if wait > 0:
            time.sleep(wait)
        hdrs = dict(UA); hdrs.update(headers or {})
        body = json.dumps(post).encode() if post else None
        if post:
            hdrs["Content-Type"] = "application/json"
        req = urllib.request.Request(url, data=body, headers=hdrs)
        last_err = None
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=30) as r:
                    payload = json.loads(r.read().decode())
                break
            except urllib.error.HTTPError as e:
                last_err = e
                if e.code == 429:
                    time.sleep(8 * (attempt + 1)); continue
                raise RuntimeError(f"{label} HTTP {e.code} for {url}") from e
            except Exception as e:  # network flake: retry, then fail loud
                last_err = e; time.sleep(3 * (attempt + 1))
        else:
            raise RuntimeError(f"{label} failed after retries: {last_err}")
        self._last = time.time()
        stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        with open(path, "w") as f:
            json.dump({"_fetched_at": stamp, "url": url, "body": payload}, f)
        self.log.append({"label": label, "url": url, "mode": "live", "fetched_at": stamp})
        return payload


def cg_headers():
    key = os.environ.get("COINGECKO_DEMO_API_KEY", "").strip()
    return {"x-cg-demo-api-key": key} if key else {}


def rpc(fetcher, method, params, label):
    url = os.environ.get("SOLANA_RPC_URL", RPC_DEFAULT)
    out = fetcher.get_json(url, post={"jsonrpc": "2.0", "id": 1, "method": method, "params": params},
                           label=label)
    if isinstance(out, dict) and out.get("error"):
        raise RuntimeError(f"Solana RPC {method}: {out['error']}")
    return out.get("result") if isinstance(out, dict) else out


def fmt_usd(v):
    if v is None: return "n/a"
    v = float(v)
    for unit, div in (("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if abs(v) >= div: return f"${v/div:,.2f}{unit}"
    if abs(v) < 0.01: return "$" + f"{v:.8f}".rstrip("0")
    return f"${v:,.4f}" if abs(v) < 1 else f"${v:,.2f}"


def investigate(target, fetcher):
    """The agent loop: resolve -> gather (CoinGecko) -> verify (Solana) -> judge."""
    steps, facts, flags = [], {}, []

    # --- Step 1: resolve the target to a Solana mint -----------------------
    mint = target if MINT_RE.match(target) else None
    coin_id = None
    if mint:
        steps.append(f"Target looks like a Solana mint: `{mint}`")
    else:
        steps.append(f"Target `{target}` is not a mint; resolving via CoinGecko search")
        hits = fetcher.get_json(f"{CG}/search?query={urllib.parse.quote(target)}",
                                cg_headers(), label="CoinGecko search")
        coins = hits.get("coins", []) if isinstance(hits, dict) else []
        if not coins:
            raise RuntimeError(f"CoinGecko search found nothing for {target!r}")
        coin_id = coins[0]["id"]
        steps.append(f"Resolved to CoinGecko id `{coin_id}` ({coins[0].get('name')})")

    # --- Step 2: CoinGecko market view + onchain pools ---------------------
    # Keyless public endpoints: /coins/solana/contract/{mint} and the
    # GeckoTerminal onchain API (CoinGecko's onchain product). If a free
    # Demo key is configured, the agent also queries CoinGecko's
    # /onchain/* endpoints directly.
    if mint:
        try:
            coin = fetcher.get_json(
                f"{CG}/coins/solana/contract/{mint}?localization=false&tickers=false"
                "&community_data=false&developer_data=false",
                cg_headers(), label="CoinGecko coin by Solana contract")
            md = coin.get("market_data", {})
            facts.update(name=coin.get("name"), symbol=(coin.get("symbol") or "").upper(),
                         coingecko_id=coin.get("id"), market_cap_rank=coin.get("market_cap_rank"),
                         price_usd=(md.get("current_price") or {}).get("usd"),
                         market_cap_usd=(md.get("market_cap") or {}).get("usd"),
                         fdv_usd=(md.get("fully_diluted_valuation") or {}).get("usd"),
                         volume_24h_usd=(md.get("total_volume") or {}).get("usd"),
                         cg_total_supply=md.get("total_supply"),
                         circulating_supply=md.get("circulating_supply"),
                         ath_change_pct=(md.get("ath_change_percentage") or {}).get("usd"),
                         price_change_24h_pct=md.get("price_change_percentage_24h"),
                         price_change_7d_pct=md.get("price_change_percentage_7d"))
            steps.append(f"CoinGecko: {facts['name']} ({facts['symbol']}), rank "
                         f"{facts['market_cap_rank']}, price {fmt_usd(facts['price_usd'])}, "
                         f"market cap {fmt_usd(facts['market_cap_usd'])}")
        except RuntimeError as e:
            flags.append(f"CoinGecko contract lookup failed ({e}); token may be unlisted — "
                         "continuing on pools + RPC")
        pools = None
        if os.environ.get("COINGECKO_DEMO_API_KEY"):
            try:
                pools = fetcher.get_json(f"{CG}/onchain/networks/solana/tokens/{mint}/pools?page=1",
                                         cg_headers(), label="CoinGecko onchain pools")
            except RuntimeError as e:
                flags.append(f"CoinGecko onchain pools failed ({e}); falling back to GeckoTerminal")
        if pools is None:
            try:
                pools = fetcher.get_json(
                    f"https://api.geckoterminal.com/api/v2/networks/solana/tokens/{mint}/pools?page=1",
                    {"Accept": "application/json"}, label="CoinGecko GeckoTerminal pools")
            except RuntimeError as e:
                flags.append(f"Pool lookup failed ({e})")
        pool_rows = []
        for p in (pools or {}).get("data", [])[:10]:
            a = p.get("attributes", {})
            pool_rows.append({
                "name": a.get("name"),
                "dex": (p.get("relationships", {}).get("dex", {}).get("data", {}) or {}).get("id"),
                "reserve_usd": float(a["reserve_in_usd"]) if a.get("reserve_in_usd") else None,
                "volume_24h_usd": float((a.get("volume_usd") or {}).get("h24") or 0) or None,
                "created_at": a.get("pool_created_at"),
                "price_change_24h_pct": float((a.get("price_change_percentage") or {}).get("h24") or 0),
                "address": a.get("address"),
                "transactions_24h": (a.get("transactions") or {}).get("h24"),
            })
        if pool_rows:
            facts["pools"] = pool_rows
            facts["total_reserve_usd"] = sum(r["reserve_usd"] or 0 for r in pool_rows)
            top = max(pool_rows, key=lambda r: r["reserve_usd"] or 0)
            facts["deepest_pool"] = top
            steps.append(f"Found {len(pool_rows)} pools (top page); deepest is {top['name']} on "
                         f"{top['dex']} with {fmt_usd(top['reserve_usd'])} reserve; "
                         f"combined reserve {fmt_usd(facts['total_reserve_usd'])} (top-10 pools only; "
                         "CEX liquidity not included)")
    elif coin_id:
        coin = fetcher.get_json(
            f"{CG}/coins/{coin_id}?localization=false&tickers=false&community_data=false&developer_data=false",
            cg_headers(), label="CoinGecko coin")
        mint = (coin.get("platforms") or {}).get("solana")
        if mint:
            steps.append(f"CoinGecko lists Solana mint `{mint}`; re-running full investigation on it")
            return investigate(mint, fetcher)

    if not mint:
        raise RuntimeError("Could not resolve a Solana mint for this target")

    # --- Step 3: Solana ground truth ---------------------------------------
    acct = rpc(fetcher, "getAccountInfo", [mint, {"encoding": "jsonParsed"}], "Solana getAccountInfo(mint)")
    info = ((acct or {}).get("value") or {}).get("data", {}).get("parsed", {}).get("info", {})
    if not info:
        raise RuntimeError(f"Mint {mint} not found / not a parsed SPL mint on Solana mainnet")
    facts["mint"] = mint
    facts["decimals"] = info.get("decimals")
    facts["mint_authority"] = info.get("mintAuthority")
    facts["freeze_authority"] = info.get("freezeAuthority")
    supply = rpc(fetcher, "getTokenSupply", [mint], "Solana getTokenSupply")
    facts["onchain_supply"] = ((supply or {}).get("value") or {}).get("uiAmount")
    steps.append(f"On-chain: supply {facts['onchain_supply']:,.0f}, decimals {facts['decimals']}, "
                 f"mint authority {'RETAINED' if facts['mint_authority'] else 'renounced'}, "
                 f"freeze authority {'RETAINED' if facts['freeze_authority'] else 'renounced'}")

    try:
        largest = rpc(fetcher, "getTokenLargestAccounts", [mint], "Solana getTokenLargestAccounts")
    except RuntimeError as e:
        largest = None
        flags.append(f"Holder concentration unavailable this run ({e}); public RPC rate-limits this call — re-run or set SOLANA_RPC_URL to your own endpoint")
    holders = [h.get("uiAmount") or 0 for h in (largest or {}).get("value", [])]
    if holders and facts["onchain_supply"]:
        facts["top1_holder_pct"] = 100 * holders[0] / facts["onchain_supply"]
        facts["top10_holder_pct"] = 100 * sum(holders[:10]) / facts["onchain_supply"]
        facts["largest_accounts_seen"] = len(holders)
        steps.append(f"Largest account holds {facts['top1_holder_pct']:.2f}% of supply; "
                     f"top 10 hold {facts['top10_holder_pct']:.2f}% "
                     f"(note: pool vaults/LP accounts are included)")

    try:
        sigs = rpc(fetcher, "getSignaturesForAddress", [mint, {"limit": 5}],
                   "Solana getSignaturesForAddress(mint)")
    except RuntimeError as e:
        sigs = None
        flags.append(f"Mint activity lookup unavailable this run ({e})")
    if sigs:
        facts["latest_mint_tx"] = sigs[0].get("signature")
        facts["latest_mint_tx_time"] = sigs[0].get("blockTime")

    # --- Step 4: cross-checks + risk judgement ------------------------------
    score, reasons = 0, []
    def flag(points, text):
        nonlocal score; score += points; reasons.append(f"+{points} {text}")

    if facts["mint_authority"]:
        flag(25, "Mint authority retained — supply can be inflated by the authority holder")
    if facts["freeze_authority"]:
        flag(20, "Freeze authority retained — holder accounts can be frozen")
    liq, mcap = facts.get("total_reserve_usd"), facts.get("market_cap_usd") or facts.get("fdv_usd")
    if liq is not None and mcap:
        ratio = liq / mcap
        facts["liquidity_to_mcap"] = ratio
        if ratio < 0.02: flag(25, f"Liquidity is only {ratio:.1%} of market cap — exits move price hard")
        elif ratio < 0.05: flag(12, f"Thin liquidity: {ratio:.1%} of market cap")
    elif liq is None:
        flag(15, "No CoinGecko reserve/liquidity figure — treat liquidity as unverified")
    if facts.get("top1_holder_pct", 0) > 30:
        flag(15, f"Top account holds {facts['top1_holder_pct']:.1f}% of supply (may be an LP vault — verify)")
    if facts.get("top10_holder_pct", 0) > 60:
        flag(10, f"Top-10 concentration {facts['top10_holder_pct']:.1f}% of supply")
    pool_vol = sum(p["volume_24h_usd"] or 0 for p in facts.get("pools", []))
    if pool_vol and liq:
        facts["pool_volume_24h_usd"] = pool_vol
        facts["volume_to_liquidity"] = pool_vol / liq
        if pool_vol / liq > 3:
            flag(10, f"DEX pool 24h volume is {pool_vol/liq:.1f}x pool reserve — churn / wash-trading risk")
    if facts.get("cg_total_supply") and facts.get("onchain_supply"):
        drift = abs(facts["cg_total_supply"] - facts["onchain_supply"]) / facts["onchain_supply"]
        facts["supply_drift_pct"] = 100 * drift
        if drift > 0.01:
            flag(10, f"CoinGecko supply differs from on-chain supply by {100*drift:.2f}%")
        else:
            reasons.append("+0 CoinGecko supply matches on-chain supply (cross-check passed)")
    deep = facts.get("deepest_pool") or {}
    if deep.get("created_at"):
        age_days = (datetime.now(timezone.utc) -
                    datetime.fromisoformat(deep["created_at"].replace("Z", "+00:00"))).days
        facts["deepest_pool_age_days"] = age_days
        if age_days < 7: flag(15, f"Deepest pool is only {age_days} day(s) old")
        elif age_days < 30: flag(7, f"Deepest pool is {age_days} days old")
    chg = deep.get("price_change_24h_pct")
    if chg is not None and abs(chg) > 50:
        flag(10, f"Deepest-pool price moved {chg:+.1f}% in 24h")

    facts["risk_score"] = min(score, 100)
    facts["verdict"] = ("HIGH RISK" if score >= 50 else "ELEVATED RISK" if score >= 25
                        else "MODERATE" if score >= 10 else "LOWER RISK (still verify manually)")
    return {"target": target, "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "steps": steps, "facts": facts, "risk_reasons": reasons, "flags": flags,
            "sources": fetcher.log}


def render_md(r):
    f = r["facts"]
    L = [f"# Long Tail Scout memo — {f.get('name') or r['target']} ({f.get('symbol') or ''})", "",
         f"- Mint: `{f.get('mint')}`", f"- Generated: {r['generated_at']} (UTC)",
         f"- **Risk score: {f['risk_score']}/100 — {f['verdict']}**", "",
         "## What the agent did"]
    L += [f"{i}. {s}" for i, s in enumerate(r["steps"], 1)]
    L += ["", "## Key numbers (each traceable to Sources below)", "",
          "| Metric | Value |", "|---|---|",
          f"| Price | {fmt_usd(f.get('price_usd'))} |",
          f"| Market cap | {fmt_usd(f.get('market_cap_usd'))} |",
          f"| FDV | {fmt_usd(f.get('fdv_usd'))} |",
          f"| Total DEX reserve (liquidity) | {fmt_usd(f.get('total_reserve_usd'))} |",
          f"| Liquidity / market cap | {f['liquidity_to_mcap']:.2%} |" if f.get("liquidity_to_mcap") is not None else "| Liquidity / market cap | n/a |",
          f"| 24h volume | {fmt_usd(f.get('volume_24h_usd'))} |",
          f"| On-chain supply | {f['onchain_supply']:,.0f} |" if f.get("onchain_supply") else "| On-chain supply | n/a |",
          f"| Mint authority | {f.get('mint_authority') or 'renounced (null)'} |",
          f"| Freeze authority | {f.get('freeze_authority') or 'renounced (null)'} |",
          f"| Top-1 / top-10 holder share | {f['top1_holder_pct']:.2f}% / {f['top10_holder_pct']:.2f}% |" if f.get("top1_holder_pct") is not None else "| Top-1 / top-10 holder share | unavailable (RPC rate limit) |",
          "", "## Risk reasons"]
    L += [f"- {x}" for x in r["risk_reasons"]] or ["- No risk flags triggered by the checks run."]
    if f.get("pools"):
        L += ["", "## Pools (CoinGecko onchain)", "",
              "| Pool | DEX | Reserve | 24h volume | 24h price Δ | Created |", "|---|---|---|---|---|---|"]
        for p in f["pools"]:
            L.append(f"| {p['name']} | {p['dex']} | {fmt_usd(p['reserve_usd'])} | "
                     f"{fmt_usd(p['volume_24h_usd'])} | {p['price_change_24h_pct']:+.1f}% | {p['created_at']} |")
    if r["flags"]:
        L += ["", "## Caveats"] + [f"- {x}" for x in r["flags"]]
    L += ["", "## Sources", ""]
    for s in r["sources"]:
        L.append(f"- {s['label']} — {s['url']} ({s['mode']}, fetched {s['fetched_at']})")
    L += ["", "_Data by CoinGecko (https://www.coingecko.com) and Solana mainnet RPC. "
              "Not financial advice._", ""]
    return "\n".join(L)


def render_html(r):
    md = render_md(r)
    body = html.escape(md)
    return ("<!doctype html><html><head><meta charset='utf-8'>"
            f"<title>Long Tail Scout — {html.escape(str(r['facts'].get('symbol') or r['target']))}</title>"
            "<style>body{font-family:ui-monospace,monospace;max-width:900px;margin:2rem auto;"
            "padding:0 1rem;line-height:1.5;background:#0b1020;color:#e6e9f5}pre{white-space:pre-wrap}</style>"
            f"</head><body><pre>{body}</pre></body></html>")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Autonomous due-diligence agent for Solana long-tail tokens")
    ap.add_argument("target", help="Solana mint address, or a token name/symbol to resolve via CoinGecko")
    ap.add_argument("--out", default="report.md", help="Markdown report path (HTML written alongside)")
    ap.add_argument("--cache-dir", default=".cache")
    ap.add_argument("--offline", action="store_true", help="Replay cache/samples only, no network")
    ap.add_argument("--json", action="store_true", help="Also print the full JSON result")
    a = ap.parse_args(argv)
    fetcher = Fetcher(a.cache_dir, offline=a.offline)
    try:
        result = investigate(a.target, fetcher)
    except RuntimeError as e:
        print(f"scout: {e}", file=sys.stderr); return 1
    with open(a.out, "w") as fh: fh.write(render_md(result))
    with open(re.sub(r"\.md$", ".html", a.out), "w") as fh: fh.write(render_html(result))
    f = result["facts"]
    print(f"{f.get('name')} ({f.get('symbol')}) mint={f.get('mint')}")
    print(f"price={fmt_usd(f.get('price_usd'))} mcap={fmt_usd(f.get('market_cap_usd'))} "
          f"liquidity={fmt_usd(f.get('total_reserve_usd'))} risk={f['risk_score']}/100 {f['verdict']}")
    print(f"report -> {a.out}")
    if a.json:
        print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
