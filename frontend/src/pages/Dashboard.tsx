
import { useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext';
import { getMyGames } from '../services/gameService';
import type { Game } from '../types/game';
import ImportGameForm from '../components/ImportGameForm';
import { Link } from 'react-router-dom';
export default function Dashboard() {
  const { user, signOut } = useAuth();

  const [games, setGames] = useState<Game[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    async function loadGames() {
      try {
        const data = await getMyGames();
        setGames(data);
      } catch (err) {
        console.error(err);
        setError('Unable to load your games. Please try again.');
      } finally {
        setLoading(false);
      }
    }

    loadGames();
  }, []);

  async function handleLogout() {
    const { error } = await signOut();

    if (error) {
      console.error('Logout failed:', error.message);
    }
  }

  async function refreshGames() {
    try {
      const data = await getMyGames();
      setGames(data);
      setError('');
    } catch (err) {
      console.error(err);
      setError('Unable to refresh your games.');
    }
  }
  return (
    <main>
      <header>
        <h1>ChessSensei</h1>
        <p>{user?.email}</p>
        <button onClick={handleLogout}>Logout</button>
      </header>
        <ImportGameForm onImported={refreshGames} />
      <section>
        <h2>Your Chess Library</h2>
        <p>Your imported and analyzed games.</p>

        {loading && <p>Loading games...</p>}

        {error && <p>{error}</p>}

        {!loading && !error && games.length === 0 && (
          <p>
            No games yet. Import your first Chess.com game to get started.
          </p>
        )}

        {!loading && !error && games.length > 0 && (
          <div>
            {games.map((game) => (
              <article key={game.id}>
                <h3>
                  {game.white_player} vs {game.black_player}
                </h3>

                <p>Result: {game.result}</p>
                <p>Opening: {game.opening ?? 'Unknown'}</p>
                <p>Platform: {game.platform}</p>
                <p>Moves analyzed: {game.total_moves}</p>
                <p>Status: {game.analysis_status}</p>
                <p>
                  Imported: {new Date(game.created_at).toLocaleDateString()}
                </p>
                <Link to={`/games/${game.id}`}>
                  View Analysis →
                </Link>
              </article>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}