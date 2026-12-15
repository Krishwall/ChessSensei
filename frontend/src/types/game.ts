
export interface Game {
  id: string;
  platform: string;
  external_id: string;
  white_player: string;
  black_player: string;
  result: string;
  opening: string | null;
  eco: string | null;
  analysis_status: string;
  total_moves: number;
  created_at: string;
  analyzed_at: string | null;
}
