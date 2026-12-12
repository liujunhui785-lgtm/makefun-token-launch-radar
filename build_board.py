#!/usr/bin/env python3
"""Build the Token Launch Radar board from REAL public DefiLlama data.

Source (free, no key, verified against api-docs.defillama.com):
  GET https://api.llama.fi/protocols  -> [{name, slug, symbol, category,
  chain, chains, tvl, chainTvls, change_1d, change_7d, gecko_id, cmcId,
  mcap, url, ...}]

Filters (all counts are recorded in board.json -> filterFunnel):
  1. No token in the snapshot: symbol in ("-", "", None) AND no gecko_id,
     no cmcId and no mcap. This is DefiLlama's view only; it is NOT an
     independent per-protocol verification (see "unverified" in board.json).
  2. TVL >= USD 1,000,000.
  3. Non-wrapped / non-staked and not custodial/infrastructure TVL:
     excluded categories = CEX, Chain, CeDeFi, Bridge, Canonical Bridge,
     Cross Chain Bridge (bridge TVL is predominantly wrapped/bridged
     assets), Liquid Staking, Liquid Restaking, Restaking, Restaked BTC,
     Anchor BTC, Decentralized BTC, Staking Pool, Stablecoin Wrapper;
     plus any protocol whose name contains wrapped/staked/restaked.
  4. Rank by implied FDV, keep the top 120.

Model (deterministic, no noise term):
  impliedFdvUsd = tvlUsd x category multiple
  multiples: DEX .8, Lending .6, Yield .5, Bridge .4, Derivatives 1.0,
             NFT .3, everything else .5 (DefiLlama category -> bucket map
             below; the original DefiLlama category is kept on each row)
  score = clamp(30 + 18*(log10(tvlUsd)-7) + clamp(change_7d,-10,10)*0.5,
                1, 99), rounded to 1 decimal. Informational only;
                ranking is by impliedFdvUsd.

Usage: python3 build_board.py [--input protocols.json]
Without --input it fetches the live public endpoint. No account, no
wallet, no payment is involved.
"""
import argparse, datetime, json, math, pathlib, re, urllib.request

SOURCE_URL = "https://api.llama.fi/protocols"
MIN_TVL = 1_000_000
TOP_N = 120
EXCLUDED_CATEGORIES = {
    "CEX", "Chain", "CeDeFi",
    "Bridge", "Canonical Bridge", "Cross Chain Bridge",
    "Liquid Staking", "Liquid Restaking", "Restaking", "Restaked BTC",
    "Anchor BTC", "Decentralized BTC", "Staking Pool", "Stablecoin Wrapper",
}
WRAPPED_NAME = re.compile(r"wrapped|staked|restaked", re.I)
MULT = {"DEX": 0.8, "Lending": 0.6, "Yield": 0.5, "Bridge": 0.4,
        "Derivatives": 1.0, "NFT": 0.3, "Other": 0.5}
BUCKET = {
    "Dexs": "DEX", "DEX Aggregator": "DEX",
    "Lending": "Lending", "Uncollateralized Lending": "Lending",
    "CDP": "Lending", "CDP Manager": "Lending", "Collateral Markets": "Lending",
    "Yield": "Yield", "Yield Aggregator": "Yield", "Farm": "Yield",
    "Leveraged Farming": "Yield", "Risk Curators": "Yield",
    "Onchain Capital Allocator": "Yield", "Basis Trading": "Yield",
    "Liquidity Manager": "Yield", "Governance Incentives": "Yield",
    "Derivatives": "Derivatives", "Options": "Derivatives",
    "Options Vault": "Derivatives", "Synthetics": "Derivatives",
    "Prediction Market": "Derivatives", "Interest Rate Derivatives": "Derivatives",
    "NFT Marketplace": "NFT", "NFT Lending": "NFT",
    "NFT Automated Strategies": "NFT",
    "Bridge": "Bridge", "Cross Chain Bridge": "Bridge",
}
CHAIN_TVL_SUFFIXES = ("-staking", "-borrowed", "-pool2", "-vesting",
                      "-OwnTokens", "-treasury", "-offers")
root = pathlib.Path(__file__).parent


