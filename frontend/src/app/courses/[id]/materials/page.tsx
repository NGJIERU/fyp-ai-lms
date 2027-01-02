"use client";

import Link from 'next/link';
import { useParams } from 'next/navigation';
import MaterialManagement from '@/components/materials/MaterialManagement';
import { useRequireRole } from '@/hooks/useRequireRole';

const ALLOWED_ROLES = ['student', 'lecturer', 'super_admin'];

export default function CourseMaterialsPage() {
    const params = useParams();
    const courseId = parseInt(params.id as string);
    const { user } = useRequireRole(ALLOWED_ROLES);

    if (!user) {
        return <div className="min-h-screen bg-gray-50 flex items-center justify-center text-gray-500">Loading...</div>;
    }

    const isStudent = user.role === 'student';
    const back = user.role === 'super_admin'
        ? { href: '/admin/courses', label: 'Back to courses' }
        : { href: `/${user.role}/course/${courseId}`, label: 'Back to course' };

    return (
        <div className="min-h-screen bg-gray-50 py-8">
            <div className="max-w-7xl mx-auto px-4">
                {/* Header */}
                <div className="mb-6">
                    <Link href={back.href} className="text-sm font-medium text-indigo-600">
                        ← {back.label}
                    </Link>
                    <h1 className="mt-2 text-3xl font-bold text-gray-900">Course Materials</h1>
                    <p className="text-gray-600 mt-2">
                        {isStudent ? 'Files and links for each week' : 'Upload and manage course materials'}
                    </p>
                </div>

                <MaterialManagement courseId={courseId} user={user} />
            </div>
        </div>
    );
}
