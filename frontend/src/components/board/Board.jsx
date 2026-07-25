/**
 * Grille de jeu 6x12.
 *
 * Le composant est purement présentiel : il reçoit la grille et notifie
 * le clic sur une colonne, sans connaître les règles. La dernière case
 * posée reçoit une classe d'animation pour la chute du pion.
 */

function Board({ grid, onColumnClick, disabled, lastMove }) {
  return (
    <div className="board" style={{ gridTemplateRows: `repeat(${grid.length}, auto)` }}>
      {grid.map((row, rowIndex) => (
        <div className="board-row" key={rowIndex}>
          {row.map((cell, colIndex) => {
            const isLast =
              lastMove && lastMove.row === rowIndex && lastMove.col === colIndex;
            const className = [
              "cell",
              cell === 1 ? "p1" : cell === 2 ? "p2" : "",
              isLast ? "drop" : "",
            ]
              .filter(Boolean)
              .join(" ");
            return (
              <div
                key={colIndex}
                className={className}
                onClick={() => !disabled && onColumnClick?.(colIndex)}
              />
            );
          })}
        </div>
      ))}
    </div>
  );
}

export default Board;