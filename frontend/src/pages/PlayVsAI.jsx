/**
 * Mode « joueur contre IA ».
 *
 * Le joueur humain est le joueur 1 et ouvre la partie. Après chaque coup
 * humain, l'état est validé par le serveur, puis l'IA est sollicitée. La
 * grille reste réactive : les appels réseau ne bloquent pas l'affichage.
 */

import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Board from "../components/board/Board";
import { fetchAgents, fetchMove, fetchState, wake } from "../api/client";

const DIFFICULTIES = ["easy", "medium", "hard", "expert"];

function PlayVsAI() {
  const [moves, setMoves] = useState([]);
  const [state, setState] = useState(null);
  const [difficulty, setDifficulty] = useState("hard");
  const [thinking, setThinking] = useState(false);
  const [lastMove, setLastMove] = useState(null);
  const [error, setError] = useState(null);

  // Réveille le serveur et charge le plateau vide au montage.
  useEffect(() => {
    wake().catch(() => {});
    fetchState([]).then(setState).catch((e) => setError(e.message));
  }, []);

  const columns = state?.columns ?? 12;
  const over = state?.status && state.status !== "in_progress";

  async function play(column) {
    if (thinking || over) return;
    setError(null);

    const humanMoves = [...moves, column];
    setMoves(humanMoves);
    setLastMove(computeLastMove(state.grid, column));

    let next;
    try {
      next = await fetchState(humanMoves);
      setState(next);
    } catch (e) {
      setError(e.message);
      return;
    }
    if (next.status !== "in_progress") return;

    // Tour de l'IA.
    setThinking(true);
    try {
      const move = await fetchMove(humanMoves, "alphabeta", { difficulty });
      const aiMoves = [...humanMoves, move.column];
      const aiState = await fetchState(aiMoves);
      setMoves(aiMoves);
      setState(aiState);
      setLastMove(computeLastMove(next.grid, move.column));
    } catch (e) {
      setError(e.message);
    } finally {
      setThinking(false);
    }
  }

  function reset() {
    setMoves([]);
    setLastMove(null);
    setError(null);
    fetchState([]).then(setState).catch((e) => setError(e.message));
  }

  if (!state) {
    return (
      <div className="app">
        <p className="status-bar">{error || "Chargement…"}</p>
      </div>
    );
  }

  return (
    <div className="app">
      <Link to="/" className="back">← Accueil</Link>
      <h1 className="title">Jouer contre l'IA</h1>

      <div className="controls">
        <div className="field">
          <label>Difficulté</label>
          <select
            value={difficulty}
            onChange={(e) => setDifficulty(e.target.value)}
            disabled={moves.length > 0 && !over}
          >
            {DIFFICULTIES.map((d) => (
              <option key={d} value={d}>{d}</option>
            ))}
          </select>
        </div>
        <button className="primary" onClick={reset}>Recommencer</button>
      </div>

      <div className="column-buttons">
        {Array.from({ length: columns }, (_, c) => (
          <button
            key={c}
            onClick={() => play(c)}
            disabled={thinking || over || !state.available_columns.includes(c)}
          >
            ↓
          </button>
        ))}
      </div>

      <Board grid={state.grid} onColumnClick={play} disabled={thinking || over} lastMove={lastMove} />

      <div className="status-bar">{statusText(state, thinking, error)}</div>
    </div>
  );
}

/** Déduit la position du dernier pion posé, pour l'animation. */
function computeLastMove(gridBefore, column) {
  // La grille est affichée de haut en bas ; on cherche la première case
  // vide en partant du bas de la colonne.
  for (let row = gridBefore.length - 1; row >= 0; row--) {
    if (gridBefore[row][column] === 0) return { row, col: column };
  }
  return null;
}

function statusText(state, thinking, error) {
  if (error) return `⚠ ${error}`;
  if (thinking) return "L'IA réfléchit…";
  if (state.status === "player_one_wins") return "Vous avez gagné 🎉";
  if (state.status === "player_two_wins") return "L'IA a gagné";
  if (state.status === "draw") return "Match nul";
  return "À vous de jouer";
}

export default PlayVsAI;