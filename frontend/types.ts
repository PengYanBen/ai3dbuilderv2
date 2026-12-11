export type LicenseOut = {
  license_name: string;
  spdx_id?: string | null;
  license_url?: string | null;
  group: string;
  commercial_use?: boolean | null;
  non_commercial_restriction?: boolean;
  attribution_required?: boolean;
  modification_allowed?: boolean | null;
  redistribution_allowed?: boolean | null;
  share_alike_required?: boolean;
  download_permission?: string;
  license_evidence?: string | null;
  verification_status?: string;
  verification_timestamp?: string | null;
};

export type ComponentOut = {
  component_id: string;
  node_id: number;
  object_name?: string | null;
  semantic_role: string;
  confidence: number;
  bounding_box?: any;
  position?: number[] | null;
  dimensions?: number[] | null;
  vertex_count: number;
  triangle_count: number;
  material_ids?: number[] | null;
};

export type AssetSummary = {
  id: string;
  name: string;
  category?: string | null;
  sub_category?: string | null;
  file_format: string;
  file_size: number;
  triangle_count?: number | null;
  source_provider?: string | null;
  license_spdx?: string | null;
  license_group?: string | null;
  commercial_use?: boolean | null;
  status: string;
  favorite?: boolean;
  thumbnail_url?: string | null;
  created_at?: string | null;
};

export type AssetDetail = {
  id: string;
  name: string;
  original_filename?: string | null;
  file_format: string;
  file_size: number;
  file_hash_sha256?: string | null;
  source_provider?: string | null;
  source_url?: string | null;
  author?: string | null;
  category?: string | null;
  sub_category?: string | null;
  status: string;
  unit?: string | null;
  coordinate_system?: string | null;
  triangle_count?: number | null;
  license?: LicenseOut | null;
  tags: { name: string; source: string; confidence?: number | null }[];
  components: ComponentOut[];
  thumbnail_url?: string | null;
  preview_glb_url?: string | null;
  manifest_url?: string | null;
  created_at?: string | null;
  updated_at?: string | null;
};
