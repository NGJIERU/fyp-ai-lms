"""
API endpoints for Course Material Management
Allows lecturers to upload course files and students to retrieve them
"""
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.orm import Session, joinedload
from typing import List, Optional
import json
import uuid
from datetime import datetime
from pathlib import Path

from app import models, schemas
from app.api import deps
from app.core.config import settings
from app.core.database import get_db

router = APIRouter()

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB in bytes
# Accepted MIME types, and the short type each one is stored and saved as
FILE_TYPES = {
    "application/pdf": "pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": "docx",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": "pptx",
    "application/zip": "zip",
    "application/x-zip-compressed": "zip",
}


async def _read_upload(file: UploadFile) -> bytes:
    """Return the file's content, or refuse it because of its type or size."""
    if file.content_type not in FILE_TYPES:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Only PDF, DOCX, PPTX, and ZIP files are allowed. '{file.filename}' is {file.content_type}"
        )
    content = await file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"'{file.filename}' is larger than {MAX_FILE_SIZE // (1024 * 1024)}MB"
        )
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"'{file.filename}' is empty"
        )
    return content


async def _save_uploads(
    db: Session,
    user: models.User,
    course_id: int,
    week_number: int,
    files: List[UploadFile],
    titles: List[str],
    descriptions: List[Optional[str]],
) -> List[schemas.material.CourseMaterialRead]:
    """Save every file and its database record, or none of them."""
    # Check all files before writing anything
    contents = [await _read_upload(file) for file in files]

    course_dir = Path(settings.COURSE_MATERIALS_DIR) / str(course_id)
    paths = []
    topics = []
    try:
        course_dir.mkdir(parents=True, exist_ok=True)
        for file, content, title, description in zip(files, contents, titles, descriptions):
            file_type = FILE_TYPES[file.content_type]
            path = course_dir / f"{uuid.uuid4()}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.{file_type}"
            paths.append(path)
            path.write_bytes(content)

            topic = models.MaterialTopic(
                material=models.Material(
                    material_type="uploaded",
                    source="Manual Upload",
                    type=file_type,
                    title=title,
                    description=description,
                    file_name=file.filename,
                    file_path=str(path),
                    file_size=len(content),
                    content_type=file.content_type,
                    uploaded_by=user.id,
                    url=None,  # No external URL for uploaded files
                    quality_score=1.0,  # Manually uploaded materials get highest score
                ),
                course_id=course_id,
                week_number=week_number,
                relevance_score=1.0,  # Uploaded materials are fully relevant
                approved_by_lecturer=True,  # Auto-approve uploaded materials
                approved_by=user.id,
                approved_at=datetime.utcnow(),
            )
            db.add(topic)
            topics.append(topic)
        db.commit()
    except Exception:
        db.rollback()
        for path in paths:
            path.unlink(missing_ok=True)
        raise

    return [_to_read(topic) for topic in topics]


def _to_read(topic: models.MaterialTopic) -> schemas.material.CourseMaterialRead:
    """Combine a material with the details of its place in the course."""
    material = topic.material
    fields = {column.name: getattr(material, column.name) for column in models.Material.__table__.columns}
    fields["url"] = material.link
    return schemas.material.CourseMaterialRead(
        **fields,
        uploader_name=material.uploader.full_name if material.uploader else material.author,
        week_number=topic.week_number,
        approved_by_lecturer=topic.approved_by_lecturer,
    )


def _get_changeable_topic(
    db: Session, course_id: int, material_id: int, user: models.User
) -> models.MaterialTopic:
    """Get an uploaded file's place in the course, or refuse unless the user uploaded it or is an admin."""
    topic = db.query(models.MaterialTopic).filter(
        models.MaterialTopic.course_id == course_id,
        models.MaterialTopic.material_id == material_id
    ).first()
    if not topic:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Material not found"
        )
    # Web materials are shared between courses, so changing one here would change it everywhere
    if topic.material.material_type != "uploaded":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only uploaded files can be changed"
        )
    if user.role == models.UserRole.LECTURER and topic.material.uploaded_by != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only change materials you uploaded"
        )
    return topic


@router.post("/{course_id}/materials/upload", response_model=schemas.material.CourseMaterialRead, status_code=status.HTTP_201_CREATED)
async def upload_course_material(
    course_id: int,
    week_number: int = Form(..., ge=1, le=14, description="Week number (1-14)"),
    title: str = Form(..., min_length=1, max_length=255),
    description: Optional[str] = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: models.User = Depends(deps.get_current_lecturer),
):
    """
    Upload a new course material to a specific week. Only lecturers assigned to the course or super admins can upload.
    """
    deps.get_course_for_member(db, course_id, current_user)
    saved = await _save_uploads(
        db, current_user, course_id, week_number, [file], [title], [description]
    )
    return saved[0]


