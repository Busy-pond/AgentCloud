
"use client";

import Link from "next/link";
import { Suspense } from "react";
import { usePathname } from "next/navigation";

const navigation = [
  {
    label: "Home",
    href: "/",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
        <path d="m3 10 9-7 9 7v10a1 1 0 0 1-1 1h-5v-6H9v6H4a1 1 0 0 1-1-1z" />
      </svg>
    ),
  },
  {
    label: "Projects",
    href: "/projects",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
        <rect x="3" y="4" width="18" height="16" rx="2" />
        <path d="M8 4v16M13 8h4M13 12h4M13 16h4" />
      </svg>
    ),
  },
  {
    label: "About",
    href: "/about",
    icon: (
      <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.6">
        <circle cx="12" cy="12" r="9" />
        <path d="M12 11v5M12 8h.01" />
      </svg>
    ),
  },
];

function SidebarContent() {
  const pathname = usePathname();

  return (
    <aside className="fixed left-0 top-0 z-50 flex h-screen w-[88px] flex-col items-center border-r border-white/[0.08] bg-[#090d18] py-5">
      <Link
        href="/"
        aria-label="AgentCloud home"
        className="group flex h-12 w-12 items-center justify-center rounded-2xl border border-white/[0.09] bg-white/[0.04] text-[#a5b4fc] shadow-lg transition duration-300 hover:border-[#899bff]/40 hover:bg-[#899bff]/10"
      >
        <span className="text-2xl transition-transform duration-300 group-hover:rotate-12">
          ◈
        </span>
      </Link>

      <div className="mt-6 h-px w-10 bg-white/[0.08]" />

      <nav className="mt-10 flex flex-1 flex-col items-center gap-5">
        {navigation.map((item) => {
          const active =
            item.href === "/"
              ? pathname === "/"
              : pathname === item.href ||
                pathname.startsWith(`${item.href}/`);

          return (
            <div key={item.href} className="group relative">
              <Link
                href={item.href}
                aria-label={item.label}
                aria-current={active ? "page" : undefined}
                className={`relative flex h-12 w-12 items-center justify-center rounded-xl border transition-all duration-200 ${
                  active
                    ? "border-[#899bff]/25 bg-[#899bff]/[0.12] text-[#a5b4fc]"
                    : "border-transparent text-[#78849a] hover:border-white/[0.08] hover:bg-white/[0.05] hover:text-white"
                }`}
              >
                {active && (
                  <span className="absolute -left-[19px] h-6 w-[3px] rounded-full bg-[#a5b4fc]" />
                )}

                <span className="h-[19px] w-[19px]">
                  {item.icon}
                </span>
              </Link>

              <span className="pointer-events-none absolute left-[62px] top-1/2 z-50 -translate-y-1/2 translate-x-1 whitespace-nowrap rounded-lg border border-white/10 bg-[#151922] px-3 py-2 font-serif text-xs text-white opacity-0 shadow-xl transition-all duration-200 group-hover:translate-x-0 group-hover:opacity-100">
                {item.label}
              </span>
            </div>
          );
        })}
      </nav>

      <div className="group relative">
        <div className="flex h-11 w-11 items-center justify-center rounded-full border border-[#899bff]/30 bg-[#899bff]/10 font-serif text-sm font-semibold text-[#a5b4fc]">
          A
        </div>

        <span className="pointer-events-none absolute left-[62px] top-1/2 z-50 -translate-y-1/2 translate-x-1 whitespace-nowrap rounded-lg border border-white/10 bg-[#151922] px-3 py-2 font-serif text-xs text-white opacity-0 shadow-xl transition-all duration-200 group-hover:translate-x-0 group-hover:opacity-100">
          AgentCloud Workspace
        </span>
      </div>
    </aside>
  );
}

export default function Sidebar() {
  return (
    <Suspense
      fallback={
        <aside className="fixed left-0 top-0 z-50 h-screen w-[88px] border-r border-white/[0.08] bg-[#090d18]" />
      }
    >
      <SidebarContent />
    </Suspense>
  );
}
