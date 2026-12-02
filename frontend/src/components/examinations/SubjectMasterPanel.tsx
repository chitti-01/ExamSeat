import { Pencil, Plus, Power, Search } from "lucide-react";
import { useState } from "react";

import { SubjectFormDialog } from "@/components/examinations/SubjectFormDialog";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { useDeactivateSubject, useSubjects, useUpdateSubject } from "@/hooks/useExaminations";
import type { Branch } from "@/types/branch";
import type { Subject, SubjectQueryParams } from "@/types/examination";

interface SubjectMasterPanelProps {
  branches: Branch[];
}

export function SubjectMasterPanel({ branches }: SubjectMasterPanelProps) {
  const [filters, setFilters] = useState<SubjectQueryParams>({ page: 1, page_size: 20 });
  const [dialogOpen, setDialogOpen] = useState(false);
  const [editingSubject, setEditingSubject] = useState<Subject | null>(null);

  const subjectsQuery = useSubjects(filters);
  const deactivateMutation = useDeactivateSubject();
  const updateMutation = useUpdateSubject();

  const items = subjectsQuery.data?.items ?? [];

  const handleToggleActive = (subject: Subject) => {
    if (subject.is_active) {
      void deactivateMutation.mutateAsync(subject.id);
    } else {
      void updateMutation.mutateAsync({ subjectId: subject.id, payload: { is_active: true } });
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-center gap-3">
          <div className="relative w-64">
            <Search className="pointer-events-none absolute top-2.5 left-2.5 h-4 w-4 text-slate-400" />
            <Input
              aria-label="Search subjects"
              placeholder="Search subject code or name"
              className="pl-8"
              value={filters.search ?? ""}
              onChange={(e) => setFilters((prev) => ({ ...prev, search: e.target.value || undefined, page: 1 }))}
            />
          </div>
          <Select
            aria-label="Filter subjects by branch"
            className="w-44"
            value={filters.branch_id ?? ""}
            onChange={(e) => setFilters((prev) => ({ ...prev, branch_id: e.target.value || undefined, page: 1 }))}
          >
            <option value="">All Branches</option>
            {branches.map((b) => (
              <option key={b.id} value={b.id}>
                {b.code} — {b.display_name}
              </option>
            ))}
          </Select>
          <Select
            aria-label="Filter subjects by category"
            className="w-40"
            value={filters.category ?? ""}
            onChange={(e) => setFilters((prev) => ({ ...prev, category: e.target.value || undefined, page: 1 }))}
          >
            <option value="">All Categories</option>
            <option value="regular">Regular</option>
            <option value="elective">Elective</option>
          </Select>
        </div>

        <Button
          type="button"
          size="sm"
          onClick={() => {
            setEditingSubject(null);
            setDialogOpen(true);
          }}
        >
          <Plus className="h-4 w-4" />
          <span>Add Subject</span>
        </Button>
      </div>

      <Card>
        <CardContent className="p-0">
          {subjectsQuery.isLoading ? (
            <div className="p-8 text-center text-sm text-slate-500">Loading subjects...</div>
          ) : items.length === 0 ? (
            <div className="p-10 text-center text-sm text-slate-500">
              No subjects found. Add reusable regular or elective subjects to map them to examinations.
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow className="bg-slate-50/70">
                  <TableHead>Code</TableHead>
                  <TableHead>Subject Name</TableHead>
                  <TableHead>Branch / Sem</TableHead>
                  <TableHead>Category</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {items.map((subj) => (
                  <TableRow key={subj.id}>
                    <TableCell className="font-mono text-xs font-semibold text-slate-900">{subj.code}</TableCell>
                    <TableCell className="font-medium text-slate-800">{subj.name}</TableCell>
                    <TableCell className="text-xs text-slate-600">
                      {subj.branch ? `${subj.branch.code} (${subj.branch.display_name})` : "Cross-Branch / Open"}
                      {subj.semester ? ` · Sem ${subj.semester}` : ""}
                    </TableCell>
                    <TableCell>
                      <Badge variant={subj.category === "elective" ? "default" : "outline"}>{subj.category}</Badge>
                    </TableCell>
                    <TableCell>
                      <Badge variant={subj.is_active ? "success" : "secondary"}>
                        {subj.is_active ? "Active" : "Inactive"}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="inline-flex gap-1">
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          onClick={() => {
                            setEditingSubject(subj);
                            setDialogOpen(true);
                          }}
                          aria-label={`Edit subject ${subj.code}`}
                        >
                          <Pencil className="h-4 w-4" />
                        </Button>
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          onClick={() => handleToggleActive(subj)}
                          aria-label={`Toggle subject ${subj.code}`}
                        >
                          <Power className={`h-4 w-4 ${subj.is_active ? "text-amber-600" : "text-emerald-600"}`} />
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </CardContent>
      </Card>

      <SubjectFormDialog
        open={dialogOpen}
        subject={editingSubject}
        branches={branches}
        onClose={() => {
          setDialogOpen(false);
          setEditingSubject(null);
        }}
      />
    </div>
  );
}
