from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import or_

from app.database import get_db
from app.models.workspace import Workspace
from app.models.user import User
import os
import logging
from app.models.document import Document
from app.models.workspace_member import WorkspaceMember

from app.schemas.workspace import (
    WorkspaceCreate,
    WorkspaceResponse,
    WorkspaceUpdate
)
from app.security.dependencies import get_current_user

logger = logging.getLogger(__name__)

UPLOAD_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "uploads"
)


router = APIRouter(
    prefix="/workspaces",
    tags=["Workspaces"]
)


# Create a new workspace
@router.post(
    "/",
    response_model=WorkspaceResponse,
    status_code=status.HTTP_201_CREATED
)
def create_workspace(
    workspace_data: WorkspaceCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    new_workspace = Workspace(
        name=workspace_data.name,
        description=workspace_data.description,
        owner_id=current_user.id
    )

    db.add(new_workspace)
    db.commit()
    db.refresh(new_workspace)

    return new_workspace


# Get all workspaces owned by or shared with the logged-in user
@router.get("/", response_model=list[WorkspaceResponse])
def get_my_workspaces(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    workspaces = db.query(Workspace).outerjoin(
        WorkspaceMember,
        Workspace.id == WorkspaceMember.workspace_id
    ).filter(
        or_(
            Workspace.owner_id == current_user.id,
            WorkspaceMember.user_id == current_user.id
        )
    ).distinct().all()

    return workspaces


# Get a specific workspace accessible to the logged-in user
@router.get("/{workspace_id}", response_model=WorkspaceResponse)
def get_workspace(
    workspace_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    workspace = db.query(Workspace).outerjoin(
        WorkspaceMember,
        Workspace.id == WorkspaceMember.workspace_id
    ).filter(
        Workspace.id == workspace_id,
        or_(
            Workspace.owner_id == current_user.id,
            WorkspaceMember.user_id == current_user.id
        )
    ).first()

    if workspace is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found"
        )

    return workspace

# Update an existing workspace
@router.put("/{workspace_id}", response_model=WorkspaceResponse)
def update_workspace(
    workspace_id: int,
    workspace_data: WorkspaceUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    workspace = db.query(Workspace).filter(
        Workspace.id == workspace_id,
        Workspace.owner_id == current_user.id
    ).first()

    if workspace is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found"
        )

    update_data = workspace_data.model_dump(exclude_unset=True)

    if not update_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No fields provided for update"
        )

    for field, value in update_data.items():
        setattr(workspace, field, value)

    db.commit()
    db.refresh(workspace)

    return workspace


# Delete an existing workspace
@router.delete("/{workspace_id}")
def delete_workspace(
    workspace_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    workspace = db.query(Workspace).filter(
        Workspace.id == workspace_id,
        Workspace.owner_id == current_user.id
    ).first()

    if workspace is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Workspace not found"
        )

    # Find all documents in the workspace
    documents = db.query(Document).filter(
        Document.workspace_id == workspace_id
    ).all()

    # Find all workspace members
    members = db.query(WorkspaceMember).filter(
        WorkspaceMember.workspace_id == workspace_id
    ).all()

    # Store validated physical file paths
    file_paths = []

    for document in documents:
        stored_filename = document.stored_filename

        if (
            not stored_filename
            or len(stored_filename) != 32
            or not all(
                char in "0123456789abcdef"
                for char in stored_filename
            )
        ):
            logger.warning(
                "Skipping unsafe stored filename for document ID %s",
                document.id
            )
            continue

        file_path = os.path.join(
            UPLOAD_DIR,
            stored_filename
        )
        file_paths.append(file_path)

    try:
        # Delete document records
        for document in documents:
            db.delete(document)

        # Delete workspace member records
        for member in members:
            db.delete(member)

        # Delete workspace
        db.delete(workspace)

        db.commit()

    except Exception:
        db.rollback()

        logger.exception("Workspace deletion failed")

        raise HTTPException(
            status_code=500,
            detail="Workspace deletion failed"
        )

    # Remove physical document files after successful commit
    for file_path in file_paths:
        if os.path.isfile(file_path):
            try:
                os.remove(file_path)
            except OSError:
                logger.exception(
                    "Workspace deleted, but document file cleanup failed"
                )

    return {
        "message": "Workspace and associated data deleted successfully",
        "workspace_id": workspace_id,
        "deleted_documents": len(documents),
        "deleted_members": len(members)
    }
