import type { LucideIcon } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";

interface StatCardProps {
  title: string;
  value: string;
  helperText: string;
  icon: LucideIcon;
  isPlaceholder?: boolean;
}

export function StatCard({ title, value, helperText, icon: Icon, isPlaceholder = true }: StatCardProps) {
  return (
    <Card className="transition-shadow hover:shadow-sm">
      <CardContent className="p-5">
        <div className="flex items-start justify-between gap-3">
          <div className="space-y-1">
            <p className="text-sm font-medium text-slate-500">{title}</p>
            <div className="flex items-baseline gap-2.5">
              <span className="text-2xl font-bold tracking-tight text-slate-900">{value}</span>
              {isPlaceholder ? (
                <Badge variant="outline" className="text-[11px] font-medium text-slate-500">
                  Placeholder
                </Badge>
              ) : null}
            </div>
          </div>
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-slate-100 text-[#1e3a5f]">
            <Icon className="h-5 w-5" />
          </div>
        </div>
        <p className="mt-3 text-xs leading-relaxed text-slate-500">{helperText}</p>
      </CardContent>
    </Card>
  );
}
