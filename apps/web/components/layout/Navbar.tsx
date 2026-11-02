
"use client";

import Link from "next/link";
import { Suspense } from "react";
import { usePathname } from "next/navigation";

const links = [
  { label: "Home", href: "/" },
  { label: "Projects", href: "/projects" },
  { label: "About", href: "/about" },
];

function NavbarContent() {
  const pathname = usePathname();

  const isActive = (href: string) =>
    href === "/"
      ? pathname === "/"
      : pathname === href || pathname.startsWith(`${href}/`);

  return (
    <nav className="relative z-50 mt-5 grid min-h-[78px] grid-cols-[1fr_auto_1fr] items-center rounded-[22px] border border-white/[0.09] bg-[#0e1014]/90 px-5 backdrop-blur-xl sm:px-8">

      {/* Logo */}
      <Link href="/" className="flex w-fit items-center gap-3">
        <span className="flex h-11 w-11 items-center justify-center rounded-2xl border border-white/[0.09] bg-white/[0.04] text-xl text-[#a5b4fc] transition-all duration-300 hover:border-[#a5b4fc]/40 hover:bg-[#a5b4fc]/10">
          ◈
        </span>
        <span className="font-serif text-xl font-bold tracking-tight text-white sm:text-2xl">
          Agent<span className="text-[#a5b4fc]">Cloud</span>
        </span>
      </Link>

      {/* Main navigation */}
      <div className="hidden w-[360px] grid-cols-3 items-center md:grid">
        {links.map((item) => {
          const active = isActive(item.href);

          return (
            <Link
              key={item.href}
              href={item.href}
              className={`group relative flex justify-center rounded-full px-4 py-3 font-serif text-[15px] transition-all duration-300 ${
                active
                  ? "text-white"
                  : "text-[#929aaa] hover:bg-white/[0.045] hover:text-[#c4ccff]"
              }`}
            >
              {item.label}
              <span
                className={`absolute bottom-1 h-[2px] rounded-full bg-[#a5b4fc] transition-all duration-300 ${
                  active
                    ? "w-5 opacity-100"
                    : "w-0 opacity-0 group-hover:w-5 group-hover:opacity-100"
                }`}
              />
            </Link>
          );
        })}
      </div>

      {/* Get started */}
      <div className="flex items-center justify-end">
        <Link
          href="/login"
          className="rounded-full bg-white px-4 py-3 font-serif text-xs font-semibold text-[#090a0d] transition-all duration-300 hover:-translate-y-0.5 hover:bg-[#dce3ff] sm:px-5 sm:text-sm"
        >
          Get started
          <span className="ml-1">↗</span>
        </Link>
      </div>

      {/* Mobile navigation */}
      <div className="col-span-3 grid grid-cols-3 border-t border-white/[0.07] py-2 md:hidden">
        {links.map((item) => {
          const active = isActive(item.href);

          return (
            <Link
              key={item.href}
              href={item.href}
              className={`py-2 text-center font-serif text-xs transition ${
                active ? "text-[#a5b4fc]" : "text-[#929aaa]"
              }`}
            >
              {item.label}
            </Link>
          );
        })}
      </div>
    </nav>
  );
}

export default function Navbar() {
  return (
    <Suspense
      fallback={
        <div className="relative z-50 mt-5 min-h-[78px] rounded-[22px] border border-white/[0.09] bg-[#0e1014]/90" />
      }
    >
      <NavbarContent />
    </Suspense>
  );
}
