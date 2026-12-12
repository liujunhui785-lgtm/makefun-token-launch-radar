# Token Launch Radar (real data)

Ranks protocols with **no token in the DefiLlama snapshot** by implied launch
value. This is the real-data successor of the 120-row sample prototype in
`makefun-both/token-radar/`; the sample board is not used here.

Contest context (owner-supplied, not re-verified here): make.fun, $1,325
prize, deadline **Dec 14, 10:00 UTC**. Nothing has been registered,
submitted, or paid for; no wallet is involved.

## Data source and snapshot date

- Source: DefiLlama public API (free, no key), `GET https://api.llama.fi/protocols`
  (endpoint verified against the official docs,
  https://api-docs.defillama.com/llms-free.txt).
- Snapshot: fetched **2026-12-12** (exact UTC timestamp in
  `board.json -> source.fetchedAtUtc`). Re-run `python3 build_board.py`
  to refresh; the timestamp and funnel counts update with it.

## Filters (funnel counts recorded in `board.json -> filterFunnel`)

Snapshot of 9,237 protocols → 4,472 with no token in DefiLlama
(`symbol` is `-`/empty **and** no `gecko_id`, `cmcId`, or `mcap`) →
524 with TVL ≥ $1M → **333** after excluding wrapped/staked and
custodial/infrastructure TVL → top **120** by implied FDV on the board.

Excluded categories: CEX, Chain, CeDeFi, Bridge, Canonical Bridge,
Cross Chain Bridge (bridge TVL is predominantly wrapped/bridged assets),
Liquid Staking, Liquid Restaking, Restaking, Restaked BTC, Anchor BTC,
Decentralized BTC, Staking Pool, Stablecoin Wrapper; plus any name
containing `wrapped`/`staked`/`restaked`.

Top of the 2026-12-12 board: Sentora Curator, Steakhouse Financial,
Gauntlet, Veda, USDD, Tydro, RocketSwap Anubis V2, Upshift,
Polymarket International, Defi Saver Asset Management. Total implied
FDV of the 120 rows ≈ $9.5B (heuristic, see model).

## Model

`impliedFdvUsd = tvlUsd × category multiple` — DEX .8, Lending .6,
Yield .5, Bridge .4, Derivatives 1.0, NFT .3, Other .5. DefiLlama
categories map to these buckets in `build_board.py` (`BUCKET`); each row
keeps its original DefiLlama category. Deterministic, **no noise term**
(the sample prototype had one; the real board does not).

`score = clamp(30 + 18·(log10(tvlUsd) − 7) + clamp(change_7d, −10, 10)·0.5, 1, 99)`.
Ranking is by implied FDV; score is informational. This is a heuristic
watchlist, not a valuation and not investment advice.

Each row carries a **compliant genuine-use plan** (verify eligibility and
official terms, use the product genuinely only if you need it, one person /
one account / own wallet, no multi-account farming or volume washing,
re-check official rules before any claim). There is no farming/刷量 plan.

## What could not be verified (`board.json -> unverified`)

- Token status is inferred **only** from DefiLlama fields at snapshot time;
  it was not independently verified protocol by protocol. A token may
  exist, may launch after the snapshot, or may belong to a parent
  company/product (e.g. USDD is itself a stablecoin; curator/allocator
  rows may be sub-products of already-tokenized ecosystems). Rows carry
  `flags` for the detectable cases (curator/allocator double-counting,
  product stablecoin, missing official URL).
- Points/airdrop programmes, eligibility, regions and claim rules were
  not verified for any row; **no airdrop is promised**.
- TVL follows DefiLlama's per-protocol methodology and can double-count
  across curators/allocators and the protocols underneath them.
- Implied-FDV multiples are a heuristic, not observed market data.
- Official URLs are as listed by DefiLlama and were not audited.
- The make.fun contest terms/prize/deadline above are owner-supplied and
  were not re-verified in this pass.

## Structure

- `build_board.py` — fetches the public endpoint (or `--input file.json`),
  applies the filters/model, writes `board.json` + `dashboard/`
- `board.json` — 120 real rows with source, funnel, model and unverified list
- `main.ts` — Node 22+ entry: loads and validates `board.json`, prints top 10
  (`node main.ts`)
- `dashboard/` — static page, works offline: board, detail view, filters
  (search / category / primary chain; `?detail=N`, `?cat=`, `?chain=`, `?q=`)
- `screenshots/` — `01-board.png`, `02-detail.png` (#9 Polymarket
  International), `03-filtered.png` (Derivatives), 1400×900. These are
  previews rendered from `board.json` by `make_screenshots.py` in the
  dashboard's layout (no headless browser was available in the build
  environment); retake them from `dashboard/index.html` in a real browser
  before submission if the contest requires literal screenshots.

## Before any real submission

1. Owner confirms the contest terms, eligibility and submission route;
   re-check the Dec 14 10:00 UTC deadline on the official page.
2. Spot-verify token status of at least the top rows against official
   sources; refresh the snapshot close to submission and retake screenshots.
3. Publish as a public repo (MIT) or source bundle only after owner
   confirmation. No registration, wallet, or payment was done in this pass.

License: MIT

[![make.fun](https://make.fun/badge/token-radar-01.svg)](https://make.fun/bounty/token-radar-01)
[![rank](https://make.fun/badge/token-radar-01/liujunhui785-lgtm/makefun-token-launch-radar/rank.svg)](https://make.fun/bounty/token-radar-01)
[![reward](https://make.fun/badge/token-radar-01/liujunhui785-lgtm/makefun-token-launch-radar/reward.svg)](https://make.fun/bounty/token-radar-01)

[View this bounty on make.fun](https://make.fun/bounty/token-radar-01)
