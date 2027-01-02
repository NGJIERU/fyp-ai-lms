"""
Tests for a course's materials: list, download, upload, edit and delete.
"""
import json
from datetime import datetime, timezone
from pathlib import Path

import pytest
from sqlalchemy import event

from app.core import security
from app.core.config import settings
from app.models import (
    Course,
    Material,
    MaterialRating,
    MaterialTopic,
    StudentEnrollment,
    Syllabus,
    TopicPerformance,
    User,
    UserRole,
)
from app.services.recommendation.recommendation_engine import RecommendationEngine

PDF = b"%PDF-1.4 test"
OFFICE = "application/vnd.openxmlformats-officedocument"


def add_user(db, email, role):
    user = User(email=email, hashed_password="x", full_name=email, role=role, is_active=True)
    db.add(user)
    db.commit()
    return user


def add_material(db, course, title, type="article", week=1, approved=True, **fields):
    material = Material(title=title, type=type, source=fields.pop("source", "arXiv"), **fields)
    db.add(material)
    db.commit()
    db.add(
        MaterialTopic(
            material_id=material.id,
            course_id=course.id,
            week_number=week,
            approved_by_lecturer=approved,
        )
    )
    db.commit()
    return material


def add_file(db, course, tmp_path, name, **fields):
    path = tmp_path / name
    path.write_bytes(PDF)
    return add_material(
        db,
        course,
        name,
        type="pdf",
        source="Manual Upload",
        material_type="uploaded",
        file_name=name,
        file_path=str(path),
        file_size=len(PDF),
        content_type="application/pdf",
        **fields,
    )


def headers(user):
    return {"Authorization": f"Bearer {security.create_access_token(user.id)}"}


@pytest.fixture
def student(db):
    return add_user(db, "student@example.com", UserRole.STUDENT)


@pytest.fixture
def lecturer(db):
    return add_user(db, "lecturer@example.com", UserRole.LECTURER)


@pytest.fixture
def course(db, student, lecturer):
    course = Course(code="DS101", name="Data Science", lecturer_id=lecturer.id)
    db.add(course)
    db.commit()
    db.add(StudentEnrollment(student_id=student.id, course_id=course.id, is_active=True))
    db.commit()
    return course


@pytest.fixture
def other_course(db):
    other = add_user(db, "other@example.com", UserRole.LECTURER)
    course = Course(code="CS202", name="Another course", lecturer_id=other.id)
    db.add(course)
    db.commit()
    return course


def list_url(course):
    return f"/api/v1/courses/{course.id}/materials"


def download_url(course, material):
    return f"{list_url(course)}/{material.id}/download"


@pytest.mark.parametrize("type", ["article", "course", "lecture_notes", "zip"])
def test_list_accepts_every_stored_type(client, db, course, student, type):
    add_material(db, course, "Item", type=type, url="https://example.com")

    response = client.get(list_url(course), headers=headers(student))

    assert response.status_code == 200
    assert response.json()[0]["type"] == type


def test_list_includes_file_details(client, db, course, student, lecturer, tmp_path):
    add_file(db, course, tmp_path, "notes.pdf", week=3, uploaded_by=lecturer.id)

    response = client.get(list_url(course), headers=headers(student))

    assert response.status_code == 200
    item = response.json()[0]
    assert item["url"] == f"/api/v1/materials/{item['id']}/file"
    assert item["file_name"] == "notes.pdf"
    assert item["file_size"] == len(PDF)
    assert item["content_type"] == "application/pdf"
    assert item["material_type"] == "uploaded"
    assert item["uploader_name"] == lecturer.full_name
    assert item["week_number"] == 3
    assert item["download_count"] == 0


def test_only_staff_see_unapproved_materials(client, db, course, student, lecturer):
    add_material(db, course, "Approved", url="https://example.com/a")
    add_material(db, course, "Pending", url="https://example.com/p", approved=False)

    def titles(user):
        response = client.get(list_url(course), headers=headers(user))
        assert response.status_code == 200
        return {item["title"]: item["approved_by_lecturer"] for item in response.json()}

    assert titles(student) == {"Approved": True}
    assert titles(lecturer) == {"Approved": True, "Pending": False}


def test_week_filter(client, db, course, student):
    add_material(db, course, "One", url="https://example.com/1", week=1)
    add_material(db, course, "Two", url="https://example.com/2", week=2)

    response = client.get(list_url(course), params={"week_number": 2}, headers=headers(student))

    assert [item["title"] for item in response.json()] == ["Two"]


