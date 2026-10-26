import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Menu, X, ChevronDown, LogOut, Settings, UserRound, Stethoscope } from "lucide-react";
import { paths } from "../../routes/paths";
import { SidebarContent } from "./Sidebar";
import { signOut, useUser } from "../../auth/session";
import { DarkModeToggle } from "../ui/DarkModeToggle";
import { displayName } from "../../utils/format";

export function Topbar({ title }: { title?: string }) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const user = useUser();
  const navigate = useNavigate();

  return (
    <>
      <header className="sticky top-0 z-30 flex h-16 items-center justify-between border-b border-ink-200 bg-surface-raised/90 px-4 backdrop-blur sm:px-6">
        <div className="flex items-center gap-3">
          <button
            className="rounded-lg p-2 text-ink-500 hover:bg-ink-100 lg:hidden"
            onClick={() => setMobileOpen(true)}
            aria-label="Open menu"
          >
            <Menu className="h-5 w-5" />
          </button>
          <div className="flex items-center gap-2 lg:hidden">
            <div className="flex h-7 w-7 items-center justify-center rounded-md bg-forest-700 text-white dark:bg-forest-500">
              <Stethoscope className="h-4 w-4" />
            </div>
            <span className="font-display text-sm font-bold text-ink-900">RenalSense</span>
          </div>
          {title && <h1 className="hidden font-display text-base font-semibold text-ink-900 lg:block">{title}</h1>}
        </div>

        <div className="flex items-center gap-1.5">
          <DarkModeToggle />
          <div className="relative">
          <button
            onClick={() => setProfileOpen((v) => !v)}
            className="flex items-center gap-2 rounded-lg px-2 py-1.5 hover:bg-ink-100"
          >
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-forest-100 text-xs font-bold text-forest-700">
              {user.name.slice(0, 1).toUpperCase()}
            </div>
            <span className="hidden max-w-[12rem] truncate text-sm font-medium text-ink-700 sm:inline">{displayName(user.name)}</span>
            <ChevronDown className="h-4 w-4 text-ink-400" />
          </button>

          {profileOpen && (
            <>
              <div className="fixed inset-0 z-10" onClick={() => setProfileOpen(false)} />
              <div className="soft-pop absolute right-0 z-20 mt-2 w-52 overflow-hidden rounded-lg border border-ink-200 bg-surface-raised py-1.5 shadow-lg">
                <Link
                  to={paths.profile}
                  className="flex w-full items-center gap-2.5 px-3.5 py-2.5 text-sm text-ink-600 hover:bg-ink-50"
                  onClick={() => setProfileOpen(false)}
                >
                  <UserRound className="h-4 w-4" /> Profile
                </Link>
                <Link
                  to={paths.settings}
                  className="flex w-full items-center gap-2.5 px-3.5 py-2.5 text-sm text-ink-600 hover:bg-ink-50"
                  onClick={() => setProfileOpen(false)}
                >
                  <Settings className="h-4 w-4" /> Settings
                </Link>
                <div className="my-1 border-t border-ink-100" />
                <button
                  type="button"
                  className="flex w-full items-center gap-2.5 px-3.5 py-2.5 text-sm text-[var(--color-risk-very_high)] hover:bg-[var(--color-risk-very_high-bg)]"
                  onClick={async () => {
                    setProfileOpen(false);
                    await signOut();
                    navigate(paths.login, { replace: true });
                  }}
                >
                  <LogOut className="h-4 w-4" /> Logout
                </button>
              </div>
            </>
          )}
          </div>
        </div>
      </header>

      {mobileOpen && (
        <div className="fixed inset-0 z-40 lg:hidden">
          <div className="absolute inset-0 bg-ink-900/40" onClick={() => setMobileOpen(false)} />
          <div className="soft-pop absolute inset-y-0 left-0 w-72 bg-surface-raised px-4 py-5 shadow-xl">
            <button
              className="absolute right-3 top-3 rounded-lg p-1.5 text-ink-400 hover:bg-ink-100"
              onClick={() => setMobileOpen(false)}
              aria-label="Close menu"
            >
              <X className="h-5 w-5" />
            </button>
            <SidebarContent onNavigate={() => setMobileOpen(false)} />
          </div>
        </div>
      )}
    </>
  );
}
