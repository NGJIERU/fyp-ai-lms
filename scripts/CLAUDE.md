# scripts

Helper scripts run by hand from the project root, mostly against a running local backend.

- `auto_map_materials.py`: Logs in and calls the auto-map endpoint to match materials to syllabus weeks for several courses.
- `seed_system_health.py`: Fills in missing material embeddings and adds sample crawler logs. Imports `app`, so `backend` must be on the Python path.
- `test_complete_system.sh`: Manual check of login and material upload for the unified material system.
- `test_unified_materials.sh`: Shorter manual check of login and material upload.
- `test_upload.sh`: Smallest manual check: log in and upload one PDF.
