import { RotateCcw, Search } from "lucide-react";

import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select } from "@/components/ui/select";
import type { Branch } from "@/types/branch";
import type { StudentQueryParams } from "@/types/student";

interface StudentFiltersBarProps {
  filters: StudentQueryParams;
  branches: Branch[];
  admissionYears: number[];
  onChange: (next: Partial<StudentQueryParams>) => void;
  onReset: () => void;
}

export function StudentFiltersBar({
  filters,
  branches,
  admissionYears,
  onChange,
  onReset,
}: StudentFiltersBarProps) {
  const statusValue = filters.is_active === undefined ? "all" : filters.is_active ? "active" : "inactive";

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
        <div className="space-y-1.5">
          <Label htmlFor="filter-usn">USN Search</Label>
          <div className="relative">
            <Search className="pointer-events-none absolute top-2.5 left-2.5 h-4 w-4 text-slate-400" />
            <Input
              id="filter-usn"
              placeholder="e.g. 2082408047"
              className="pl-8"
              value={filters.usn ?? ""}
              onChange={(e) => onChange({ usn: e.target.value || undefined, page: 1 })}
            />
          </div>
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="filter-name">Name Search</Label>
          <Input
            id="filter-name"
            placeholder="Student full name"
            value={filters.name ?? ""}
            onChange={(e) => onChange({ name: e.target.value || undefined, page: 1 })}
          />
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="filter-branch">Branch</Label>
          <Select
            id="filter-branch"
            value={filters.branch_id ?? ""}
            onChange={(e) => onChange({ branch_id: e.target.value || undefined, page: 1 })}
          >
            <option value="">All Branches</option>
            {branches.map((branch) => (
              <option key={branch.id} value={branch.id}>
                {branch.code} — {branch.display_name}
              </option>
            ))}
          </Select>
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="filter-year">Admission Year</Label>
          <Select
            id="filter-year"
            value={filters.admission_year !== undefined ? String(filters.admission_year) : ""}
            onChange={(e) =>
              onChange({
                admission_year: e.target.value ? Number(e.target.value) : undefined,
                page: 1,
              })
            }
          >
            <option value="">All Years</option>
            {admissionYears.map((yr) => (
              <option key={yr} value={String(yr)}>
                {yr}
              </option>
            ))}
          </Select>
        </div>

        <div className="space-y-1.5">
          <Label htmlFor="filter-status">Status</Label>
          <Select
            id="filter-status"
            value={statusValue}
            onChange={(e) => {
              const val = e.target.value;
              onChange({
                is_active: val === "all" ? undefined : val === "active",
                page: 1,
              });
            }}
          >
            <option value="all">All Statuses</option>
            <option value="active">Active Only</option>
            <option value="inactive">Inactive Only</option>
          </Select>
        </div>

        <div className="flex items-end gap-2">
          <div className="flex-1 space-y-1.5">
            <Label htmlFor="filter-sort">Sort By</Label>
            <Select
              id="filter-sort"
              value={`${filters.sort_by ?? "usn"}:${filters.sort_order ?? "asc"}`}
              onChange={(e) => {
                const [sortBy, sortOrder] = e.target.value.split(":") as [
                  StudentQueryParams["sort_by"],
                  StudentQueryParams["sort_order"],
                ];
                onChange({ sort_by: sortBy, sort_order: sortOrder, page: 1 });
              }}
            >
              <option value="usn:asc">USN (A–Z)</option>
              <option value="usn:desc">USN (Z–A)</option>
              <option value="full_name:asc">Name (A–Z)</option>
              <option value="admission_year:desc">Year (Newest)</option>
              <option value="created_at:desc">Recently Added</option>
            </Select>
          </div>

          <Button type="button" variant="outline" size="icon" onClick={onReset} title="Reset filters" aria-label="Reset filters">
            <RotateCcw className="h-4 w-4" />
          </Button>
        </div>
      </div>
    </div>
  );
}
