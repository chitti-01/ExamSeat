export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface Branch {
  id: string;
  code: string;
  name: string;
  display_name: string;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface BranchCreateInput {
  code: string;
  name: string;
  display_name: string;
  is_active?: boolean;
}

export interface BranchUpdateInput {
  code?: string;
  name?: string;
  display_name?: string;
  is_active?: boolean;
}
