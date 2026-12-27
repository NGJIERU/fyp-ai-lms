# backend/scripts/seeds

Creates demo data in the configured database.

- `setup_demo.py`: Main entry point: creates the tables, then all demo data.
- `seed_courses_syllabus.py`: Six courses with a 14-week syllabus each.
- `seed_demo_data.py`: Demo users, materials, enrollments and quiz results.
- `simulate_weakness.py`: Gives a demo student a weak topic. Looks up an older demo email that `setup_demo.py` does not create.
