from pathlib import Path
from typing import Generator
from fastapi import Depends, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordBearer
from jose import jwt, JWTError
from sqlalchemy.orm import Session
from app.core import security
from app.core.config import settings
from app.core.database import get_db
from app import models
from app.schemas import token as token_schemas

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_STR}/auth/login")

def get_current_user(
    db: Session = Depends(get_db), token: str = Depends(oauth2_scheme)
) -> models.User:
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        token_data = token_schemas.TokenPayload(**payload)
    except (JWTError, ValueError) as e:
        with open("debug_deps.txt", "a") as f:
            f.write(f"Auth Token Error: {e}\n")
        raise credentials_exception
    except Exception as e:
        with open("debug_deps.txt", "a") as f:
            f.write(f"Auth Unexpected Error: {e}\n")
            import traceback
            traceback.print_exc(file=f)
        raise

    try:
        user = db.query(models.User).filter(models.User.id == token_data.sub).first()
        if not user:
            with open("debug_deps.txt", "a") as f:
                f.write(f"Auth User Not Found: ID {token_data.sub}\n")
            raise credentials_exception
        return user
    except Exception as e:
         with open("debug_deps.txt", "a") as f:
            f.write(f"Auth DB Lookup Error: {e}\n")
            import traceback
            traceback.print_exc(file=f)
         raise

def get_current_active_user(
    current_user: models.User = Depends(get_current_user),
) -> models.User:
    if not current_user.is_active:
        raise HTTPException(status_code=400, detail="Inactive user")
    return current_user

def get_current_active_superuser(
    current_user: models.User = Depends(get_current_user),
) -> models.User:
    if current_user.role != models.UserRole.SUPER_ADMIN:
        raise HTTPException(
            status_code=400, detail="The user doesn't have enough privileges"
        )
    return current_user

def get_course_for_member(db: Session, course_id: int, user: models.User) -> models.Course:
    """
    Get a course, or refuse: students must be enrolled in it and lecturers must teach it.
    """
    course = db.query(models.Course).filter(models.Course.id == course_id).first()
    if not course:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Course not found")

    if user.role == models.UserRole.STUDENT:
        enrollment = db.query(models.StudentEnrollment).filter(
            models.StudentEnrollment.student_id == user.id,
            models.StudentEnrollment.course_id == course_id,
            models.StudentEnrollment.is_active == True
        ).first()
        if not enrollment:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You must be enrolled in this course"
            )
    elif user.role == models.UserRole.LECTURER and course.lecturer_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only use courses assigned to you"
        )
    return course

def can_open_file(db: Session, material: models.Material, user: models.User) -> bool:
    """
    Whether the user may open an uploaded file: admins, its uploader, lecturers of a course
    it belongs to, and students enrolled in a course where it is approved.
    """
    if user.role == models.UserRole.SUPER_ADMIN or material.uploaded_by == user.id:
        return True

    topics = db.query(models.MaterialTopic.id).filter(models.MaterialTopic.material_id == material.id)
    if user.role == models.UserRole.LECTURER:
        topics = topics.join(
            models.Course, models.Course.id == models.MaterialTopic.course_id
        ).filter(models.Course.lecturer_id == user.id)
    else:
        topics = topics.join(
            models.StudentEnrollment,
            models.StudentEnrollment.course_id == models.MaterialTopic.course_id
        ).filter(
            models.StudentEnrollment.student_id == user.id,
            models.StudentEnrollment.is_active == True,
            models.MaterialTopic.approved_by_lecturer == True,
        )
    return topics.first() is not None

def material_file_response(material: models.Material) -> FileResponse:
    """Send a material's file, or 404 if it has none."""
    path = Path(material.file_path) if material.file_path else None
    if path and not path.is_file():
        # Records made on another computer hold that computer's folder
        path = Path(settings.LECTURER_MATERIALS_DIR) / path.name
    if not path or not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found on server")
    return FileResponse(path, media_type=material.content_type, filename=material.file_name)

def get_current_lecturer(
    current_user: models.User = Depends(get_current_active_user),
) -> models.User:
    """
    Dependency to ensure the current user is a lecturer or super admin.
    Used for course and syllabus management endpoints.
    """
    if current_user.role not in [models.UserRole.LECTURER, models.UserRole.SUPER_ADMIN]:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only lecturers and super admins can perform this action"
        )
    return current_user
