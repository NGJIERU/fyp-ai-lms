# backend/app/models

SQLAlchemy models: the database tables.

- `__init__.py`: Exports the models.
- `user.py`: Users and their roles (super admin, lecturer, student).
- `course.py`: Courses.
- `syllabus.py`: Weekly syllabus entries, versioned.
- `material.py`: Learning materials, their week mappings, ratings and crawl logs.
- `performance.py`: Enrollments, quiz attempts, topic performance, tutor sessions and activity logs.
