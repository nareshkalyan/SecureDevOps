
import os
import uuid
from fastapi.responses import FileResponse
from fastapi import Path
from app.security.dependencies import get_workspace_access
import csv
import io
import logging

from fastapi import (
    APIRouter, Depends, HTTPException,
    UploadFile, File, status
)
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.document import Document
from app.models.workspace import Workspace
from app.models.user import User
from app.schemas.document import DocumentResponse
from app.security.dependencies import get_current_user
from app.config import MAX_FILE_SIZE, ALLOWED_CONTENT_TYPES

logger = logging.getLogger(__name__)


router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)

UPLOAD_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "uploads"
)

os.makedirs(UPLOAD_DIR, exist_ok=True)

def validate_file_signature(content: bytes, content_type: str) -> bool:
    signatures = {
        "application/pdf": content.startswith(b"%PDF-"),
        "image/jpeg": content.startswith(b"\xff\xd8\xff"),
        "image/png": content.startswith(b"\x89PNG\r\n\x1a\n")
    }

    if content_type in ["text/plain", "text/csv"]:
        try:
            text_content = content.decode("utf-8")

            if content_type == "text/csv":
                list(csv.reader(io.StringIO(text_content), strict=True))

            return True

        except (UnicodeDecodeError, csv.Error):
            return False

    return signatures.get(content_type, False)

@router.post(
    "/upload/{workspace_id}",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED
)
async def upload_document(
    workspace_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    access_role = get_workspace_access(
        workspace_id,
        current_user,
        db
    )

    if access_role not in ["owner", "editor"]:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to upload documents"
        )



    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=400,
         detail="File type not allowed"
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if not validate_file_signature(content, file.content_type):
        raise HTTPException(
            status_code=400,
            detail="File content does not match the declared file type"
    )

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Empty files are not allowed"
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="File size exceeds the 5 MB limit"
        )

    stored_filename = f"{uuid.uuid4().hex}"
    file_path = os.path.join(UPLOAD_DIR, stored_filename)

    try:
        with open(file_path, "xb") as uploaded_file:
            uploaded_file.write(content)

        new_document = Document(
            original_filename=os.path.basename(file.filename or "unnamed"),
            stored_filename=stored_filename,
            content_type=file.content_type,
            file_size=len(content),
            workspace_id=workspace_id,
            uploaded_by=current_user.id
        )

        db.add(new_document)
        db.commit()
        db.refresh(new_document)

        return new_document

    except Exception:
        db.rollback()

        logger.exception("Document upload failed")

        if os.path.exists(file_path):
            os.remove(file_path)

        raise HTTPException(
            status_code=500,
            detail="Document upload failed"
        )

    finally:
        await file.close()


# List documents in a workspace
@router.get(
    "/workspace/{workspace_id}",
    response_model=list[DocumentResponse]
)
def list_workspace_documents(
    workspace_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_workspace_access(
        workspace_id,
        current_user,
        db
    )

    documents = db.query(Document).filter(
        Document.workspace_id == workspace_id
    ).all()

    return documents

# Download a document
@router.get("/download/{document_id}")
def download_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    get_workspace_access(
    document.workspace_id,
    current_user,
    db
)

    file_path = os.path.join(
        UPLOAD_DIR,
        document.stored_filename
    )

    if not os.path.isfile(file_path):
        raise HTTPException(
            status_code=404,
            detail="Stored file not found"
        )

    return FileResponse(
        path=file_path,
        filename=document.original_filename,
        media_type=document.content_type or "application/octet-stream"
    )


# Delete a document
@router.delete("/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    document = db.query(Document).filter(
        Document.id == document_id
    ).first()

    if document is None:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    access_role = get_workspace_access(
        document.workspace_id,
        current_user,
        db
    )

    if access_role not in ["owner", "editor"]:
        raise HTTPException(
            status_code=403,
            detail="You do not have permission to delete documents"
        )

    file_path = os.path.join(
        UPLOAD_DIR,
        document.stored_filename
    )

    try:
        db.delete(document)
        db.commit()

    except Exception:
        db.rollback()
        logger.exception("Document deletion failed")

        raise HTTPException(
            status_code=500,
            detail="Document deletion failed"
        )

    if os.path.isfile(file_path):
        try:
            os.remove(file_path)
        except OSError:
            logger.exception(
                "Document record deleted, but physical file cleanup failed"
            )

    return {
        "message": "Document deleted successfully",
        "document_id": document_id
    }