def test_list_refuses_people_outside_the_course(client, other_course, student, lecturer):
    for user in (student, lecturer):
        assert client.get(list_url(other_course), headers=headers(user)).status_code == 403


def test_download_returns_file_and_counts_it(client, db, course, student, tmp_path):
    material = add_file(db, course, tmp_path, "notes.pdf")

    response = client.get(download_url(course, material), headers=headers(student))

    assert response.status_code == 200
    assert response.content == PDF
    db.refresh(material)
    assert material.download_count == 1


def test_download_refuses_file_from_another_course(
    client, db, course, other_course, student, lecturer, tmp_path
):
    material = add_file(db, other_course, tmp_path, "secret.pdf")

    for user in (student, lecturer):
        response = client.get(download_url(course, material), headers=headers(user))
        assert response.status_code == 404


def test_download_of_unapproved_file_is_for_staff_only(
    client, db, course, student, lecturer, tmp_path
):
    material = add_file(db, course, tmp_path, "draft.pdf", approved=False)

    assert client.get(download_url(course, material), headers=headers(student)).status_code == 404
    assert client.get(download_url(course, material), headers=headers(lecturer)).status_code == 200


def test_download_of_web_material_is_not_found(client, db, course, student):
    material = add_material(db, course, "Web page", url="https://example.com")

    response = client.get(download_url(course, material), headers=headers(student))

    assert response.status_code == 404


@pytest.fixture
def upload_dir(tmp_path, monkeypatch):
    path = tmp_path / "uploads"
    monkeypatch.setattr(settings, "COURSE_MATERIALS_DIR", str(path))
    return path


def saved_files(upload_dir):
    return [path for path in upload_dir.rglob("*") if path.is_file()]


def upload(client, course, user, name="notes.pdf", content=PDF, content_type="application/pdf"):
    return client.post(
        f"{list_url(course)}/upload",
        data={"title": "Notes", "description": "Week 2 notes", "week_number": 2},
        files={"file": (name, content, content_type)},
        headers=headers(user),
    )


def upload_batch(client, course, user, files, titles):
    return client.post(
        f"{list_url(course)}/upload-batch",
        data={"week_number": 2, "titles": json.dumps(titles)},
        files=[("files", file) for file in files],
        headers=headers(user),
    )


def material_url(course, material_id):
    return f"{list_url(course)}/{material_id}"


@pytest.mark.parametrize(
    "name, content_type, type",
    [
        ("notes.pdf", "application/pdf", "pdf"),
        ("notes.docx", f"{OFFICE}.wordprocessingml.document", "docx"),
        ("slides.pptx", f"{OFFICE}.presentationml.presentation", "pptx"),
        ("code.zip", "application/x-zip-compressed", "zip"),
    ],
)
def test_uploaded_file_can_be_listed_and_downloaded(
    client, course, student, lecturer, upload_dir, name, content_type, type
):
    response = upload(client, course, lecturer, name=name, content_type=content_type)

    assert response.status_code == 201
    item = response.json()
    assert (item["title"], item["file_name"], item["type"]) == ("Notes", name, type)
    assert (item["week_number"], item["approved_by_lecturer"]) == (2, True)
    assert item["uploader_name"] == lecturer.full_name
    assert len(saved_files(upload_dir)) == 1

    listed = client.get(list_url(course), headers=headers(student)).json()
    assert [entry["id"] for entry in listed] == [item["id"]]
    download = client.get(material_url(course, item["id"]) + "/download", headers=headers(student))
    assert download.content == PDF


def test_upload_is_for_the_course_lecturer_only(
    client, db, course, other_course, student, lecturer, upload_dir
):
    assert upload(client, course, student).status_code == 403
    assert upload(client, other_course, lecturer).status_code == 403
    assert db.query(Material).count() == 0
    assert saved_files(upload_dir) == []


def test_upload_refuses_bad_files(client, db, course, lecturer, upload_dir):
    assert upload(client, course, lecturer, content=b"").status_code == 400
    assert upload(client, course, lecturer, name="a.html", content_type="text/html").status_code == 415
    assert db.query(Material).count() == 0
    assert saved_files(upload_dir) == []


