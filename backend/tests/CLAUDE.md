# backend/tests

Backend tests, plus some manual scripts. Automated tests use a temporary SQLite database.

- `conftest.py`: Shared test database and API client.
- `test_public_access.py`: Public sign-ups are always students; Python code answers are refused by default.
- `test_tutor_service.py`: AI tutor, answer checking, RAG prompts and offline mode.
- `test_recommendation_service.py`: Quality scoring, embeddings and recommendation ranking.
- `test_api_integration.py`: Main flows across all API areas.
- `test_courses_api.py`: Courses API and permissions.
- `test_syllabus_api.py`: Syllabus API, versions and permissions.
- `test_materials_api.py`: Materials API: listing, search, approval and ratings.
- `test_course_materials_api.py`: Listing, downloading, uploading, editing and deleting a course's materials, and who may do it.
- `test_crawling_api.py`: Who can start a crawl, and input limits.
- `test_crawler_manager.py`: Crawler manager, using fake crawlers.
- `test_models.py`: Course and syllabus models.
- `test_material_models.py`: Material, week mapping and crawl log models.
- `test_crawler.py`: Manual script: runs the real crawlers.
- `test_course_materials.py`: Manual script: file upload and download on a running backend.
- `test_material_upload_fix.py`: Manual script: upload creates a week mapping, on a running backend.
- `test_auth.py`: Manual script, not a real test: checks a demo login in the configured database.
- `test_openai.py`: Manual script, not a real test: checks the OpenAI key.
- `test_student_dashboard.py`: Manual script, not a real test: calls the dashboard with a demo student.
- `manual_test_auth.py`: Manual script: register and login on port 8001. Expects to register a super admin, which is no longer allowed.
- `README_TESTS.md`: Notes on the course and syllabus tests.
- `README_TESTS_MATERIALS.md`: Notes on the material and crawling tests.
