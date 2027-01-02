"use client";

import { useState, useEffect } from 'react';
import { apiDownload, apiFetch, saveFile } from '@/lib/api';
import type { MeResponse } from '@/hooks/useRequireRole';
import MaterialCard from './MaterialCard';
import MaterialPreview from './MaterialPreview';
import type { Material } from './types';
import { MagnifyingGlassIcon } from '@heroicons/react/20/solid';

interface MaterialListProps {
    courseId: number;
    user: MeResponse;
    weekNumber: number;
    refreshTrigger?: number;
}

function errorText(err: unknown, fallback: string) {
    return err instanceof Error ? err.message : fallback;
}

export default function MaterialList({ courseId, user, weekNumber, refreshTrigger }: MaterialListProps) {
    const materialsPath = `/api/v1/courses/${courseId}/materials`;
    const listPath = `${materialsPath}?week_number=${weekNumber}`;

    // The last finished request. It is still loading while this is for another week.
    const [result, setResult] = useState<{ path: string; materials: Material[]; error: string | null } | null>(null);
    const [reloadCount, setReloadCount] = useState(0);
    const [previewMaterial, setPreviewMaterial] = useState<Material | null>(null);
    const [searchQuery, setSearchQuery] = useState('');

    useEffect(() => {
        let cancelled = false;

        apiFetch<Material[]>(listPath)
            .then(materials => {
                if (!cancelled) setResult({ path: listPath, materials, error: null });
            })
            .catch(err => {
                if (!cancelled) {
                    setResult({ path: listPath, materials: [], error: errorText(err, 'Failed to load materials') });
                }
            });

        return () => {
            cancelled = true;
        };
    }, [listPath, refreshTrigger, reloadCount]);

    const loading = result?.path !== listPath;
    const materials = result?.materials ?? [];
    const error = result?.error;
    const reload = () => setReloadCount(count => count + 1);

    const handleDownload = async (material: Material) => {
        try {
            const blob = await apiDownload(`${materialsPath}/${material.id}/download`);
            saveFile(blob, material.file_name ?? material.title);

            // Refresh to update download count
            reload();
        } catch (err) {
            alert(errorText(err, 'Failed to download file'));
        }
    };

    const handleDelete = async (material: Material) => {
        if (!confirm(`Delete "${material.title}"? This cannot be undone.`)) return;

        try {
            await apiFetch(`${materialsPath}/${material.id}`, { method: 'DELETE' });
            reload();
        } catch (err) {
            alert(errorText(err, 'Failed to delete material'));
        }
    };

    // Same rule as the backend: only uploaded files, by their uploader or an admin
    const canDelete = (material: Material) =>
        material.material_type === 'uploaded' &&
        (user.role === 'super_admin' || (user.role === 'lecturer' && material.uploaded_by === user.id));

    const filteredMaterials = materials.filter(material =>
        material.title.toLowerCase().includes(searchQuery.toLowerCase()) ||
        material.file_name?.toLowerCase().includes(searchQuery.toLowerCase())
    );

    if (loading) {
        return (
            <div className="flex justify-center items-center py-12">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600"></div>
            </div>
        );
    }

    if (error) {
        return (
            <div className="rounded-md bg-red-50 p-4">
                <div className="text-sm text-red-700">{error}</div>
            </div>
        );
    }

    return (
        <div>
            <div className="sm:flex sm:items-center sm:justify-between mb-6">
                <div>
                    <h2 className="text-lg font-medium text-gray-900">Course Materials</h2>
                    <p className="mt-1 text-sm text-gray-500">
                        {materials.length} material{materials.length !== 1 ? 's' : ''} available
                    </p>
                </div>
            </div>

            {/* Search */}
            <div className="mb-6">
                <label htmlFor="search" className="sr-only">
                    Search materials
                </label>
                <div className="relative">
                    <div className="pointer-events-none absolute inset-y-0 left-0 flex items-center pl-3">
                        <MagnifyingGlassIcon className="h-5 w-5 text-gray-400" aria-hidden="true" />
                    </div>
                    <input
                        type="text"
                        name="search"
                        id="search"
                        value={searchQuery}
                        onChange={(e) => setSearchQuery(e.target.value)}
                        className="block w-full rounded-md border-0 py-1.5 pl-10 pr-3 text-gray-900 ring-1 ring-inset ring-gray-300 placeholder:text-gray-400 focus:ring-2 focus:ring-inset focus:ring-indigo-600 sm:text-sm sm:leading-6"
                        placeholder="Search materials..."
                    />
                </div>
            </div>

            {/* Materials Grid */}
            {filteredMaterials.length === 0 ? (
                <div className="text-center py-12">
                    <svg
                        className="mx-auto h-12 w-12 text-gray-400"
                        fill="none"
                        viewBox="0 0 24 24"
                        stroke="currentColor"
                        aria-hidden="true"
                    >
                        <path
                            strokeLinecap="round"
                            strokeLinejoin="round"
                            strokeWidth={2}
                            d="M9 13h6m-3-3v6m-9 1V7a2 2 0 012-2h6l2 2h6a2 2 0 012 2v8a2 2 0 01-2 2H5a2 2 0 01-2-2z"
                        />
                    </svg>
                    <h3 className="mt-2 text-sm font-semibold text-gray-900">No materials</h3>
                    <p className="mt-1 text-sm text-gray-500">
                        {searchQuery ? 'No materials match your search' : 'Nothing has been added for this week yet'}
                    </p>
                </div>
            ) : (
                <ul role="list" className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-3">
                    {filteredMaterials.map(material => (
                        <MaterialCard
                            key={material.id}
                            material={material}
                            onDownload={() => handleDownload(material)}
                            onDelete={canDelete(material) ? () => handleDelete(material) : undefined}
                            onPreview={() => setPreviewMaterial(material)}
                        />
                    ))}
                </ul>
            )}

            {/* Preview Modal */}
            {previewMaterial && (
                <MaterialPreview
                    material={previewMaterial}
                    courseId={courseId}
                    onClose={() => setPreviewMaterial(null)}
                />
            )}
        </div>
    );
}
