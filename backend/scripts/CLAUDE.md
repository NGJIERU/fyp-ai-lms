# backend/scripts

Command-line tools, run from `backend/`.

- `crawl_materials.py`: Runs the crawlers for one course, all courses or a search query.
- `migrate_to_supabase.py`: Copies local tables to Supabase with SQL. Needs `SUPABASE_DB_URL`. **Empties the Supabase tables first.**
- `migrate_to_supabase_v2.py`: Copies data to Supabase using the models. Needs `SUPABASE_DB_URL`. **Empties the Supabase tables first.**
- `set_staff_passwords.py`: Asks for a new password for every admin and lecturer, hidden while typing. Students are not touched.

Subfolders: `seeds` (demo data), `utils` (one-off fixes and checks).
