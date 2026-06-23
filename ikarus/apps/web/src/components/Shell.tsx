import { NavLink, Outlet } from "react-router-dom";
import { PlugsConnected, Robot, ShieldChevron, Pulse, SignOut, LinkSimple } from "@phosphor-icons/react";
import type { Icon } from "@phosphor-icons/react";
import { useAuth } from "../lib/auth";

const NAV: { to: string; label: string; icon: Icon }[] = [
  { to: "/runs", label: "Traces", icon: Pulse },
  { to: "/connections", label: "Connections", icon: PlugsConnected },
  { to: "/models", label: "Models", icon: Robot },
  { to: "/connect", label: "Connect", icon: LinkSimple },
];

export function Wordmark({ size = 15 }: { size?: number }) {
  return (
    <span className="inline-flex items-center gap-2 font-semibold tracking-tight text-ink" style={{ fontSize: size }}>
      <span
        className="grid h-6 w-6 place-items-center rounded-[7px] border border-accent-strong"
        style={{ background: "linear-gradient(150deg, rgba(255,122,26,0.28), rgba(255,122,26,0.05))" }}
      >
        <ShieldChevron size={14} weight="fill" className="text-accent" aria-hidden />
      </span>
      Ikarus
    </span>
  );
}

export function Shell() {
  const { email, signOut } = useAuth();
  return (
    <div className="mx-auto flex min-h-[100dvh] max-w-[1400px] flex-col lg:grid lg:grid-cols-[232px_1fr]">
      <a
        href="#main"
        className="sr-only focus:not-sr-only focus:absolute focus:left-4 focus:top-4 focus:z-50 focus:rounded-[8px] focus:border focus:border-line focus:bg-surface focus:px-3 focus:py-2 focus:text-[13px] focus:text-ink"
      >
        Skip to content
      </a>
      <aside className="sticky top-0 z-20 flex items-center gap-3 border-b border-line bg-bg/85 px-4 py-3 backdrop-blur lg:h-[100dvh] lg:flex-col lg:items-stretch lg:gap-0 lg:border-b-0 lg:border-r lg:px-4 lg:py-5 lg:backdrop-blur-none">
        <div className="lg:px-2 lg:pb-6">
          <Wordmark />
          <p className="mt-1 hidden pl-8 text-[11px] leading-tight text-ink-faint lg:block">Prompt-injection defense</p>
        </div>

        <nav className="flex flex-1 flex-row items-center gap-1 overflow-x-auto lg:flex-col lg:items-stretch lg:overflow-visible">
          {NAV.map(({ to, label, icon: Ic }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `pressable flex shrink-0 items-center gap-2.5 rounded-[8px] px-2.5 py-2 text-[13px] font-medium ${
                  isActive ? "bg-surface-2 text-ink" : "text-ink-dim hover:text-ink"
                }`
              }
            >
              {({ isActive }) => (
                <>
                  <Ic size={17} weight={isActive ? "fill" : "regular"} className={isActive ? "text-accent" : ""} aria-hidden />
                  {label}
                </>
              )}
            </NavLink>
          ))}
        </nav>

        <div className="flex items-center gap-2 lg:mt-auto lg:flex-col lg:items-stretch lg:gap-0 lg:border-t lg:border-line lg:pt-4">
          <p className="hidden max-w-[160px] truncate px-2.5 text-[12px] text-ink-dim lg:block" title={email ?? ""}>
            {email ?? "Signed in"}
          </p>
          <button
            onClick={signOut}
            aria-label="Sign out"
            className="pressable flex items-center gap-2 rounded-[8px] px-2.5 py-2 text-[13px] text-ink-dim hover:text-ink lg:mt-2 lg:w-full"
          >
            <SignOut size={16} aria-hidden />
            <span className="hidden lg:inline">Sign out</span>
          </button>
        </div>
      </aside>

      <main id="main" className="min-w-0 px-5 py-6 lg:px-8 lg:py-8">
        <Outlet />
      </main>
    </div>
  );
}

export function PageHeader({ title, subtitle, action }: { title: string; subtitle: string; action?: React.ReactNode }) {
  return (
    <header className="mb-7 flex items-start justify-between gap-4">
      <div>
        <h1 className="text-[22px] font-semibold tracking-tight text-ink text-balance">{title}</h1>
        <p className="mt-1 max-w-xl text-[13px] leading-relaxed text-ink-dim">{subtitle}</p>
      </div>
      {action}
    </header>
  );
}