@router.post("/{course_id}/materials/upload-batch", response_model=List[schemas.material.CourseMaterialRead], status_code=status.HTTP_201_CREATED)
async def upload_batch_materials(
    course_id: int,
    week_number: int = Form(..., ge=1, le=14, description="Week number (1-14)"),
    files: List[UploadFile] = File(...),
    titles: str = Form(...),  # JSON string array
    descriptions: Optional[str] = Form(None),  # JSON string array
    db: Session = Depends(get_db),
    current_user: models.User = Depends(deps.get_current_lecturer),
):
    """
    Upload multiple materials at once to a specific week.
    Titles, and descriptions if sent, are JSON arrays with one entry per file.
    """
    deps.get_course_for_member(db, course_id, current_user)
    titles_list = _parse_list("titles", titles, len(files))
    descriptions_list = (
        _parse_list("descriptions", descriptions, len(files)) if descriptions else [None] * len(files)
    )
    return await _save_uploads(
        db, current_user, course_id, week_number, files, titles_list, descriptions_list
    )


def _parse_list(name: str, value: str, length: int) -> list:
    """Parse a JSON array of texts that must have one entry per file."""
    try:
        items = json.loads(value)
    except ValueError:
        items = None
    if (
        not isinstance(items, list)
        or len(items) != length
        or not all(isinstance(item, str) for item in items)
    ):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"'{name}' must be a JSON array with one text per file ({length})"
        )
    return items


@router.get("/{course_id}/materials", response_model=List[schemas.material.CourseMaterialRead])
def list_course_materials(
    course_id: int,
    week_number: Optional[int] = None,  # Optional filter by week
    db: Session = Depends(get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
):
    """
    List all materials for a course, optionally filtered by week. Accessible by enrolled students and course lecturer.
    Students only see materials the lecturer has approved.
    """
    deps.get_course_for_member(db, course_id, current_user)

    query = db.query(models.MaterialTopic).options(
        joinedload(models.MaterialTopic.material).joinedload(models.Material.uploader)
    ).filter(
        models.MaterialTopic.course_id == course_id
    )
    if current_user.role == models.UserRole.STUDENT:
        query = query.filter(models.MaterialTopic.approved_by_lecturer == True)
    if week_number is not None:
        query = query.filter(models.MaterialTopic.week_number == week_number)
    result = [_to_read(topic) for topic in query.all()]

    # Sort by week number, then by upload date
    result.sort(key=lambda m: (m.week_number, m.created_at), reverse=True)
    return result


@router.get("/{course_id}/materials/{material_id}/download")
def download_course_material(
    course_id: int,
    material_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(deps.get_current_active_user),
):
    """
    Download a specific course material. Accessible by enrolled students and course lecturer.
    The material must belong to this course, and be approved if a student asks for it.
    """
    deps.get_course_for_member(db, course_id, current_user)

    # Get the material through its link to this course
    query = db.query(models.Material).join(models.MaterialTopic).filter(
        models.Material.id == material_id,
        models.MaterialTopic.course_id == course_id
    )
    if current_user.role == models.UserRole.STUDENT:
        query = query.filter(models.MaterialTopic.approved_by_lecturer == True)
    material = query.first()
    if not material:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Material not found"
        )

    response = deps.material_file_response(material)

    # Track download
    material.download_count += 1
    material.last_downloaded_at = datetime.utcnow()
    db.commit()

    return response


@router.put("/{course_id}/materials/{material_id}", response_model=schemas.material.CourseMaterialRead)
def update_course_material(
    course_id: int,
    material_id: int,
    material_in: schemas.material.CourseMaterialUpdate,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(deps.get_current_lecturer),
):
    """
    Change an uploaded file's title, description or week. Only the uploader or a super admin can do this.
    """
    topic = _get_changeable_topic(db, course_id, material_id, current_user)

    changes = material_in.model_dump(exclude_unset=True)
    if "week_number" in changes:
        topic.week_number = changes.pop("week_number")
    for field, value in changes.items():
        setattr(topic.material, field, value)
    db.commit()

    return _to_read(topic)


@router.delete("/{course_id}/materials/{material_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_course_material(
    course_id: int,
    material_id: int,
    db: Session = Depends(get_db),
    current_user: models.User = Depends(deps.get_current_lecturer),
):
    """
    Delete an uploaded file. Only the uploader or a super admin can do this.
    """
    material = _get_changeable_topic(db, course_id, material_id, current_user).material
    file_path = material.file_path
    db.delete(material)
    db.commit()

    # The record is gone, so a file that cannot be removed only wastes space
    if file_path:
        try:
            Path(file_path).unlink(missing_ok=True)
        except OSError as e:
            print(f"Warning: Failed to delete file {file_path}: {e}")
