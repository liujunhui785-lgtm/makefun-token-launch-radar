// Token Launch Radar - real-data entry (Node 22+, no dependencies)
// Reads board.json (built by build_board.py from the public DefiLlama
// snapshot), validates it, and prints the top of the board.
// Regenerate data with: python3 build_board.py
import { readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

export type Row = {
  rank: number; protocol: string; slug: string | null; category: string;
  modelBucket: string; multiple: number; chain: string; chains: string[];
  tvlUsd: number; impliedFdvUsd: number; change1dPct: number | null;
  change7dPct: number | null; score: number; url: string | null;
  tokenStatus: string; flags: string[]; genuineUsePlan: string[];
};

export const MULT: Record<string, number> = {
  DEX: 0.8, Lending: 0.6, Yield: 0.5, Bridge: 0.4,
  Derivatives: 1.0, NFT: 0.3, Other: 0.5,
};
export const impliedFdv = (tvlUsd: number, bucket: string) =>
  Math.round(tvlUsd * (MULT[bucket] ?? MULT.Other));

export function loadBoard(path = join(dirname(fileURLToPath(import.meta.url)), "board.json")) {
  const board = JSON.parse(readFileSync(path, "utf8"));
  if (board.sample !== false) throw new Error("board.json is sample data, not the real snapshot");
  if (board.count !== board.rows.length) throw new Error("count does not match rows length");
  for (const [i, r] of board.rows.entries()) {
    if (r.rank !== i + 1) throw new Error(`rank gap at row ${i}`);
    if (r.impliedFdvUsd !== impliedFdv(r.tvlUsd, r.modelBucket))
      throw new Error(`implied FDV mismatch for ${r.protocol}`);
    if (i > 0 && board.rows[i - 1].impliedFdvUsd < r.impliedFdvUsd)
      throw new Error("rows are not sorted by implied FDV");
  }
  return board;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const board = loadBoard();
  console.log(`Token Launch Radar - ${board.count} protocols, DefiLlama snapshot ${board.source.fetchedAtUtc}`);
  console.log(`Source: ${board.source.endpoint} (free public API, no key)`);
  for (const r of board.rows.slice(0, 10))
    console.log(`#${r.rank} ${r.protocol} (${r.category}, ${r.chain}) TVL $${(r.tvlUsd / 1e6).toFixed(1)}M -> implied FDV $${(r.impliedFdvUsd / 1e6).toFixed(1)}M, score ${r.score}`);
  console.log("Token status is inferred from DefiLlama fields only; see board.json 'unverified'. Not investment advice.");
}
