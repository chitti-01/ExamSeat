import type { LucideIcon } from "lucide-react";
import { ArrowLeft, Info } from "lucide-react";
import { Link } from "react-router-dom";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";

interface ModulePlaceholderPageProps {
  title: string;
  description: string;
  icon: LucideIcon;
  plannedCapabilities: readonly string[];
  targetPhase: string;
}

export function ModulePlaceholderPage({
  title,
  description,
  icon: Icon,
  plannedCapabilities,
  targetPhase,
}: ModulePlaceholderPageProps) {
  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <div className="flex items-center gap-2.5">
            <h2 className="text-xl font-semibold tracking-tight text-slate-900">{title}</h2>
            <Badge variant="outline">{targetPhase} Placeholder</Badge>
          </div>
          <p className="mt-1 text-sm text-slate-500">{description}</p>
        </div>

        <Button asChild variant="outline" size="sm">
          <Link to="/">
            <ArrowLeft className="h-4 w-4" />
            <span>Back to Dashboard</span>
          </Link>
        </Button>
      </div>

      <Card>
        <CardHeader>
          <div className="flex items-center gap-3">
            <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-slate-100 text-[#1e3a5f]">
              <Icon className="h-5 w-5" />
            </div>
            <div>
              <CardTitle>Module Foundation Ready</CardTitle>
              <CardDescription>
                No university records, seating calculations, or generated PDFs are loaded in Phase 1.
              </CardDescription>
            </div>
          </div>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex items-start gap-2.5 rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-600">
            <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#1e3a5f]" />
            <span>
              This view is an architectural navigation placeholder created during Phase 1 initialization. Domain models
              and verified university workflows will be connected in {targetPhase}.
            </span>
          </div>

          <div>
            <h4 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-400">
              Planned Scope
            </h4>
            <ul className="space-y-2 text-sm text-slate-600">
              {plannedCapabilities.map((item) => (
                <li key={item} className="flex items-center gap-2.5">
                  <span className="h-1.5 w-1.5 rounded-full bg-[#1e3a5f]" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
