"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import clsx from "clsx";
import {
  LayoutDashboard, Briefcase, Users, CalendarClock, Sparkles, BarChart3, Settings,
} from "lucide-react";

const nav = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/jobs", label: "Jobs", icon: Briefcase },
  { href: "/candidates", label: "Candidates", icon: Users },
  { href: "/interviews", label: "Interviews", icon: CalendarClock },
  { href: "/copilot", label: "Copilot", icon: Sparkles },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
];

export function Sidebar() {
  const path = usePathname();
  return (
    <aside className="hidden md:flex w-60 shrink-0 flex-col border-r border-line bg-surface px-3 py-4">
      <div className="flex items-center gap-2 px-2 pb-5">
        <div className="grid h-7 w-7 place-items-center rounded-lg bg-accent text-white">
          <Sparkles size={15} />
        </div>
        <div className="leading-tight">
          <div className="text-sm font-semibold">Recruit<span className="text-accent">AI</span></div>
          <div className="text-2xs text-ink-3">FieldAssist</div>
        </div>
      </div>
      <nav className="flex flex-col gap-0.5">
        {nav.map(({ href, label, icon: Icon }) => {
          const active = href === "/" ? path === "/" : path.startsWith(href);
          return (
            <Link
              key={href}
              href={href}
              className={clsx(
                "focusable flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm transition-colors",
                active ? "bg-accent-weak text-accent font-medium" : "text-ink-2 hover:bg-surface-2 hover:text-ink",
              )}
            >
              <Icon size={16} />
              {label}
            </Link>
          );
        })}
      </nav>
      <div className="mt-auto">
        <Link href="/settings" className="focusable flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm text-ink-2 hover:bg-surface-2">
          <Settings size={16} /> Admin
        </Link>
      </div>
    </aside>
  );
}
