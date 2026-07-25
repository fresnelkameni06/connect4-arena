/**
 * Client HTTP de l'API Connect4 Arena.
 *
 * Toute communication réseau passe par ce module : l'URL de base est lue
 * dans une variable d'environnement, ce qui permet de pointer vers le
 * serveur local en développement et vers l'API déployée en production
 * sans modifier le code.
 */

const BASE_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

async function request(path, options) {
  const response = await fetch(`${BASE_URL}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) {
    const detail = await response.json().catch(() => ({}));
    throw new Error(detail.detail || `Erreur ${response.status}`);
  }
  return response.json();
}

/** Réveille le serveur (utile après une mise en veille de l'hébergeur). */
export const wake = () => request("/health", { method: "GET" });

/** Récupère la liste des agents disponibles. */
export const fetchAgents = () => request("/api/agents", { method: "GET" });

/** Reconstruit l'état d'une partie à partir des coups joués. */
export const fetchState = (moves) =>
  request("/api/state", { method: "POST", body: JSON.stringify({ moves }) });

/** Demande le coup d'un agent sur la position courante. */
export const fetchMove = (moves, agent, options = {}) =>
  request("/api/move", {
    method: "POST",
    body: JSON.stringify({ moves, agent, ...options }),
  });