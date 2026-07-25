import { BrowserRouter, Routes, Route } from "react-router-dom";
import Home from "./pages/Home";
import PlayVsAI from "./pages/PlayVsAI";
import Spectate from "./pages/Spectate";
import "./styles/index.css";

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/play" element={<PlayVsAI />} />
        <Route path="/spectate" element={<Spectate />} />
      </Routes>
    </BrowserRouter>
  );
}

export default App;