def test_batch_upload_saves_every_file(client, course, lecturer, upload_dir):
    files = [("a.pdf", PDF, "application/pdf"), ("b.pdf", PDF, "application/pdf")]

    response = upload_batch(client, course, lecturer, files, ["A", "B"])

    assert response.status_code == 201
    assert [(item["title"], item["week_number"]) for item in response.json()] == [("A", 2), ("B", 2)]
    assert len(saved_files(upload_dir)) == 2


def test_batch_upload_is_all_or_nothing(client, db, course, lecturer, upload_dir):
    files = [("a.pdf", PDF, "application/pdf"), ("b.html", b"<p>", "text/html")]

    assert upload_batch(client, course, lecturer, files, ["A", "B"]).status_code == 415
    assert upload_batch(client, course, lecturer, files[:1], ["A", "B"]).status_code == 400
    assert upload_batch(client, course, lecturer, files[:1], "A").status_code == 400
    assert db.query(Material).count() == 0
    assert saved_files(upload_dir) == []


def test_edit_changes_title_description_and_week(client, course, lecturer, upload_dir):
    material_id = upload(client, course, lecturer).json()["id"]

    response = client.put(
        material_url(course, material_id),
        json={"title": "New title", "description": None, "week_number": 5},
        headers=headers(lecturer),
    )

    assert response.status_code == 200
    item = client.get(list_url(course), headers=headers(lecturer)).json()[0]
    assert (item["title"], item["description"], item["week_number"]) == ("New title", None, 5)


def test_edit_keeps_fields_that_are_not_sent(client, course, lecturer, upload_dir):
    material_id = upload(client, course, lecturer).json()["id"]

    response = client.put(
        material_url(course, material_id), json={"week_number": 5}, headers=headers(lecturer)
    )

    item = response.json()
    assert (item["title"], item["description"]) == ("Notes", "Week 2 notes")


@pytest.mark.parametrize("body", [{"title": None}, {"title": ""}, {"week_number": 15}])
def test_edit_refuses_invalid_values(client, course, lecturer, upload_dir, body):
    material_id = upload(client, course, lecturer).json()["id"]

    response = client.put(material_url(course, material_id), json=body, headers=headers(lecturer))

    assert response.status_code == 422


def test_delete_removes_material_and_file(client, db, course, lecturer, upload_dir):
    material_id = upload(client, course, lecturer).json()["id"]

    response = client.delete(material_url(course, material_id), headers=headers(lecturer))

    assert response.status_code == 204
    assert db.query(Material).count() == 0
    assert db.query(MaterialTopic).count() == 0
    assert saved_files(upload_dir) == []


def test_only_the_uploader_or_admin_can_change_a_file(
    client, db, course, other_course, student, lecturer, upload_dir
):
    admin = add_user(db, "admin@example.com", UserRole.SUPER_ADMIN)
    colleague = other_course.lecturer_id
    material_id = upload(client, course, lecturer).json()["id"]
    url = material_url(course, material_id)

    for user in (student, db.get(User, colleague)):
        assert client.put(url, json={"title": "X"}, headers=headers(user)).status_code == 403
        assert client.delete(url, headers=headers(user)).status_code == 403
    wrong_course = material_url(other_course, material_id)
    assert client.delete(wrong_course, headers=headers(lecturer)).status_code == 404
    assert client.delete(url, headers=headers(admin)).status_code == 204


def test_web_materials_cannot_be_edited_or_deleted(client, db, course):
    """They are shared between courses, so a change here would reach the others too."""
    admin = add_user(db, "admin@example.com", UserRole.SUPER_ADMIN)
    material = add_material(db, course, "Web page", url="https://example.com")
    url = material_url(course, material.id)

    assert client.put(url, json={"title": "X"}, headers=headers(admin)).status_code == 403
    assert client.delete(url, headers=headers(admin)).status_code == 403
    assert db.query(Material).count() == 1


def test_default_upload_folder_is_inside_the_backend():
    backend = Path(__file__).resolve().parents[1]
    assert Path(settings.COURSE_MATERIALS_DIR) == backend / "uploads" / "course_materials"


def test_week_materials_follow_the_same_rules(client, db, course, other_course, student, lecturer):
    add_material(db, course, "Approved", url="https://example.com/a")
    add_material(db, course, "Pending", url="https://example.com/p", approved=False)

    def week(target, user):
        return client.get(
            f"/api/v1/materials/course/{target.id}/week/1", headers=headers(user)
        )

    assert [item["material"]["title"] for item in week(course, student).json()] == ["Approved"]
    assert len(week(course, lecturer).json()) == 2
    for user in (student, lecturer):
        assert week(other_course, user).status_code == 403


