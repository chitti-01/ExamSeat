import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Dialog } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { useCreateBlock, useUpdateBlock } from "@/hooks/useBlocks";
import type { Block } from "@/types/block";

interface BlockFormDialogProps {
  open: boolean;
  block: Block | null;
  onClose: () => void;
}

export function BlockFormDialog({ open, block, onClose }: BlockFormDialogProps) {
  const isEditing = block !== null;
  const createMutation = useCreateBlock();
  const updateMutation = useUpdateBlock();

  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [location, setLocation] = useState("");
  const [description, setDescription] = useState("");
  const [isActive, setIsActive] = useState(true);
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (!open) return;
    setFormError(null);
    if (block) {
      setCode(block.code);
      setName(block.name);
      setLocation(block.location ?? "");
      setDescription(block.description ?? "");
      setIsActive(block.is_active);
    } else {
      setCode("");
      setName("");
      setLocation("");
      setDescription("");
      setIsActive(true);
    }
  }, [open, block]);

  const isPending = createMutation.isPending || updateMutation.isPending;

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setFormError(null);

    const payload = {
      code: code.trim(),
      name: name.trim(),
      location: location.trim() || null,
      description: description.trim() || null,
      is_active: isActive,
    };

    try {
      if (isEditing && block) {
        await updateMutation.mutateAsync({ blockId: block.id, payload });
      } else {
        await createMutation.mutateAsync(payload);
      }
      onClose();
    } catch (error) {
      setFormError(error instanceof Error ? error.message : "Failed to save block.");
    }
  };

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title={isEditing ? `Edit Block — ${block?.code}` : "Add New Block"}
      description="Configure university building blocks used to group examination rooms."
    >
      <form onSubmit={(e) => void handleSubmit(e)} className="space-y-4">
        {formError ? (
          <div className="rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-700">
            {formError}
          </div>
        ) : null}

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-1.5">
            <Label htmlFor="block-code">Block Code *</Label>
            <Input
              id="block-code"
              required
              placeholder="e.g. BLK-A"
              value={code}
              onChange={(e) => setCode(e.target.value)}
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="block-name">Block Name *</Label>
            <Input
              id="block-name"
              required
              placeholder="e.g. Academic Block A"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </div>
          <div className="space-y-1.5 sm:col-span-2">
            <Label htmlFor="block-location">Campus Location</Label>
            <Input
              id="block-location"
              placeholder="e.g. North Academic Quad"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
            />
          </div>
          <div className="space-y-1.5 sm:col-span-2">
            <Label htmlFor="block-description">Description</Label>
            <textarea
              id="block-description"
              rows={3}
              placeholder="Optional building notes or wing description"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              className="w-full rounded-md border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 shadow-xs focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#1e3a5f]/25"
            />
          </div>
        </div>

        <label className="flex items-center gap-2 text-xs font-medium text-slate-700">
          <input
            type="checkbox"
            checked={isActive}
            onChange={(e) => setIsActive(e.target.checked)}
            className="h-4 w-4 rounded border-slate-300"
          />
          <span>Block is active for examination rooms</span>
        </label>

        <div className="flex justify-end gap-2 border-t border-slate-200 pt-4">
          <Button type="button" variant="outline" onClick={onClose}>
            Cancel
          </Button>
          <Button type="submit" disabled={isPending}>
            {isPending ? "Saving..." : isEditing ? "Save Block" : "Create Block"}
          </Button>
        </div>
      </form>
    </Dialog>
  );
}
