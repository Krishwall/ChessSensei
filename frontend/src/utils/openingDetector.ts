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

const MIN_OPENING_PLIES = 5; // Strictly more than 4 plies in PGN
const CATALOG = openingsCatalog as OpeningCatalogEntry[];

function normalizeSan(san: string): string {
  return san.replace(/[!?]+$/g, '').trim();
}

const OPENING_MAP = new Map<string, OpeningCatalogEntry>();
for (const entry of CATALOG) {
  if (entry.moves.length >= MIN_OPENING_PLIES) {
    OPENING_MAP.set(entry.moves.map(normalizeSan).join(' '), entry);
  }
}

export function detectOpeningAtPly(
  playedMoves: string[]
): OpeningMatch | null {
  if (playedMoves.length < MIN_OPENING_PLIES) return null;

  const normalized = playedMoves.map(normalizeSan);

  for (let len = normalized.length; len >= MIN_OPENING_PLIES; len--) {
    const key = normalized.slice(0, len).join(' ');
    const match = OPENING_MAP.get(key);
    if (match) {
      return {
        ...match,
        justReached: match.moves.length === normalized.length,
      };
    }
  }

  return null;
}
