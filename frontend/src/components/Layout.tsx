import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { Briefcase, Cpu, LayoutDashboard, Menu, Sparkles, TrendingUp, X } from "lucide-react";
import { api } from "../api";
import { Logo } from "./Logo";
import { vars } from "./ui";

const NAV = [
  { to: "/", label: "Overview", Icon: LayoutDashboard, color: "var(--coral)" },
  { to: "/jobs", label: "Explore jobs", Icon: Briefcase, color: "var(--amber)" },
  { to: "/skills", label: "Skills", Icon: TrendingUp, color: "var(--mint)" },
  { to: "/predict", label: "Role predictor", Icon: Sparkles, color: "var(--pink)" },
  { to: "/lab", label: "Model lab", Icon: Cpu, color: "var(--violet)" },
];

type Status = "checking" | "ok" | "degraded" | "down";

const STATUS_LABEL: Record<Status, string> = {
  checking: "Checking the API…",
  ok: "API online",
  degraded: "API online · a model or data file is missing",
  down: "API not reachable (an online free server may need about a minute to wake up)",
};
const STATUS_COLOR: Record<Status, string> = {
  checking: "var(--muted)",
  ok: "var(--mint)",
  degraded: "var(--amber)",
  down: "var(--coral)",
};

function ApiStatus() {
  const [status, setStatus] = useState<Status>("checking");

  useEffect(() => {
    let alive = true;
    const check = () => {
      api
        .health()
        .then((health) => {
          if (alive) setStatus(health.status === "ok" ? "ok" : "degraded");
        })
        .catch(() => {
          if (alive) setStatus("down");
        });
    };
    check();
    const id = window.setInterval(check, 15000);
    return () => {
      alive = false;
      window.clearInterval(id);
    };
  }, []);

  return (
    <div className="flex items-center gap-2.5 rounded-xl border border-white/10 bg-white/[0.04] px-3 py-2 text-sm" role="status">
      <span className="status-dot" style={vars({ "--dot": STATUS_COLOR[status] })} />
      <span className="t-muted">{STATUS_LABEL[status]}</span>
    </div>
  );
}

function SidebarBody({ route, onNavigate }: { route: string; onNavigate?: () => void }) {
  return (
    <div className="flex h-full flex-col">
      <a href="#/" onClick={onNavigate} className="group flex items-center px-2" aria-label="SkillScope home">
        <Logo wordmark />
      </a>

      <nav className="mt-10 space-y-1.5" aria-label="Main">
        {NAV.map(({ to, label, Icon, color }) => {
          const active = route === to;
          return (
            <a
              key={to}
              href={`#${to}`}
              onClick={onNavigate}
              aria-current={active ? "page" : undefined}
              className={`nav-link ${active ? "nav-active" : ""}`}
              style={vars({ "--c": color })}
            >
              <span className="nav-icon">
                <Icon size={18} />
              </span>
              <span>{label}</span>
            </a>
          );
        })}
      </nav>

      <div className="mt-auto space-y-4 px-1 pb-2 pt-8">
        <ApiStatus />
        <p className="t-dim px-1 text-xs leading-relaxed">
          Live listings from{" "}
          <a className="underline decoration-white/30 underline-offset-2 hover:text-white" href="https://www.arbeitnow.com" target="_blank" rel="noopener noreferrer">
            Arbeitnow
          </a>{" "}
          and{" "}
          <a className="underline decoration-white/30 underline-offset-2 hover:text-white" href="https://remotive.com" target="_blank" rel="noopener noreferrer">
            Remotive
          </a>
          . Every job links back to its source.
        </p>
      </div>
    </div>
  );
}

export default function Layout({ route, children }: { route: string; children: ReactNode }) {
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  return (
    <div className="relative min-h-screen">
      <div className="blob blob-1" aria-hidden="true" />
      <div className="blob blob-2" aria-hidden="true" />
      <div className="blob blob-3" aria-hidden="true" />
      <div className="dots" aria-hidden="true" />

      {/* Desktop sidebar */}
      <aside className="fixed inset-y-0 left-0 z-20 hidden w-72 border-r border-white/10 bg-[#0d0a13]/70 p-6 backdrop-blur-xl lg:block">
        <SidebarBody route={route} />
      </aside>

      {/* Mobile top bar and slide-in menu */}
      <header className="sticky top-0 z-30 flex items-center justify-between border-b border-white/10 bg-[#0d0a13]/80 px-4 py-3 backdrop-blur-xl lg:hidden">
        <a href="#/" className="group" aria-label="SkillScope home">
          <Logo size={34} wordmark />
        </a>
        <button type="button" className="btn btn-ghost btn-sm" onClick={() => setOpen(true)} aria-label="Open menu">
          <Menu size={18} />
        </button>
      </header>

      <div
        className={`fixed inset-0 z-40 bg-black/60 backdrop-blur-sm transition-opacity duration-300 lg:hidden ${open ? "opacity-100" : "pointer-events-none opacity-0"}`}
        onClick={() => setOpen(false)}
        aria-hidden="true"
      />
      <aside
        className={`fixed inset-y-0 left-0 z-50 w-72 border-r border-white/10 bg-[#120d1a] p-6 transition-transform duration-300 lg:hidden ${open ? "translate-x-0" : "-translate-x-full"}`}
        aria-label="Menu"
      >
        <button type="button" className="btn btn-ghost btn-sm absolute right-4 top-4" onClick={() => setOpen(false)} aria-label="Close menu">
          <X size={18} />
        </button>
        <SidebarBody route={route} onNavigate={() => setOpen(false)} />
      </aside>

      <main className="relative z-10 lg:pl-72">
        <div className="mx-auto max-w-6xl px-4 py-8 sm:px-6 lg:px-10 lg:py-12">{children}</div>
      </main>
    </div>
  );
}