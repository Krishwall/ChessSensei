import openingsCatalog from '../data/openings_catalog.json';

export interface OpeningCatalogEntry {
  eco: string | null;
  name: string;
  variation: string | null;
  moves: string[];
}

export interface OpeningMatch extends OpeningCatalogEntry {
  justReached: boolean;
}

const CATALOG = openingsCatalog as OpeningCatalogEntry[];

function normalizeSan(san: string): string {
  return san.replace(/[!?]+$/g, '').trim();
}

export function detectOpeningAtPly(
  playedMoves: string[]
): OpeningMatch | null {
  if (playedMoves.length === 0) return null;

  const normalizedPlayed = playedMoves.map(normalizeSan);
  let best: OpeningCatalogEntry | null = null;

  for (const entry of CATALOG) {
    if (entry.moves.length > normalizedPlayed.length) continue;
    if (best && entry.moves.length <= best.moves.length) continue;

    let matches = true;
    for (let i = 0; i < entry.moves.length; i++) {
      if (normalizeSan(entry.moves[i]) !== normalizedPlayed[i]) {
        matches = false;
        break;
      }
    }

    if (matches) {
      best = entry;
    }
  }

  if (!best) return null;

  return {
    ...best,
    justReached: best.moves.length === normalizedPlayed.length,
  };
}
