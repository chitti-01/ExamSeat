import { DoorOpen, Pencil, Power, Search, Trash2 } from "lucide-react";
import { useState } from "react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Select } from "@/components/ui/select";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { useBlocks, useDeleteBlock, useUpdateBlock } from "@/hooks/useBlocks";
import type { Block, BlockQueryParams } from "@/types/block";

interface BlockManagementPanelProps {
  onEditBlock: (block: Block) => void;
  onViewBlockRooms: (block: Block) => void;
}

export function BlockManagementPanel({ onEditBlock, onViewBlockRooms }: BlockManagementPanelProps) {
  const [filters, setFilters] = useState<BlockQueryParams>({ page: 1, page_size: 20, sort_by: "code" });
  const [actionError, setActionError] = useState<string | null>(null);

  const blocksQuery = useBlocks(filters);
  const updateBlockMutation = useUpdateBlock();
  const deleteBlockMutation = useDeleteBlock();

  const items = blocksQuery.data?.items ?? [];

  const handleToggleActive = async (block: Block) => {
    setActionError(null);
    try {
      await updateBlockMutation.mutateAsync({
        blockId: block.id,
        payload: { is_active: !block.is_active },
      });
    } catch (error) {
      setActionError(error instanceof Error ? error.message : "Failed to update block status.");
    }
  };

  const handleDelete = async (block: Block) => {
    setActionError(null);
    try {
      await deleteBlockMutation.mutateAsync(block.id);
    } catch (error) {
      setActionError(error instanceof Error ? error.message : "Cannot delete block.");
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xs sm:flex-row sm:items-center sm:justify-between">
        <div className="relative flex-1 sm:max-w-sm">
          <Search className="pointer-events-none absolute top-2.5 left-2.5 h-4 w-4 text-slate-400" />
          <Input
            aria-label="Search blocks"
            placeholder="Search blocks by code, name, or location"
            className="pl-8"
            value={filters.search ?? ""}
            onChange={(e) => setFilters((prev) => ({ ...prev, search: e.target.value || undefined, page: 1 }))}
          />
        </div>

        <Select
          aria-label="Filter blocks by status"
          className="sm:w-44"
          value={filters.is_active === undefined ? "all" : filters.is_active ? "active" : "inactive"}
          onChange={(e) => {
            const val = e.target.value;
            setFilters((prev) => ({
              ...prev,
              is_active: val === "all" ? undefined : val === "active",
              page: 1,
            }));
          }}
        >
          <option value="all">All Block Statuses</option>
          <option value="active">Active Only</option>
          <option value="inactive">Inactive Only</option>
        </Select>
      </div>

      {actionError ? (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-700">
          {actionError}
        </div>
      ) : null}

      <Card>
        <CardContent className="p-0">
          {blocksQuery.isLoading ? (
            <div className="p-8 text-center text-sm text-slate-500">Loading blocks...</div>
          ) : blocksQuery.isError ? (
            <div className="p-8 text-center text-sm text-rose-600">Unable to load blocks.</div>
          ) : items.length === 0 ? (
            <div className="p-10 text-center">
              <p className="text-sm font-medium text-slate-800">No campus blocks configured yet</p>
              <p className="mt-1 text-xs text-slate-500">
                Add a block first before registering examination rooms and bench layouts.
              </p>
            </div>
          ) : (
            <Table>
              <TableHeader>
                <TableRow className="bg-slate-50/70">
                  <TableHead>Code</TableHead>
                  <TableHead>Block Name</TableHead>
                  <TableHead>Location</TableHead>
                  <TableHead>Rooms</TableHead>
                  <TableHead>Status</TableHead>
                  <TableHead className="text-right">Actions</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {items.map((block) => (
                  <TableRow key={block.id}>
                    <TableCell className="font-mono text-xs font-semibold text-slate-900">{block.code}</TableCell>
                    <TableCell>
                      <p className="font-medium text-slate-900">{block.name}</p>
                      {block.description ? (
                        <p className="line-clamp-1 text-xs text-slate-500">{block.description}</p>
                      ) : null}
                    </TableCell>
                    <TableCell className="text-xs text-slate-600">{block.location ?? "—"}</TableCell>
                    <TableCell>
                      <Button
                        type="button"
                        variant="outline"
                        size="sm"
                        onClick={() => onViewBlockRooms(block)}
                        className="h-7 px-2.5 text-xs"
                      >
                        <DoorOpen className="h-3.5 w-3.5" />
                        <span>
                          {block.room_count} Room{block.room_count === 1 ? "" : "s"}
                        </span>
                      </Button>
                    </TableCell>
                    <TableCell>
                      <Badge variant={block.is_active ? "success" : "secondary"}>
                        {block.is_active ? "Active" : "Inactive"}
                      </Badge>
                    </TableCell>
                    <TableCell className="text-right">
                      <div className="inline-flex items-center gap-1">
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          onClick={() => onEditBlock(block)}
                          aria-label={`Edit block ${block.code}`}
                          title="Edit block"
                        >
                          <Pencil className="h-4 w-4" />
                        </Button>
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          onClick={() => void handleToggleActive(block)}
                          aria-label={block.is_active ? `Deactivate block ${block.code}` : `Activate block ${block.code}`}
                          title={block.is_active ? "Deactivate block" : "Activate block"}
                        >
                          <Power className={`h-4 w-4 ${block.is_active ? "text-amber-600" : "text-emerald-600"}`} />
                        </Button>
                        <Button
                          type="button"
                          variant="ghost"
                          size="icon"
                          onClick={() => void handleDelete(block)}
                          aria-label={`Delete block ${block.code}`}
                          title="Delete block (only if no rooms exist)"
                        >
                          <Trash2 className="h-4 w-4 text-rose-600" />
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
    </div>
  );
}
