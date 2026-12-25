import type { ReactNode } from "react";
import { Link, Navigate, Route, Routes } from "react-router-dom";
import { getParentToken } from "./api/client";
import HomePage from "./pages/HomePage";
import ParentAuthPage from "./pages/ParentAuthPage";
import ParentDashboardPage from "./pages/ParentDashboardPage";
import PlayPage from "./pages/PlayPage";

function RequireParent({ children }: { children: ReactNode }) {
  return getParentToken() ? children : <Navigate to="/parent" replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<HomePage />} />
      <Route path="/parent" element={<ParentAuthPage />} />
      <Route path="/parent/dashboard" element={<RequireParent><ParentDashboardPage /></RequireParent>} />
      <Route path="/play" element={<PlayPage />} />
      <Route path="*" element={
        <main className="page center">
          <h1>Page not found</h1>
          <Link className="btn" to="/">Back to LifeQuest</Link>
        </main>
      } />
    </Routes>
  );
}
