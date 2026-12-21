import { NavLink, Outlet } from "react-router-dom";

const links = [
  { to: "/", label: "City overview" },
  { to: "/monitoring", label: "Environmental monitoring" },
  { to: "/geographic", label: "Geographic analysis" },
  { to: "/quality", label: "Data quality" },
  { to: "/cluster", label: "Cassandra cluster" },
];

export default function Layout() {
  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">TN</div>
          <div>
            <div className="brand-title">Tunis Smart City</div>
            <div className="brand-sub">IoT monitoring console</div>
          </div>
        </div>

        <nav className="nav">
          {links.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              end={link.to === "/"}
              className={({ isActive }) => `nav-item ${isActive ? "active" : ""}`}
            >
              <span className="nav-dot" />
              {link.label}
            </NavLink>
          ))}
        </nav>

        <div className="sidebar-foot">
          <div className="foot-label">Scope</div>
          <div className="foot-value">Tunis · 5 neighborhoods</div>
          <div className="foot-small">Centre Ville, La Marsa, Ariana, Carthage, El Manar</div>
        </div>
      </aside>

      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}
