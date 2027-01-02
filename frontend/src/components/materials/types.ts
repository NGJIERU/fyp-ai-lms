export interface Material {
    id: number;
    title: string;
    description: string | null;
    url: string | null;
    source: string;
    material_type: string;
    week_number: number;
    approved_by_lecturer: boolean;
    created_at: string;
    uploaded_by: number | null;
    uploader_name: string | null;
    view_count: number;
    download_count: number;
    // Empty for web materials
    file_name: string | null;
    file_size: number | null;
    content_type: string | null;
}
