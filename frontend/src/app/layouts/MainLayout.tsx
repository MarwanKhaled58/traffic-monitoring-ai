import { Link, Outlet } from "react-router-dom";

export default function MainLayout() {
  return (
    <div className="app-shell">
      <header className="app-header">
        <nav className="app-nav">
          <Link to="/">Home</Link>
          <Link to="/recording">Recording</Link>
          <Link to="/draw-line">Draw Line</Link>
          <Link to="/processing">Processing</Link>
          <Link to="/results">Results</Link>
        </nav>
      </header>

      <main className="app-main">
        <Outlet />
      </main>
    </div>
  );
}