# Opening an uploaded file through its own address


@pytest.fixture
def admin(db):
    return add_user(db, "admin@example.com", UserRole.SUPER_ADMIN)


def file_url(material):
    return f"/api/v1/materials/{material.id}/file"


def test_file_opens_for_people_on_the_course(client, db, course, student, lecturer, admin, tmp_path):
    material = add_file(db, course, tmp_path, "notes.pdf")

    for user in (student, lecturer, admin):
        response = client.get(file_url(material), headers=headers(user))
        assert response.status_code == 200
        assert response.content == PDF
        assert response.headers["content-type"] == "application/pdf"
        assert "notes.pdf" in response.headers["content-disposition"]

    db.refresh(material)
    assert material.view_count == 3


def test_file_is_refused_to_everyone_else(client, db, course, other_course, tmp_path):
    material = add_file(db, course, tmp_path, "notes.pdf")
    outsider = add_user(db, "outsider@example.com", UserRole.STUDENT)
    db.add(StudentEnrollment(student_id=outsider.id, course_id=other_course.id, is_active=True))
    former = add_user(db, "former@example.com", UserRole.STUDENT)
    db.add(StudentEnrollment(student_id=former.id, course_id=course.id, is_active=False))
    db.commit()
    other_lecturer = db.get(User, other_course.lecturer_id)

    assert client.get(file_url(material)).status_code == 401
    for user in (outsider, former, other_lecturer):
        assert client.get(file_url(material), headers=headers(user)).status_code == 403


def test_unapproved_file_opens_for_the_lecturer_only(client, db, course, student, lecturer, tmp_path):
    material = add_file(db, course, tmp_path, "draft.pdf", approved=False)

    assert client.get(file_url(material), headers=headers(student)).status_code == 403
    assert client.get(file_url(material), headers=headers(lecturer)).status_code == 200


def test_file_address_without_a_file(client, db, course, student, tmp_path):
    web = add_material(db, course, "Web", url="https://example.com")
    lost = add_file(db, course, tmp_path, "lost.pdf")
    (tmp_path / "lost.pdf").unlink()

    for url in (file_url(web), file_url(lost), "/api/v1/materials/9999/file"):
        assert client.get(url, headers=headers(student)).status_code == 404


def test_file_recorded_on_another_computer(client, db, course, student, tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "LECTURER_MATERIALS_DIR", str(tmp_path))
    material = add_file(db, course, tmp_path, "old.pdf")
    material.file_path = "/another/computer/media/old.pdf"
    db.commit()

    assert client.get(file_url(material), headers=headers(student)).content == PDF
    assert client.get(download_url(course, material), headers=headers(student)).content == PDF


def test_lecturer_page_upload_can_be_opened_by_students(
    client, db, course, student, lecturer, tmp_path, monkeypatch
):
    monkeypatch.setattr(settings, "LECTURER_MATERIALS_DIR", str(tmp_path / "new"))
    response = client.post(
        "/api/v1/lecturer/materials/",
        headers=headers(lecturer),
        data={"title": "Slides", "course_id": course.id, "type": "pdf", "week_number": 1},
        files={"file": ("slides.pdf", PDF, "application/pdf")},
    )
    assert response.status_code == 200
    url = response.json()["url"]
    assert url == f"/api/v1/materials/{response.json()['id']}/file"
    assert client.get(url, headers=headers(student)).content == PDF

    # The old public addresses are gone
    name = next((tmp_path / "new").iterdir()).name
    assert client.get(f"/lecturer/materials/{name}").status_code == 404
    assert client.get(f"/api/v1/lecturer/materials/{name}").status_code in (404, 405)


def test_pages_that_show_links_accept_uploaded_files(client, db, course, student, lecturer, tmp_path):
    db.add(Syllabus(course_id=course.id, week_number=1, topic="Intro", created_by=lecturer.id))
    db.commit()
    material = add_file(db, course, tmp_path, "notes.pdf")

    bundles = client.get(
        f"/api/v1/recommendations/context-bundles?course_id={course.id}", headers=headers(student)
    )
    assert bundles.status_code == 200
    assert bundles.json()["bundles"][0]["materials"][0]["url"] == file_url(material)

    dashboard = client.get("/api/v1/dashboard/lecturer", headers=headers(lecturer))
    assert dashboard.status_code == 200
    assert file_url(material) in dashboard.text


