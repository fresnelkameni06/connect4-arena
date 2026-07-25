import { Link } from "react-router-dom";

/** Page d'accueil : choix entre les deux modes de jeu. */
function Home() {
  return (
    <div className="app">
      <h1 className="title">Connect4 Arena</h1>
      <p className="subtitle">Puissance 4 sur grille 6 × 12, contre une IA de recherche adversariale.</p>

      <div className="home-buttons">
        <Link to="/play" className="mode-card">
          <h2>Jouer contre l'IA</h2>
          <p>Affrontez l'agent Alpha-Beta et choisissez sa difficulté.</p>
        </Link>
        <Link to="/spectate" className="mode-card">
          <h2>Regarder deux IA</h2>
          <p>Opposez deux stratégies et observez la partie se dérouler.</p>
        </Link>
      </div>
    </div>
  );
}

export default Home;