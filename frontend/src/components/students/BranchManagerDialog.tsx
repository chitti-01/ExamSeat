import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { useCreateBranch, useUpdateBranch } from "@/hooks/useBranches";
import type { Branch } from "@/types/branch";

interface BranchManagerDialogProps {
  open: boolean;
  branches: Branch[];
  onClose: () => void;
}

export function BranchManagerDialog({ open, branches, onClose }: BranchManagerDialogProps) {
  const createBranchMutation = useCreateBranch();
  const updateBranchMutation = useUpdateBranch();

  const [editingBranch, setEditingBranch] = useState<Branch | null>(null);
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [error, setError] = useState<string | null>(null);

  const resetForm = () => {
    setEditingBranch(null);
    setCode("");
    setName("");
    setDisplayName("");
    setError(null);
  };

  const handleSelectEdit = (branch: Branch) => {
    setEditingBranch(branch);
    setCode(branch.code);
    setName(branch.name);
    setDisplayName(branch.display_name);
    setError(null);
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError(null);
    try {
      if (editingBranch) {
        await updateBranchMutation.mutateAsync({
          branchId: editingBranch.id,
          payload: { code: code.trim(), name: name.trim(), display_name: displayName.trim() },
        });
      } else {
        await createBranchMutation.mutateAsync({
          code: code.trim(),
          name: name.trim(),
          display_name: displayName.trim(),
          is_active: true,
        });
      }
      resetForm();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save branch.");
    }
  };

  const handleToggleBranchActive = async (branch: Branch) => {
    setError(null);
    try {
      await updateBranchMutation.mutateAsync({
        branchId: branch.id,
        payload: { is_active: !branch.is_active },
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update branch status.");
    }
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title="Configurable Branch Master"
      description="Manage university branch codes (e.g., 208, CS) without hardcoding branch mappings."
      maxWidthClass="max-w-3xl"
    >
      <div className="space-y-6">
        <form onSubmit={(e) => void handleSubmit(e)} className="rounded-lg border border-slate-200 bg-slate-50 p-4">
          <p className="mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
            {editingBranch ? `Edit Branch (${editingBranch.code})` : "Add Branch"}
          </p>
          {error ? (
            <div className="mb-3 rounded-md border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
              {error}
            </div>
          ) : null}

          <div className="grid gap-3 sm:grid-cols-3">
            <div className="space-y-1">
              <Label htmlFor="branch-code">Branch Code *</Label>
              <Input
                id="branch-code"
                required
                placeholder="e.g. 208"
                value={code}
                onChange={(e) => setCode(e.target.value)}
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="branch-name">Branch Name *</Label>
              <Input
                id="branch-name"
                required
                placeholder="e.g. Computer Science"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </div>
            <div className="space-y-1">
              <Label htmlFor="branch-display">Display Name *</Label>
              <Input
                id="branch-display"
                required
                placeholder="e.g. CSE"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
              />
            </div>
          </div>

          <div className="mt-3 flex justify-end gap-2">
            {editingBranch ? (
              <Button type="button" variant="outline" size="sm" onClick={resetForm}>
                Cancel Edit
              </Button>
            ) : null}
            <Button
              type="submit"
              size="sm"
              disabled={createBranchMutation.isPending || updateBranchMutation.isPending}
            >
              {editingBranch ? "Update Branch" : "Create Branch"}
            </Button>
          </div>
        </form>

        <div className="rounded-lg border border-slate-200">
          {branches.length === 0 ? (
            <p className="p-6 text-center text-sm text-slate-500">No branches configured yet.</p>
          ) : (
            <Table>
              <TableHeader>
                <TableRow className="bg-slate-50">
                  <TableHead>Code</TableHead>
                  <TableHead>Name</TableHead>
                  <TableHead>Display</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {branches.map((branch) => (
                  <TableRow key={branch.id}>
                    <TableCell className="font-mono text-xs font-semibold">{branch.code}</TableCell>
                    <TableCell>{branch.name}</TableCell>
                    <TableCell>{branch.display_name}</TableCell>
                    <TableCell>
                      <Badge variant={branch.is_active ? "success" : "secondary"}>
                        {branch.is_active ? "Active" : "Inactive"}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="inline-flex gap-1">
                        <Button type="button" variant="ghost" size="sm" onClick={() => handleSelectEdit(branch)}>
                          Edit
                        </Button>
                        <Button
                          type="button"
                          variant="ghost"
                          size="sm"
                          onClick={() => void handleToggleBranchActive(branch)}
                        >
                          {branch.is_active ? "Deactivate" : "Activate"}
                        </Button>
                      </div>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          )}
        </div>
      </div>
    </Dialog>
  );
}
