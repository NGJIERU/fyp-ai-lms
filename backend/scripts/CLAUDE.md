# backend/scripts

Command-line tools, run from `backend/`.

- `crawl_materials.py`: Runs the crawlers for one course, all courses or a search query.
- `migrate_to_supabase.py`: Copies local tables to Supabase with SQL. Needs `SUPABASE_DB_URL`. **Empties the Supabase tables first.**
- `migrate_to_supabase_v2.py`: Copies data to Supabase using the models. Needs `SUPABASE_DB_URL`. **Empties the Supabase tables first.**

Subfolders: `seeds` (demo data), `utils` (one-off fixes and checks).
