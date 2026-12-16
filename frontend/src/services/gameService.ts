import api from './api';
import type {
  Game,
  GameCoachResponse,
  GameDetails,
  MoveExplainResponse,
  PlayerAnalytics,
  PlayerInsightsResponse,
} from '../types/game';

interface GamesResponse {
  items: Game[];
  limit: number;
  offset: number;
}

export interface BackendHealth {
  name: string;
  status: string;
  gemini_configured?: boolean;
}

export async function getBackendHealth(): Promise<BackendHealth> {
  const response = await api.get<BackendHealth>('/');
  return response.data;
}

export async function getMyGames(limit = 50, offset = 0): Promise<Game[]> {
  const response = await api.get<GamesResponse>('/api/v1/games', {
    params: { limit, offset },
  });
  return response.data.items;
}

export interface GameImportRequest {
  game_url: string;
  username: string;
  depth: number;
  include_ai_coaching?: boolean;
}

export interface PgnImportRequest {
  pgn: string;
  depth: number;
  include_ai_coaching?: boolean;
}

export interface GameImportResponse {
  game_id?: string;
  database_game_id: string;
  source: string;
  persistence_status?: string;
  status?: string;
  ai_configured?: boolean;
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

export async function importPgnGame(
  payload: PgnImportRequest
): Promise<GameImportResponse> {
  const response = await api.post<GameImportResponse>(
    '/api/v1/analysis/pgn-game',
    payload
  );
  return response.data;
}

export async function getGameById(gameId: string): Promise<GameDetails> {
  const response = await api.get<GameDetails>(`/api/v1/games/${gameId}`);
  return response.data;
}

export async function deleteGameById(gameId: string): Promise<void> {
  await api.delete(`/api/v1/games/${gameId}`);
}

export async function explainMove(
  gameId: string,
  ply: number,
  force = false
): Promise<MoveExplainResponse> {
  const response = await api.post<MoveExplainResponse>(
    `/api/v1/games/${gameId}/moves/${ply}/explain`,
    null,
    { params: { force } }
  );
  return response.data;
}

export async function coachAllGameMoves(
  gameId: string,
  force = false
): Promise<GameCoachResponse> {
  const response = await api.post<GameCoachResponse>(
    `/api/v1/games/${gameId}/coach`,
    null,
    { params: { force } }
  );
  return response.data;
}

export async function getPlayerAnalytics(
  username: string
): Promise<PlayerAnalytics> {
  const response = await api.get<PlayerAnalytics>(
    `/api/v1/players/${encodeURIComponent(username)}/analytics`
  );
  return response.data;
}

export async function getPlayerInsights(
  username: string
): Promise<PlayerInsightsResponse> {
  const response = await api.get<PlayerInsightsResponse>(
    `/api/v1/players/${encodeURIComponent(username)}/insights`
  );
  return response.data;
}
