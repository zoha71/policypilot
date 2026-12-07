"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  BookOpen,
  CheckSquare,
  FileText,
  FlaskConical,
  LayoutDashboard,
  Menu,
  MessageCircleQuestion,
  Scale,
  Settings,
  Sparkles,
  X,
} from "lucide-react";
import { apiFetch, AppSettings } from "@/lib/api";

const NAV_ITEMS = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/documents", label: "Documents", icon: FileText },
  { href: "/ask", label: "Ask PolicyPilot", icon: MessageCircleQuestion },
  { href: "/clauses", label: "Clause Explorer", icon: Scale },
  { href: "/reviews", label: "Human Review", icon: CheckSquare, badgeKey: "pendingReviews" },
  { href: "/prompts", label: "Prompt Library", icon: BookOpen },
  { href: "/testing", label: "Testing & Reports", icon: FlaskConical },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [pendingReviews, setPendingReviews] = useState<number>(0);
  const [mode, setMode] = useState<"demo" | "llm">("demo");

  useEffect(() => {
    let mounted = true;
    const loadMeta = async () => {
      try {
        const [dash, settings] = await Promise.all([
          apiFetch<{ summary: { pending_human_reviews: number } }>("/api/dashboard"),
          apiFetch<AppSettings>("/api/settings"),
        ]);
        if (mounted) {
          setPendingReviews(dash.summary.pending_human_reviews);
          setMode(settings.mode);
        }
      } catch {
        // ignore transient errors
      }
    };
    loadMeta();
    const timer = setInterval(loadMeta, 12000);
    return () => {
      mounted = false;
      clearInterval(timer);
    };
  }, [pathname]);

  const isNavActive = (href: string) => {
    if (href === "/") return pathname === "/";
    if (href === "/documents" && pathname === "/analysis") return true;
    if (href === "/reviews" && pathname === "/audit-log") return true;
    if (
      href === "/testing" &&
      ["/comparison", "/responsible-ai", "/improvements", "/report"].includes(pathname)
    ) {
      return true;
    }
    return pathname === href;
  };

  const SidebarContent = () => (
    <div className="flex flex-col h-full bg-[#FFFFFF] text-[#302632] w-64 shrink-0 border-r border-[#F1E2E9]">
      {/* Brand */}
      <div className="px-6 py-6 border-b border-[#F1E2E9]">
        <Link href="/" className="flex items-center gap-3" onClick={() => setMobileOpen(false)}>
          <div className="w-9 h-9 rounded-xl bg-[#FFF0F5] border border-[#F8C8DC] flex items-center justify-center">
            <Sparkles className="w-5 h-5 text-[#D978A4]" />
          </div>
          <div>
            <div className="text-base font-bold tracking-tight text-[#302632]">PolicyPilot</div>
            <div className="text-[11px] text-[#887985]">Answers You Can Verify</div>
          </div>
        </Link>
      </div>

      {/* 7 Main Navigation Items */}
      <nav className="flex-1 overflow-y-auto px-3.5 py-5 space-y-1">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = isNavActive(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              onClick={() => setMobileOpen(false)}
              className={`flex items-center justify-between px-3.5 py-2.5 rounded-xl text-sm font-medium transition-colors ${
                active
                  ? "bg-[#FFF0F5] text-[#C65F91] border border-[#F8C8DC]"
                  : "text-[#302632] hover:bg-[#FFF7FA] border border-transparent"
              }`}
            >
              <span className="flex items-center gap-3 truncate">
                <Icon className={`w-4 h-4 shrink-0 ${active ? "text-[#D978A4]" : "text-[#887985]"}`} />
                <span className="truncate">{item.label}</span>
              </span>
              {item.badgeKey === "pendingReviews" && pendingReviews > 0 && (
                <span className="ml-2 px-2 py-0.5 text-[11px] font-semibold rounded-full bg-[#FFF0F5] text-[#C65F91] border border-[#F8C8DC]">
                  {pendingReviews}
                </span>
              )}
            </Link>
          );
        })}
      </nav>

      {/* Compact Footer */}
      <div className="p-4 border-t border-[#F1E2E9] bg-[#FFF7FA] space-y-2.5">
        <div className="flex items-center justify-between text-xs">
          <span className="text-[#887985]">Mode</span>
          <span className="px-2 py-0.5 rounded-full text-[11px] font-medium bg-[#FFF0F5] text-[#C65F91] border border-[#F8C8DC]">
            {mode === "llm" ? "Live AI Mode" : "Demo Mode"}
          </span>
        </div>
        <Link
          href="/settings"
          onClick={() => setMobileOpen(false)}
          className="inline-flex items-center gap-1.5 text-xs text-[#887985] hover:text-[#C65F91]"
        >
          <Settings className="w-3.5 h-3.5" /> AI &amp; Threshold Settings
        </Link>
        <p className="text-[11px] text-[#887985] leading-snug">
          Informational retrieval only. Not legal advice.
        </p>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen flex bg-[#FFFFFF] text-[#302632]">
      {/* Desktop Sidebar */}
      <aside className="hidden lg:block sticky top-0 h-screen">
        <SidebarContent />
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-[#302632]/25" onClick={() => setMobileOpen(false)} />
          <div className="relative z-10 flex h-full shadow-xl">
            <SidebarContent />
            <button
              onClick={() => setMobileOpen(false)}
              className="absolute top-4 right-[-44px] p-2 rounded-xl bg-white border border-[#F1E2E9] text-[#302632] shadow-sm"
              aria-label="Close menu"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0 bg-[#FFFFFF]">
        <header className="sticky top-0 z-30 bg-[#FFFFFF]/95 backdrop-blur border-b border-[#F1E2E9] px-5 sm:px-8 py-3.5 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-xl border border-[#F1E2E9] text-[#302632] hover:bg-[#FFF7FA]"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>
            <p className="text-xs text-[#887985]">
              PolicyPilot — Smarter Policy Analysis. Answers You Can Verify.
            </p>
          </div>

          <div className="flex items-center gap-3">
            <span className="hidden md:inline-flex items-center px-3 py-1 rounded-full bg-[#FFF7FA] border border-[#F1E2E9] text-[#887985] text-xs">
              Not legal advice — always verify important items
            </span>
            <Link
              href="/ask"
              className="px-4 py-2 rounded-xl btn-pink text-xs font-semibold shadow-sm"
            >
              Ask a Question
            </Link>
          </div>
        </header>

        <main className="flex-1 px-5 sm:px-8 py-7 max-w-[1200px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
