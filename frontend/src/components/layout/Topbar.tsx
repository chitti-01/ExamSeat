import { LogOut, Menu, ShieldCheck } from "lucide-react";
import { useLocation, useNavigate } from "react-router-dom";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { useOptionalAuth } from "@/context/AuthContext";
import { useApiHealth, useDatabaseHealth } from "@/hooks/useHealth";
import { NAVIGATION_ITEMS } from "@/types/navigation";

interface TopbarProps {
  onOpenMobileMenu: () => void;
}

export function Topbar({ onOpenMobileMenu }: TopbarProps) {
  const { pathname } = useLocation();
  const navigate = useNavigate();
  const auth = useOptionalAuth();
  const apiHealth = useApiHealth();
  const dbHealth = useDatabaseHealth();

  const currentNav =
    NAVIGATION_ITEMS.find((item) => (item.path === "/" ? pathname === "/" : pathname.startsWith(item.path))) ??
    NAVIGATION_ITEMS[0];

  const isApiOnline = apiHealth.isSuccess && apiHealth.data.status === "ok";
  const isDbConnected = dbHealth.isSuccess && dbHealth.data.database === "connected";
  const isChecking = apiHealth.isLoading || dbHealth.isLoading;

  let statusVariant: "success" | "warning" | "outline" = "outline";
  let statusText = "API Offline";
  let dotClass = "bg-slate-400";

  if (isChecking) {
    statusVariant = "outline";
    statusText = "Checking Services...";
    dotClass = "bg-slate-400 animate-pulse";
  } else if (isApiOnline && isDbConnected) {
    statusVariant = "success";
    statusText = "API & DB Connected";
    dotClass = "bg-emerald-500";
  } else if (isApiOnline) {
    statusVariant = "warning";
    statusText = "API Online · DB Offline";
    dotClass = "bg-amber-500";
  }

  return (
    <header className="sticky top-0 z-30 flex h-16 shrink-0 items-center justify-between border-b border-slate-200 bg-white/95 px-4 backdrop-blur-xs sm:px-6">
      <div className="flex items-center gap-3">
        <Button
          type="button"
          variant="outline"
          size="icon"
          onClick={onOpenMobileMenu}
          className="lg:hidden"
          aria-label="Open navigation menu"
        >
          <Menu className="h-4 w-4" />
        </Button>

        <div>
          <div className="flex items-center gap-2 text-xs text-slate-400">
            <span>ExamSeat</span>
            <span>/</span>
            <span className="font-medium text-slate-600">{currentNav.label}</span>
          </div>
          <h1 className="text-base font-semibold tracking-tight text-slate-900 sm:text-lg">
            {currentNav.label}
          </h1>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <Badge variant={statusVariant} className="hidden sm:inline-flex">
          <span className={`h-2 w-2 rounded-full ${dotClass}`} />
          <span>{statusText}</span>
        </Badge>

        <div className="flex items-center gap-2.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5">
          <ShieldCheck className="h-4 w-4 text-[#1e3a5f]" />
          <div className="text-left leading-tight">
            <p className="text-xs font-medium text-slate-800">
              {auth?.user ? auth.user.full_name : "Controller Office"}
            </p>
            <p className="text-[10px] text-slate-500">
              {auth?.user ? auth.user.role : "RBAC Session"}
            </p>
          </div>
        </div>
        {auth?.isAuthenticated ? (
          <Button
            type="button"
            variant="outline"
            size="sm"
            onClick={async () => {
              await auth.logout();
              navigate("/login", { replace: true });
            }}
            aria-label="Sign Out"
          >
            <LogOut className="mr-1.5 h-3.5 w-3.5" />
            <span className="hidden sm:inline">Sign Out</span>
          </Button>
        ) : null}
      </div>
    </header>
  );
}
