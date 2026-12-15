
import api from './api';
import type { Game } from '../types/game';

interface GamesResponse {
  items: Game[];
  limit: number;
  offset: number;
}

export async function getMyGames(): Promise<Game[]> {
  const response = await api.get<GamesResponse>('/api/v1/games');

  return response.data.items;
}


export interface GameImportRequest {
  game_url: string;
  username: string;
  depth: number;
}

export interface GameImportResponse {
  game_id: string;
  database_game_id: string;
  source: string;
  persistence_status?: string;
  status?: string;
  [key: string]: unknown;
}

export async function importChessComGame(
  payload: GameImportRequest
): Promise<GameImportResponse> {
  const response = await api.post<GameImportResponse>(
    '/api/v1/analysis/chesscom-game',
    payload
  );

  return response.data;
}


export interface MoveAnalysis {
  id: string;
  ply: number;
  move_number: number;
  color: string;
  fen_before: string;
  fen_after: string;
  played_move: string;
  best_move: string | null;
  evaluation: number | null;
  mate: number | null;
  centipawn_loss: number | null;
  classification: string;
  cpl: number | null;
  phase: string | null;
  special: string | null;
  principal_variation: string[] | null;
  engine_depth: number | null;
}

export interface GameDetails extends Game {
  pgn: string;
  move_analyses: MoveAnalysis[];
  statistics: Record<string, unknown> | null;
}

export async function getGameById(
  gameId: string
): Promise<GameDetails> {
  const response = await api.get<GameDetails>(
    `/api/v1/games/${gameId}`
  );

  return response.data;
}
