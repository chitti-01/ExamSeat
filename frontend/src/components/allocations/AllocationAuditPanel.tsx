import { History } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import type { AllocationAuditLog } from "@/types/allocation";

interface AllocationAuditPanelProps {
  logs: AllocationAuditLog[];
  isLoading?: boolean;
}

export function AllocationAuditPanel({ logs, isLoading = false }: AllocationAuditPanelProps) {
  return (
    <Card>
      <CardHeader>
        <CardTitle className="flex items-center gap-2 text-base">
          <History className="h-5 w-5 text-[#1e3a5f]" />
          <span>Allocation Audit Trail ({logs.length})</span>
        </CardTitle>
        <CardDescription>
          Immutable log of allocation generation, manual seat adjustments, swaps, conflict resolutions, and status transitions.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {isLoading ? (
          <p className="py-6 text-center text-sm text-slate-500">Loading audit history...</p>
        ) : logs.length === 0 ? (
          <p className="py-6 text-center text-sm text-slate-500">No audit entries recorded yet.</p>
        ) : (
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Timestamp</TableHead>
                <TableHead>Action</TableHead>
                <TableHead>Actor</TableHead>
                <TableHead>Reason</TableHead>
                <TableHead>Changes</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {logs.map((entry) => (
                <TableRow key={entry.id}>
                  <TableCell className="whitespace-nowrap text-xs text-slate-500">
                    {new Date(entry.created_at).toLocaleString()}
                  </TableCell>
                  <TableCell>
                    <Badge variant="outline" className="font-mono text-[11px]">
                      {entry.action}
                    </Badge>
                  </TableCell>
                  <TableCell className="text-xs font-medium text-slate-700">{entry.performed_by}</TableCell>
                  <TableCell className="max-w-xs text-xs text-slate-600">{entry.reason || "—"}</TableCell>
                  <TableCell className="max-w-sm font-mono text-[11px] text-slate-600">
                    {entry.old_value ? <div>Old: {JSON.stringify(entry.old_value)}</div> : null}
                    {entry.new_value ? <div>New: {JSON.stringify(entry.new_value)}</div> : null}
                  </TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        )}
      </CardContent>
    </Card>
  );
}
