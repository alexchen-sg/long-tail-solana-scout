# Long Tail Scout — Solana long-tail token due-diligence agent

Built for the **CoinGecko × Superteam "Long Tail" hackathon, AI Agents track**.

Long-tail Solana tokens are where people get hurt: thin pools, retained mint
authority, concentrated holders, wash volume. Long Tail Scout is an autonomous
agent that investigates a token end-to-end and writes a risk memo in which
**every number is traceable to its source URL and fetch time**. It does not
just relay an API response — it plans the investigation, gathers market
structure from CoinGecko, verifies ground truth on Solana mainnet, cross-checks
the two against each other (e.g. CoinGecko supply vs on-chain supply), and
scores risk with explicit, auditable reasons.

## Quick start (judge path — no keys, no installs)

Python 3.10+ standard library only.

```bash
# Live investigation of any Solana mint
python3 scout.py DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263 --out report.md

# Or by name/symbol (resolved through CoinGecko search)
python3 scout.py bonk --out report.md

# Offline replay from the bundled cache — zero network, zero keys
python3 scout.py DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263 \
  --offline --cache-dir samples/cache --out report.md
```

Outputs `report.md` plus `report.html` next to it. Add `--json` for the full
machine-readable result (facts, steps, risk reasons, provenance log).

## What the agent checks

- **Market structure (CoinGecko):** price, market cap, FDV, rank, 24h/7d
  change, ATH drawdown, circulating vs total supply.
- **Pool structure (CoinGecko onchain / GeckoTerminal):** deepest pool, DEX,
  reserve (liquidity), pool age, 24h volume and price move per pool,
  liquidity-to-market-cap ratio, volume-to-liquidity (wash-trading signal).
- **On-chain ground truth (Solana RPC):** mint/freeze authority retained or
  renounced, actual supply and decimals, top-1/top-10 holder concentration,
  latest mint activity.
- **Cross-checks:** CoinGecko-reported supply vs on-chain supply drift;
  liquidity vs market cap; concentration vs pool structure.
- **Verdict:** 0–100 risk score with a line-item reason for every point, plus
  explicit caveats when a source was rate-limited or a token is unlisted —
  the agent says what it could not verify instead of guessing.

## How Coingecko API is used

CoinGecko is the market-data core of the agent:

| Endpoint | Used for |
|---|---|
| `GET /api/v3/search?query=` | Resolve a name/symbol to a CoinGecko coin id |
| `GET /api/v3/coins/{id}` | Market data + the token's Solana mint (`platforms.solana`) |
| `GET /api/v3/coins/solana/contract/{mint}` | Price, market cap, FDV, volume, supply, rank, ATH drawdown for a mint |
| `GET /api/v3/onchain/networks/solana/tokens/{mint}/pools` | DEX pool reserves/age/volume (when a free Demo key is set) |
| GeckoTerminal `GET /api/v2/networks/solana/tokens/{mint}/pools` | Keyless fallback for the same onchain pool data (CoinGecko's onchain product) |

Design choices for the free tier: responses are cached on disk (1h TTL),
requests are paced, 429s back off, and a bundled cache under `samples/cache`
lets anyone reproduce the sample report offline. Setting the optional free
Demo key (`COINGECKO_DEMO_API_KEY`, see `.env.example`) raises limits and
enables the `/onchain/*` endpoints directly. No key is ever committed.

## How Solana is used

Solana mainnet RPC is the verification layer — the agent never trusts market
data alone:

| RPC method | Used for |
|---|---|
| `getAccountInfo` (jsonParsed) on the mint | Mint authority, freeze authority, decimals |
| `getTokenSupply` | True on-chain supply, cross-checked against CoinGecko |
| `getTokenLargestAccounts` | Top-1/top-10 holder concentration |
| `getSignaturesForAddress` on the mint | Latest mint-account activity |

The endpoint defaults to the public `https://api.mainnet-beta.solana.com` and
can be overridden with `SOLANA_RPC_URL` (recommended: your own free RPC —
the public endpoint rate-limits `getTokenLargestAccounts`, and the agent
reports that caveat in the memo rather than failing).

## Configuration

Copy `.env.example` to `.env` (all values optional):

```bash
COINGECKO_DEMO_API_KEY=   # free Demo key from coingecko.com/en/api/pricing
SOLANA_RPC_URL=https://api.mainnet-beta.solana.com
```

## Sample output

See [`samples/bonk-report.md`](samples/bonk-report.md) (generated live) and
the static demo page in [`docs/index.html`](docs/index.html).

![CLI run](docs/screenshot-cli.png)
![Report](docs/screenshot-report.png)

## Limitations

- Holder concentration includes pool vaults/LP accounts; the memo flags this
  and a human should confirm whether the top account is an LP vault.
- Unlisted tokens (no CoinGecko coin page) still get pool + on-chain analysis,
  with the missing market data stated as a caveat.
- Risk score is a triage aid, not financial advice.

## License

MIT. Data by [CoinGecko](https://www.coingecko.com).
