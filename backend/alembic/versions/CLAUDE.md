# backend/alembic/versions

Database migrations, listed in the order they apply.

- `4674adc808f1_initial_migration.py`: Creates `users` and `courses`.
- `8e38b33c6342_add_material_tables_and_update_syllabus_.py`: Creates `materials`, `material_topics` and `crawl_logs`; updates syllabus indexes.
- `a1b2c3d4e5f6_add_material_ratings_table.py`: Creates `material_ratings`.
- `add_performance_tracking_tables.py`: Creates the enrollment, quiz, topic performance, tutor session and activity tables.
- `148c292cd2e9_merge_demo.py`: Joins the two branches above; no schema change.
- `98605e1211b2_add_course_materials_table_for_manual_.py`: Creates `course_materials` for manual uploads.
- `6370c1e0b595_add_analytics_fields_to_course_materials.py`: Adds view and download tracking to `course_materials`.
- `b6456a87f56d_unify_materials_table_for_crawled_and_.py`: Moves uploads into the shared `materials` table.
- `1653e3fcec3c_add_missing_columns_to_activity_logs_.py`: Latest: adds missing columns to `activity_logs` and `materials`.