def test_files_are_not_recommended_to_other_courses(db, course, other_course, lecturer, tmp_path):
    for c in (course, other_course):
        db.add(Syllabus(course_id=c.id, week_number=1, topic="Intro", created_by=lecturer.id))
    add_file(db, course, tmp_path, "private.pdf", quality_score=1.0)
    add_material(db, course, "Web", url="https://example.com", quality_score=1.0)

    def titles(c):
        recs = RecommendationEngine().recommend_for_topic(
            db=db, course_id=c.id, week_number=1, min_similarity=-1, exclude_approved=False
        )
        return {rec["material"]["title"] for rec in recs}

    assert titles(course) == {"private.pdf", "Web"}
    assert titles(other_course) == {"Web"}


def test_lecturer_cannot_add_someone_elses_file_to_a_course(client, db, course, other_course, lecturer, tmp_path):
    private = add_file(db, course, tmp_path, "private.pdf", uploaded_by=lecturer.id)
    web = add_material(db, course, "Web", url="https://example.com")
    other_lecturer = db.get(User, other_course.lecturer_id)

    def approve(material, target, user):
        return client.post(
            f"/api/v1/materials/{material.id}/approve",
            headers=headers(user),
            json={"material_id": material.id, "course_id": target.id, "week_number": 2},
        ).status_code

    assert approve(private, other_course, other_lecturer) == 403
    assert approve(web, course, other_lecturer) == 403
    assert approve(web, other_course, other_lecturer) == 200
    assert approve(private, course, lecturer) == 200


def count_queries(db, action):
    """Run action and return its result with the number of database queries it made."""
    queries = []

    def record(conn, cursor, statement, *args):
        queries.append(statement)

    engine = db.get_bind()
    event.listen(engine, "before_cursor_execute", record)
    try:
        return action(), len(queries)
    finally:
        event.remove(engine, "before_cursor_execute", record)


def test_pending_list_does_not_query_once_per_material(client, db, course, lecturer, tmp_path):
    def pending():
        response = client.get(
            f"/api/v1/recommendations/pending?course_id={course.id}", headers=headers(lecturer)
        )
        assert response.status_code == 200
        return response.json()

    add_file(db, course, tmp_path, "notes.pdf", approved=False, week=2)
    one, queries_for_one = count_queries(db, pending)
    for i in range(20):
        add_material(db, course, f"Web {i}", url=f"https://example.com/{i}", approved=False)
    add_material(db, course, "Approved", url="https://example.com/approved")
    many, queries_for_many = count_queries(db, pending)

    assert len(one) == 1
    assert len(many) == 21
    assert many[0]["material"]["url"].startswith("https://example.com/")
    assert many[-1]["material"]["title"] == "notes.pdf"
    assert many[-1]["material"]["url"].startswith("/api/v1/materials/")
    assert queries_for_many == queries_for_one


def test_lecturer_dashboard_figures_and_query_count(client, db, course, other_course, lecturer):
    def dashboard():
        response = client.get("/api/v1/dashboard/lecturer", headers=headers(lecturer))
        assert response.status_code == 200
        return response.json()

    def fill(course, prefix, scores):
        """Two weeks of materials, and one student per score who also rates the first material."""
        for week in (1, 2):
            db.add(Syllabus(course_id=course.id, week_number=week, topic=f"{prefix} {week}", created_by=lecturer.id))
            material = add_material(db, course, f"{prefix} web {week}", url="https://example.com", week=week)
            if week == 1:
                rated = material
        add_material(db, course, f"{prefix} pending", url="https://example.com", approved=False)
        for i, score in enumerate(scores):
            user = add_user(db, f"{prefix}{i}@example.com", UserRole.STUDENT)
            db.add(StudentEnrollment(student_id=user.id, course_id=course.id, is_active=True))
            db.add(TopicPerformance(student_id=user.id, course_id=course.id, week_number=1,
                                    total_attempts=1, average_score=score))
            db.add(MaterialRating(material_id=rated.id, student_id=user.id, rating=-1))
        db.commit()

    fill(course, "a", [50, 70, 90])
    fill(other_course, "x", [10, 10, 10])
    one, queries_for_one = count_queries(db, dashboard)
    for i in range(3):
        extra = Course(code=f"EX{i}", name=f"Extra {i}", lecturer_id=lecturer.id)
        db.add(extra)
        db.commit()
        fill(extra, f"e{i}", [20, 40, 90])
    many, queries_for_many = count_queries(db, dashboard)

    stats = one["courses"][0]
    assert len(one["courses"]) == 1
    assert stats["enrolled_students"] == 4  # includes the student from the course fixture
    assert stats["at_risk_students"] == 1
    assert stats["avg_class_score"] == 70.0
    assert (stats["materials_count"], stats["pending_approvals"]) == (2, 1)
    assert [b["topic"] for b in one["context_bundles"]] == ["a 1", "a 2"]
    assert [(r["title"], r["course_id"], r["downvotes"]) for r in one["rating_insights"]] == [
        ("a web 1", course.id, 3)
    ]
    assert len(many["courses"]) == 4
    assert many["courses"][-1]["at_risk_students"] == 2
    assert len(many["context_bundles"]) == 8
    assert queries_for_many == queries_for_one


