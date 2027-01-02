# backend/app/api/v1/endpoints

API endpoints, one module per area.

- `__init__.py`: Package imports.
- `admin.py`: Super admin: users, system stats, logs, lecturer assignment, crawler health and duplicate materials.
- `analytics.py`: Study-time heartbeat and activity logging.
- `auth.py`: Login and public registration. Public sign-ups are always students.
- `course_materials.py`: Upload, list, download, edit and delete a course's files.
- `courses.py`: Create, read, update and delete courses; enroll and remove students.
- `dashboard.py`: Student and lecturer dashboards, course detail, self-enrollment and class analytics.
- `lecturer_materials.py`: Lecturer file or URL upload, with AI analysis of a URL.
- `materials.py`: Start crawls; list, search, approve and rate materials; open an uploaded file.
- `recommendations.py`: Weekly and personalised recommendations, study bundles, auto-mapping and approvals.
- `syllabus.py`: Weekly syllabus entries with version history.
- `tutor.py`: AI tutor: explain, chat, hints, quizzes, answer checking, weak topics and history.
- `users.py`: List users (super admin); read and update your own profile.
