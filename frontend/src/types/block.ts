export interface BlockSummary {
  id: string;
  code: string;
  name: string;
  is_active: boolean;
}

export interface Block extends BlockSummary {
  description: string | null;
  location: string | null;
  room_count: number;
  active_room_count: number;
  created_at: string;
  updated_at: string;
}

export interface BlockStats {
  total_blocks: number;
  active_blocks: number;
  inactive_blocks: number;
  total_rooms: number;
}

export interface BlockQueryParams {
  search?: string;
  is_active?: boolean;
  page?: number;
  page_size?: number;
  sort_by?: "code" | "name" | "location" | "room_count" | "created_at";
  sort_order?: "asc" | "desc";
}

export interface BlockCreateInput {
  code: string;
  name: string;
  description?: string | null;
  location?: string | null;
  is_active?: boolean;
}

export interface BlockUpdateInput {
  code?: string;
  name?: string;
  description?: string | null;
  location?: string | null;
  is_active?: boolean;
}

export interface BlockDeleteResponse {
  deleted_block_id: string;
  code: string;
  message: string;
}