def fetch():
    req = urllib.request.Request(
        SOURCE_URL, headers={"User-Agent": "token-radar-real/1.0 (public DefiLlama snapshot)"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def no_token(p):
    return (p.get("symbol") in ("-", "", None)
            and not p.get("gecko_id") and not p.get("cmcId") and not p.get("mcap"))


def primary_chain(p):
    bare = {s.lstrip("-") for s in CHAIN_TVL_SUFFIXES}
    ct = {k: v for k, v in (p.get("chainTvls") or {}).items()
          if isinstance(v, (int, float)) and k not in bare
          and not k.endswith(CHAIN_TVL_SUFFIXES)}
    if ct:
        return max(ct, key=ct.get)
    return p.get("chain") or "Unknown"


def flags(p):
    out = []
    if p["category"] in ("Risk Curators", "Onchain Capital Allocator"):
        out.append("Curator/allocator: TVL may double-count underlying protocols")
    if "USD" in p["name"] or p["category"] in ("CDP", "Dual-Token Stablecoin"):
        out.append("A product stablecoin may exist; only governance-token absence is inferred from DefiLlama")
    if not p.get("url"):
        out.append("No official URL in the DefiLlama record - verify the real site before use")
    return out


def genuine_use_plan(p, chain):
    return [
        "Verify eligibility, region, sanctions and the official terms first; "
        "check the official site" + (f" ({p['url']})" if p.get("url") else " via DefiLlama's listing"),
        f"If you actually need it, use {p['name']} genuinely on {chain}: "
        "small real transactions you would make anyway, keep records",
        "Follow official channels for any points/token announcement; "
        "no announcement is assumed or promised here",
        "One person, one account, your own wallet only - no multi-account "
        "farming, no volume washing, no automation against platform terms",
        "Re-check token status and claim rules from official sources before "
        "any claim; never pay a third party to 'unlock' an airdrop",
    ]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", help="saved /protocols JSON instead of live fetch")
    args = ap.parse_args()
    fetched_at = datetime.datetime.now(datetime.timezone.utc)
    data = json.loads(pathlib.Path(args.input).read_text()) if args.input else fetch()

    funnel = {"protocolsInSnapshot": len(data)}
    step = [p for p in data if no_token(p)]
    funnel["noTokenInSnapshot"] = len(step)
    step = [p for p in step if (p.get("tvl") or 0) >= MIN_TVL]
    funnel["tvlAtLeast1mUsd"] = len(step)
    step = [p for p in step if p.get("category") not in EXCLUDED_CATEGORIES
            and not WRAPPED_NAME.search(p.get("name") or "")]
    funnel["afterWrappedStakedCustodialExclusions"] = len(step)

    rows = []
    for p in step:
        bucket = BUCKET.get(p["category"], "Other")
        tvl = round(float(p["tvl"]))
        ch7 = p.get("change_7d")
        score = round(max(1.0, min(99.0,
                      30 + 18 * (math.log10(tvl) - 7)
                      + max(-10.0, min(10.0, ch7 or 0.0)) * 0.5)), 1)
        chain = primary_chain(p)
        rows.append({
            "rank": 0,
            "protocol": p["name"],
            "slug": p.get("slug"),
            "category": p["category"],
            "modelBucket": bucket,
            "multiple": MULT[bucket],
            "chain": chain,
            "chains": p.get("chains") or [],
            "tvlUsd": tvl,
            # floor(x+0.5) to match JS Math.round in main.ts exactly
            "impliedFdvUsd": math.floor(tvl * MULT[bucket] + 0.5),
            "change1dPct": p.get("change_1d"),
            "change7dPct": ch7,
            "score": score,
            "url": p.get("url") or None,
            "defillamaSymbol": p.get("symbol"),
            "tokenStatus": "No token in DefiLlama snapshot (symbol '-', no "
                           "gecko_id/cmcId/mcap) - not independently verified",
            "flags": flags(p),
            "genuineUsePlan": genuine_use_plan(p, chain),
        })
    rows.sort(key=lambda r: -r["impliedFdvUsd"])
    rows = rows[:TOP_N]
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    funnel["onBoardTop120ByImpliedFdv"] = len(rows)

    out = {
        "sample": False,
        "title": "Token Launch Radar - real DefiLlama snapshot",
        "source": {
            "name": "DefiLlama public API (free, no key)",
            "endpoint": SOURCE_URL,
            "docs": "https://api-docs.defillama.com/llms-free.txt",
            "fetchedAtUtc": fetched_at.isoformat(timespec="seconds"),
            "snapshotDateUtc": fetched_at.date().isoformat(),
        },
        "model": "impliedFdvUsd = tvlUsd x category multiple (DEX .8, "
                 "Lending .6, Yield .5, Bridge .4, Derivatives 1.0, NFT .3, "
                 "Other .5); deterministic, no noise. Score = clamp(30 + "
                 "18*(log10(tvlUsd)-7) + clamp(change_7d,-10,10)*0.5, 1, 99). "
                 "Ranking is by impliedFdvUsd. This is a heuristic watchlist, "
                 "not a valuation and not investment advice.",
        "filters": {
            "noToken": "symbol in ('-','',null) and no gecko_id, cmcId or mcap",
            "minTvlUsd": MIN_TVL,
            "excludedCategories": sorted(EXCLUDED_CATEGORIES),
            "excludedNamePattern": "wrapped|staked|restaked (case-insensitive)",
            "topN": TOP_N,
        },
        "filterFunnel": funnel,
        "unverified": [
            "Token status is inferred only from DefiLlama fields at snapshot "
            "time; it was not independently verified protocol by protocol. "
            "A token may exist, may have launched after the snapshot, or may "
            "belong to a parent company/product (e.g. a stablecoin or a "
            "sub-product of an already-tokenized protocol).",
            "Points/airdrop programmes, eligibility, regions and claim rules "
            "were not verified for any row; no airdrop is promised.",
            "TVL is DefiLlama's methodology per protocol and can double-count "
            "across curators/allocators and underlying protocols.",
            "Implied FDV multiples are a heuristic, not observed market data.",
            "Official URLs are as listed by DefiLlama and were not audited.",
        ],
        "count": len(rows),
        "rows": rows,
    }
    (root / "board.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    (root / "dashboard" / "data.js").write_text(
        "window.BOARD=" + json.dumps(out, ensure_ascii=False) + ";")
    (root / "dashboard" / "index.html").write_text(HTML)
    print("fetchedAtUtc", out["source"]["fetchedAtUtc"], "funnel", funnel)
    print("rows", len(rows), "top", rows[0]["protocol"], rows[0]["impliedFdvUsd"],
          "| #120", rows[-1]["protocol"], rows[-1]["impliedFdvUsd"])


HTML = """<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Token Launch Radar - real data</title>
<style>
*{box-sizing:border-box}body{margin:0;font-family:Inter,system-ui,Arial;background:#0b1020;color:#e8ecf8}
header{padding:28px 36px 10px}h1{margin:0;font-size:34px}.sub{color:#9aa7c7;margin-top:6px;max-width:1100px;line-height:1.5}
.badge{display:inline-block;background:#06351f;color:#5eead4;border:1px solid #5eead455;padding:2px 10px;border-radius:99px;font-size:12px;margin-left:10px;vertical-align:middle}
.stats{display:flex;gap:14px;padding:16px 36px;flex-wrap:wrap}.card{background:#141b33;border:1px solid #26315c;border-radius:14px;padding:14px 18px;min-width:170px}
.card b{font-size:24px;display:block}.card span{color:#9aa7c7;font-size:12px}
.controls{padding:4px 36px 14px;display:flex;gap:10px}select,input{background:#141b33;color:#e8ecf8;border:1px solid #26315c;border-radius:10px;padding:9px 12px;font-size:14px}
table{width:calc(100% - 72px);margin:0 36px 30px;border-collapse:collapse;background:#10172c}
th,td{padding:11px 14px;text-align:left;border-bottom:1px solid #1e2950;font-size:14px}th{color:#9aa7c7;font-size:12px;text-transform:uppercase}
tr.row{cursor:pointer}tr.row:hover{background:#182242}.rank{color:#ffd34d;font-weight:700}.fdv{color:#5eead4;font-weight:700}
#detail{display:none;margin:0 36px 30px;background:#141b33;border:1px solid #26315c;border-radius:14px;padding:20px 24px}
#detail h2{margin:0 0 8px}#detail li{margin:5px 0;color:#c6cfe8}.flag{color:#ffd34d}
a{color:#7dd3fc}
</style></head><body>
<header><h1>Token Launch Radar<span class="badge" id="badge">REAL DATA</span></h1>
<div class="sub" id="subtitle"></div></header>
<div class="stats" id="stats"></div>
<div class="controls"><input id="q" placeholder="Search protocol">
<select id="cat"><option value="">All categories</option></select>
<select id="chain"><option value="">All chains</option></select></div>
<div id="detail"></div>
<table><thead><tr><th>#</th><th>Protocol</th><th>Category</th><th>Primary chain</th><th>TVL</th><th>Implied FDV</th><th>7d TVL</th><th>Score</th></tr></thead>
<tbody id="tbody"></tbody></table>
<script src="data.js"></script><script>
const B=window.BOARD, rows=B.rows, $=id=>document.getElementById(id);
const money=n=>n>=1e9?'$'+(n/1e9).toFixed(2)+'B':n>=1e6?'$'+(n/1e6).toFixed(1)+'M':'$'+Math.round(n/1e3)+'K';
$('badge').textContent='REAL DATA - DefiLlama '+B.source.snapshotDateUtc;
$('subtitle').textContent='Protocols with no token in the DefiLlama snapshot (symbol "-"), '
 +'wrapped/staked, bridge, CEX and chain TVL excluded, ranked by implied launch value '
 +'(TVL x category multiple). Source: '+B.source.endpoint+' fetched '+B.source.fetchedAtUtc
 +'. Token status is not independently verified - see board.json "unverified". Not investment advice.';
$('stats').innerHTML=[['Watchlist',rows.length+' protocols'],
['Total implied FDV',money(rows.reduce((a,r)=>a+r.impliedFdvUsd,0))],
['Top pick',rows[0].protocol],['Snapshot (UTC)',B.source.snapshotDateUtc],
['Model','TVL x category multiple']]
.map(x=>'<div class="card"><b>'+x[1]+'</b><span>'+x[0]+'</span></div>').join('');
[...new Set(rows.map(r=>r.category))].sort().forEach(c=>$('cat').innerHTML+='<option>'+c+'</option>');
[...new Set(rows.map(r=>r.chain))].sort().forEach(c=>$('chain').innerHTML+='<option>'+c+'</option>');
function render(){const q=$('q').value.toLowerCase(),cat=$('cat').value,ch=$('chain').value;
 $('tbody').innerHTML=rows.filter(r=>(!q||r.protocol.toLowerCase().includes(q))&&(!cat||r.category===cat)&&(!ch||r.chain===ch))
 .map(r=>'<tr class="row" onclick="show('+r.rank+')"><td class="rank">'+r.rank+'</td><td><b>'+r.protocol+'</b></td><td>'+r.category+'</td><td>'+r.chain+'</td><td>'+money(r.tvlUsd)+'</td><td class="fdv">'+money(r.impliedFdvUsd)+'</td><td>'+(r.change7dPct==null?'n/a':r.change7dPct.toFixed(1)+'%')+'</td><td>'+r.score+'</td></tr>').join('');}
function show(rank){const r=rows.find(x=>x.rank===rank),d=$('detail');d.style.display='block';
 d.innerHTML='<h2>#'+r.rank+' '+r.protocol+' - '+money(r.impliedFdvUsd)+' implied FDV</h2>'
 +'<div class="sub">'+r.category+' ('+r.modelBucket+' x'+r.multiple+') on '+r.chain
 +' | TVL '+money(r.tvlUsd)+' | Score '+r.score+' | slug '+r.slug
 +(r.url?' | <a href="'+r.url+'">'+r.url+'</a>':'')+'<br>'+r.tokenStatus+'</div>'
 +(r.flags.length?'<p class="flag">Flags: '+r.flags.join('; ')+'</p>':'')
 +'<h3>Genuine-use plan (compliant)</h3><ol>'+r.genuineUsePlan.map(s=>'<li>'+s+'</li>').join('')+'</ol>';}
['q','cat','chain'].forEach(id=>$(id).addEventListener('input',render));
const p=new URLSearchParams(location.search);
if(p.get('cat'))$('cat').value=p.get('cat'); if(p.get('chain'))$('chain').value=p.get('chain');
if(p.get('q'))$('q').value=p.get('q');
render(); if(p.get('detail'))show(+p.get('detail'));
</script></body></html>"""

if __name__ == "__main__":
    main()