def test_student_pages_figures_and_query_count(client, db, course, student, lecturer):
    def get(path):
        response = client.get(f"/api/v1/{path}", headers=headers(student))
        assert response.status_code == 200
        return response.json()

    def add_weeks(course, weeks):
        for week in weeks:
            db.add(Syllabus(course_id=course.id, week_number=week, topic=f"Topic {week}", created_by=lecturer.id))
            db.add(TopicPerformance(student_id=student.id, course_id=course.id, week_number=week,
                                    total_attempts=2, average_score=40 if week % 2 else 80,
                                    is_weak_topic=bool(week % 2),
                                    mastery_level="learning" if week % 2 else "proficient"))
            add_material(db, course, f"Web {week}", url="https://example.com", week=week, quality_score=0.9)
        db.commit()

    pages = {
        "dashboard": "dashboard/student",
        "course": f"dashboard/student/course/{course.id}",
        "feed": f"recommendations/personalized?course_id={course.id}",
    }
    add_weeks(course, [1, 2])
    get(pages["feed"])  # the first visit also saves each material's embedding
    before = {name: count_queries(db, lambda: get(path)) for name, path in pages.items()}

    add_weeks(course, [3, 4, 5, 6])
    extra = Course(code="EX1", name="Extra", lecturer_id=lecturer.id)
    db.add(extra)
    db.commit()
    db.add(StudentEnrollment(student_id=student.id, course_id=extra.id, is_active=True))
    add_weeks(extra, [1, 2, 3, 4])
    get(pages["feed"])
    after = {name: count_queries(db, lambda: get(path)) for name, path in pages.items()}

    dashboard, detail, feed = (before[name][0] for name in pages)
    assert [
        (c["code"], c["lecturer_name"], c["progress_percent"], c["weak_topics_count"])
        for c in dashboard["enrolled_courses"]
    ] == [("DS101", lecturer.full_name, 50.0, 1)]
    assert [(w["week_number"], w["status"], w["score"], w["materials_count"]) for w in detail["weekly_progress"]] == [
        (1, "learning", 0.4, 1),
        (2, "proficient", 0.8, 1),
    ]
    assert [m["title"] for m in detail["weak_topics"][0]["recommended_materials"]] == ["Web 1"]
    assert (detail["total_attempts"], detail["weeks_completed"], detail["total_materials"]) == (4, 1, 2)
    assert detail["overall_score"] == 60.0
    assert len(feed["recommendations"]) == 2
    assert [c["code"] for c in after["dashboard"][0]["enrolled_courses"]] == ["DS101", "EX1"]
    assert len(after["course"][0]["weekly_progress"]) == 6
    for name in pages:
        assert after[name][1] == before[name][1], name


@pytest.mark.parametrize(
    "average, weak, boost, reasons",
    [
        (35, True, 0.4, ["Weak topic (avg 35%)."]),
        (55, True, 0.325, ["Weak topic (avg 55%)."]),
        (65, False, 0.275, ["Room to improve (avg 65%)."]),
        (90, False, 0, []),
    ],
)
def test_smart_feed_puts_lower_scores_first(average, weak, boost, reasons):
    performance = TopicPerformance(total_attempts=3, average_score=average, is_weak_topic=weak)

    score, given = RecommendationEngine()._apply_personalization(0.5, performance, datetime.now(timezone.utc))

    assert score == pytest.approx(0.5 + boost)
    assert given == reasons
