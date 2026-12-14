# Long Tail Scout memo — Bonk (BONK)

- Mint: `DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263`
- Generated: 2026-12-14T03:04:36+00:00 (UTC)
- **Risk score: 25/100 — ELEVATED RISK**

## What the agent did
1. Target looks like a Solana mint: `DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263`
2. CoinGecko: Bonk (BONK), rank 158, price $0.0000019, market cap $167.52M
3. Found 10 pools (top page); deepest is Bonk / SOL on orca with $182.77K reserve; combined reserve $529.91K (top-10 pools only; CEX liquidity not included)
4. On-chain: supply 87,994,253,397,865, decimals 5, mint authority renounced, freeze authority renounced

## Key numbers (each traceable to Sources below)

| Metric | Value |
|---|---|
| Price | $0.0000019 |
| Market cap | $167.52M |
| FDV | $167.52M |
| Total DEX reserve (liquidity) | $529.91K |
| Liquidity / market cap | 0.32% |
| 24h volume | $11.31M |
| On-chain supply | 87,994,253,397,865 |
| Mint authority | renounced (null) |
| Freeze authority | renounced (null) |
| Top-1 / top-10 holder share | unavailable (RPC rate limit) |

## Risk reasons
- +25 Liquidity is only 0.3% of market cap — exits move price hard
- +0 CoinGecko supply matches on-chain supply (cross-check passed)

## Pools (CoinGecko onchain)

| Pool | DEX | Reserve | 24h volume | 24h price Δ | Created |
|---|---|---|---|---|---|
| Bonk / SOL | orca | $182.77K | $67.76K | +0.8% | 2026-05-01T00:00:04Z |
| Bonk / USDC | meteora | $146.42K | $34.47K | +0.7% | 2026-05-01T01:08:20Z |
| Bonk / USDC | zerofi | $57.29K | $43.21K | +0.1% | 2026-06-16T19:28:58Z |
| Bonk / SOL | orca | $45.42K | $2.03K | +0.2% | 2023-07-05T14:33:04Z |
| Bonk / SOL | meteora | $16.72K | $1.62K | -0.2% | 2024-03-19T03:11:43Z |
| Bonk / USDC | orca | $30.10K | $344.27 | +1.5% | 2023-07-05T14:33:05Z |
| Bonk / SOL 0.25% | raydium-clmm | $18.89K | $443.87 | +1.0% | 2024-02-08T02:04:35Z |
| Bonk / USDC | raydium | $19.08K | $427.85 | +0.6% | 2023-01-05T08:16:55Z |
| Bonk / SOL | meteora | $4.96K | $898.57 | +0.3% | 2024-03-19T03:11:43Z |
| Bonnie / Bonk | raydium | $8.26K | $459.55 | +0.4% | 2026-10-20T14:45:03Z |

## Caveats
- Holder concentration unavailable this run (offline and no cache for Solana getTokenLargestAccounts: https://api.mainnet-beta.solana.com); public RPC rate-limits this call — re-run or set SOLANA_RPC_URL to your own endpoint

## Sources

- CoinGecko coin by Solana contract — https://api.coingecko.com/api/v3/coins/solana/contract/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263?localization=false&tickers=false&community_data=false&developer_data=false (cache, fetched 2026-12-14T02:56:57+00:00)
- CoinGecko GeckoTerminal pools — https://api.geckoterminal.com/api/v2/networks/solana/tokens/DezXAZ8z7PnrnRJjz3wXBoRgixCa6xjnB7YaB1pPB263/pools?page=1 (cache, fetched 2026-12-14T02:57:01+00:00)
- Solana getAccountInfo(mint) — https://api.mainnet-beta.solana.com (cache, fetched 2026-12-14T02:57:04+00:00)
- Solana getTokenSupply — https://api.mainnet-beta.solana.com (cache, fetched 2026-12-14T02:57:08+00:00)
- Solana getSignaturesForAddress(mint) — https://api.mainnet-beta.solana.com (cache, fetched 2026-12-14T02:58:08+00:00)

_Data by CoinGecko (https://www.coingecko.com) and Solana mainnet RPC. Not financial advice._
