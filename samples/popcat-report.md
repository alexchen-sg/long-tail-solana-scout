# Long Tail Scout memo — Popcat (POPCAT)

- Mint: `7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr`
- Generated: 2026-12-14T03:05:20+00:00 (UTC)
- **Risk score: 0/100 — LOWER RISK (still verify manually)**

## What the agent did
1. Target looks like a Solana mint: `7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr`
2. CoinGecko: Popcat (POPCAT), rank 624, price $0.0244, market cap $23.88M
3. Found 10 pools (top page); deepest is POPCAT / SOL on raydium with $1.96M reserve; combined reserve $2.47M (top-10 pools only; CEX liquidity not included)
4. On-chain: supply 979,930,408, decimals 9, mint authority renounced, freeze authority renounced

## Key numbers (each traceable to Sources below)

| Metric | Value |
|---|---|
| Price | $0.0244 |
| Market cap | $23.88M |
| FDV | $23.88M |
| Total DEX reserve (liquidity) | $2.47M |
| Liquidity / market cap | 10.34% |
| 24h volume | $3.06M |
| On-chain supply | 979,930,408 |
| Mint authority | renounced (null) |
| Freeze authority | renounced (null) |
| Top-1 / top-10 holder share | unavailable (RPC rate limit) |

## Risk reasons
- +0 CoinGecko supply matches on-chain supply (cross-check passed)

## Pools (CoinGecko onchain)

| Pool | DEX | Reserve | 24h volume | 24h price Δ | Created |
|---|---|---|---|---|---|
| POPCAT / SOL | raydium | $1.96M | $78.63K | -1.3% | 2023-12-12T22:00:11Z |
| POPCAT / USDC | raydium | $440.77K | $23.21K | -1.1% | 2023-12-14T00:01:11Z |
| POPCAT / Coinomi | orca | $42.10K | $401.99 | -2.8% | 2025-11-21T08:25:35Z |
| POPCAT / SOL | orca | $8.34K | $244.61 | -1.5% | 2026-05-01T00:03:14Z |
| POPDOG / POPCAT | stonkfun | $2.13K | $600.79 | +0.1% | 2026-11-04T17:24:33Z |
| FWOG / POPCAT | meteora | $2.59K | $259.42 | +0.1% | 2024-09-08T11:34:00Z |
| POPCAT / TOPCAT | raydium | $7.05K | $40.57 | +0.0% | 2026-09-18T23:11:51Z |
| POPCAT / USDC | orca | $1.28K | $204.22 | -1.3% | 2024-03-13T18:35:02Z |
| POPCAT / SPX | raydium | $2.76K | $74.10 | -1.1% | 2024-06-04T02:32:00Z |
| POPCAT / SOL | orca | $4.04K | $17.05 | -2.4% | 2023-12-16T04:53:02Z |

## Caveats
- Holder concentration unavailable this run (Solana getTokenLargestAccounts HTTP 308 for https://api.mainnet-beta.solana.com); public RPC rate-limits this call — re-run or set SOLANA_RPC_URL to your own endpoint

## Sources

- CoinGecko coin by Solana contract — https://api.coingecko.com/api/v3/coins/solana/contract/7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr?localization=false&tickers=false&community_data=false&developer_data=false (live, fetched 2026-12-14T03:04:44+00:00)
- CoinGecko GeckoTerminal pools — https://api.geckoterminal.com/api/v2/networks/solana/tokens/7GCihgDB8fe6KNjn2MYtkzZcRjQy3t9GHdC8uHYmW2hr/pools?page=1 (live, fetched 2026-12-14T03:04:48+00:00)
- Solana getAccountInfo(mint) — https://api.mainnet-beta.solana.com (live, fetched 2026-12-14T03:04:52+00:00)
- Solana getTokenSupply — https://api.mainnet-beta.solana.com (live, fetched 2026-12-14T03:04:56+00:00)
- Solana getSignaturesForAddress(mint) — https://api.mainnet-beta.solana.com (live, fetched 2026-12-14T03:05:20+00:00)

_Data by CoinGecko (https://www.coingecko.com) and Solana mainnet RPC. Not financial advice._
