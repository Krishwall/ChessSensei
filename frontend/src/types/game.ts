export interface PlayerColorStats {
  color: 'white' | 'black';
  total_moves: number;
  classification_counts: Record<string, number>;
  average_centipawn_loss: number | null;
  average_expected_points_loss: number | null;
  blunders: number;
  mistakes: number;
  inaccuracies: number;
  phase_statistics?: Record<
    string,
    {
      total_moves: number;
      average_centipawn_loss: number | null;
      blunders: number;
      mistakes: number;
      inaccuracies: number;
    }
  >;
}

export interface GameStatistics {
  white?: PlayerColorStats;
  black?: PlayerColorStats;
}

export interface Game {
  id: string;
  platform: string;
  external_id: string | null;
  white_player: string;
  black_player: string;
  result: string | null;
  opening: string | null;
  eco: string | null;
  analysis_status: string;
  total_moves: number;
  statistics?: GameStatistics | null;
  created_at: string;
  analyzed_at: string | null;
}

export interface MoveAnalysis {
  id: string;
  ply: number;
  move_number: number;
  color: 'white' | 'black';
  fen_before: string;
  fen_after: string;
  played_move: string;
  played_move_uci: string;
  best_move: string | null;
  best_move_uci: string | null;
  evaluation: number | null;
  mate: number | null;
  classification: string;
  centipawn_loss: number | null;
  mate_distance_loss: number | null;
  expected_points_loss: number | null;
  game_phase: string | null;
  phase_score: number | null;
  special: string | null;
  principal_variation: string[] | null;
  is_checkmate: boolean;
  engine_depth: number | null;
  coach_feedback: string | null;
}

export interface GameDetails extends Game {
  pgn: string;
  ai_configured?: boolean;
  move_analyses: MoveAnalysis[];
}

export interface MoveExplainResponse {
  ply: number;
  coach_feedback: string;
  cached: boolean;
  source: 'gemini' | 'engine_fallback';
  ai_configured: boolean;
}

export interface GameCoachResponse {
  game_id: string;
  coached_count: number;
  ai_configured: boolean;
  moves: Array<{
    ply: number;
    coach_feedback: string | null;
    source: string;
  }>;
}

export interface PlayerAnalytics {
  username: string;
  platform: string;
  games_analyzed: number;
  total_moves: number;
  results: {
    wins: number;
    draws: number;
    losses: number;
    win_rate: number | null;
  };
  performance: {
    average_cpl: number | null;
    average_expected_points_loss: number | null;
    classification_counts: Record<string, number>;
  };
  phase_performance: Record<
    string,
    {
      moves: number;
      average_cpl: number | null;
      blunders: number;
      mistakes: number;
      inaccuracies: number;
    }
  >;
  opening_frequency: Array<{
    opening: string;
    games: number;
  }>;
  recent_games: Array<{
    game_id: string;
    played_at: string;
    opening: string;
    result: string;
    player_color: string;
    moves: number;
    average_cpl: number | null;
    blunders: number;
  }>;
}

export interface CoachingInsight {
  category: string;
  severity: 'info' | 'medium' | 'high' | 'positive';
  title: string;
  observation: string;
  recommendation: string;
}

export interface PlayerInsightsResponse {
  username: string;
  platform: string;
  analytics: PlayerAnalytics;
  coaching: {
    games_analyzed: number;
    insights_count: number;
    insights: CoachingInsight[];
  };
}
