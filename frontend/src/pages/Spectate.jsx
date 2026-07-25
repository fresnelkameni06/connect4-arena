/**
 * Mode « spectateur » : deux IA s'affrontent automatiquement.
 *
 * La boucle de jeu est pilotée côté client : à chaque étape, l'agent au
 * trait est sollicité, son coup appliqué, puis l'état revalidé. Une pause
 * permet d'interrompre et de reprendre le déroulement.
 */

import { useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import Board from "../components/board/Board";
import { fetchAgents, fetchMove, fetchState, wake } from "../api/client";

function Spectate() {
  const [agents, setAgents] = useState([]);
  const [agentOne, setAgentOne] = useState("alphabeta");
  const [agentTwo, setAgentTwo] = useState("defensive");
  const [moves, setMoves] = useState([]);
  const [state, setState] = useState(null);
  const [running, setRunning] = useState(false);
  const [lastMove, setLastMove] = useState(null);
  const [lastMetrics, setLastMetrics] = useState(null);

  // `running` est aussi lu dans une closure asynchrone : une ref en
  // conserve la valeur courante sans relancer la boucle.
  const runningRef = useRef(false);

  useEffect(() => {
    wake().catch(() => {});
    fetchAgents().then(setAgents).catch(() => {});
    fetchState([]).then(setState).catch(() => {});
  }, []);

  useEffect(() => {
    runningRef.current = running;
  }, [running]);

  async function step(currentMoves) {
    const player = currentMoves.length % 2 === 0 ? 1 : 2;
    const agent = player === 1 ? agentOne : agentTwo;

    const beforeState = await fetchState(currentMoves);
    if (beforeState.status !== "in_progress") {
      setRunning(false);
      return;
    }

    const move = await fetchMove(currentMoves, agent, { difficulty: "hard" });
    const nextMoves = [...currentMoves, move.column];
    const nextState = await fetchState(nextMoves);

    setMoves(nextMoves);
    setState(nextState);
    setLastMove(computeLastMove(beforeState.grid, move.column));
    setLastMetrics({ agent, ...move });

    if (nextState.status !== "in_progress") {
      setRunning(false);
      return;
    }

    if (runningRef.current) {
      setTimeout(() => step(nextMoves), 500);
    }
  }

  function start() {
    setRunning(true);
    runningRef.current = true;
    step(moves);
  }

  function pause() {
    setRunning(false);
    runningRef.current = false;
  }

  function reset() {
    pause();
    setMoves([]);
    setLastMove(null);
    setLastMetrics(null);
    fetchState([]).then(setState).catch(() => {});
  }

  if (!state) {
    return <div className="app"><p className="status-bar">Chargement…</p></div>;
  }

  const over = state.status !== "in_progress";

  return (
    <div className="app">
      <Link to="/" className="back">← Accueil</Link>
      <h1 className="title">Deux IA s'affrontent</h1>

      <div className="controls">
        <div className="field">
          <label>Joueur 1 (rouge)</label>
          <select value={agentOne} onChange={(e) => setAgentOne(e.target.value)} disabled={running || moves.length > 0}>
            {agents.map((a) => <option key={a.name} value={a.name}>{a.label}</option>)}
          </select>
        </div>
        <div className="field">
          <label>Joueur 2 (jaune)</label>
          <select value={agentTwo} onChange={(e) => setAgentTwo(e.target.value)} disabled={running || moves.length > 0}>
            {agents.map((a) => <option key={a.name} value={a.name}>{a.label}</option>)}
          </select>
        </div>
        {!running ? (
          <button className="primary" onClick={start} disabled={over}>
            {moves.length ? "Reprendre" : "Démarrer"}
          </button>
        ) : (
          <button className="primary" onClick={pause}>Pause</button>
        )}
        <button onClick={reset}>Recommencer</button>
      </div>

      <Board grid={state.grid} disabled lastMove={lastMove} />

      <div className="status-bar">{statusText(state, agents, agentOne, agentTwo)}</div>

      {lastMetrics && (
        <div className="metrics">
          <span>Agent : <strong>{labelOf(agents, lastMetrics.agent)}</strong></span>
          <span>Profondeur : <strong>{lastMetrics.depth}</strong></span>
          <span>Nœuds : <strong>{lastMetrics.nodes.toLocaleString()}</strong></span>
          <span>Temps : <strong>{lastMetrics.elapsed_ms} ms</strong></span>
        </div>
      )}
    </div>
  );
}

function computeLastMove(gridBefore, column) {
  for (let row = gridBefore.length - 1; row >= 0; row--) {
    if (gridBefore[row][column] === 0) return { row, col: column };
  }
  return null;
}

function labelOf(agents, name) {
  return agents.find((a) => a.name === name)?.label ?? name;
}

function statusText(state, agents, one, two) {
  if (state.status === "player_one_wins") return `${labelOf(agents, one)} (rouge) gagne`;
  if (state.status === "player_two_wins") return `${labelOf(agents, two)} (jaune) gagne`;
  if (state.status === "draw") return "Match nul";
  return "\u00A0";
}

export default Spectate;