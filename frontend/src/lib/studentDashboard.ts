import { apiFetch } from "@/lib/api";

export type EnrolledCourse = {
  course_id: number;
  code: string;
  name: string;
  lecturer_name?: string | null;
  progress_percent: number;
  weak_topics_count: number;
};

export type RecentActivity = {
  action: string;
  resource_type?: string | null;
  created_at?: string | null;
};

export type StudentDashboard = {
  student_id: number;
  student_name: string;
  enrolled_courses: EnrolledCourse[];
  recent_activity: RecentActivity[];
  weak_topics_summary: Record<string, number>;
  total_study_time_hours: number;
  total_study_time_seconds: number;
};

let running: { token: string; request: Promise<StudentDashboard> } | null = null;

/**
 * Load the signed-in student's dashboard. The page and the sidebar both need it at the
 * same time, so calls made while a request is running share it. Nothing is kept afterwards.
 */
export function fetchStudentDashboard(token: string): Promise<StudentDashboard> {
  if (running?.token === token) return running.request;

  const request = apiFetch<StudentDashboard>("/api/v1/dashboard/student", {
    headers: { Authorization: `Bearer ${token}` },
  }).finally(() => {
    if (running?.request === request) running = null;
  });
  running = { token, request };
  return request;
}
