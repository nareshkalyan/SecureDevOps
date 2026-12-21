
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.schemas.workspace_member import WorkspaceMemberUpdate

from app.database import get_db
from app.models.user import User
from app.models.workspace import Workspace
from app.models.workspace_member import WorkspaceMember
from app.schemas.workspace_member import (
    WorkspaceMemberCreate,
    WorkspaceMemberResponse
)
from app.security.dependencies import get_current_user


router = APIRouter(
    prefix="/workspaces",
    tags=["Workspace Members"]
)


@router.post(
    "/{workspace_id}/members",
    response_model=WorkspaceMemberResponse,
    status_code=status.HTTP_201_CREATED
)
def add_workspace_member(
    workspace_id: int,
    member_data: WorkspaceMemberCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Only the workspace owner can add members
    workspace = db.query(Workspace).filter(
        Workspace.id == workspace_id,
        Workspace.owner_id == current_user.id
    ).first()

    if workspace is None:
        raise HTTPException(
            status_code=404,
            detail="Workspace not found"
        )

    # Check whether the requested user exists
    new_member = db.query(User).filter(
        User.id == member_data.user_id,
        User.is_active == True
    ).first()

    if new_member is None:
        raise HTTPException(
            status_code=404,
            detail="Active user not found"
        )

    # The owner already has full access
    if new_member.id == current_user.id:
        raise HTTPException(
            status_code=409,
            detail="Workspace owner already has full access"
        )

    # Prevent duplicate memberships
    existing_member = db.query(WorkspaceMember).filter(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == member_data.user_id
    ).first()

    if existing_member:
        raise HTTPException(
            status_code=409,
            detail="User is already a workspace member"
        )

    membership = WorkspaceMember(
        workspace_id=workspace_id,
        user_id=member_data.user_id,
        role=member_data.role
    )

    db.add(membership)
    db.commit()
    db.refresh(membership)

    return membership


# List all members of a workspace
# Get the current user's role in a workspace
@router.get("/{workspace_id}/my-role")
def get_my_workspace_role(
    workspace_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    workspace = db.query(Workspace).filter(
        Workspace.id == workspace_id
    ).first()

    if workspace is None:
        raise HTTPException(
            status_code=404,
            detail="Workspace not found"
        )

    # Workspace owner has full access
    if workspace.owner_id == current_user.id:
        return {"role": "owner"}

    membership = db.query(WorkspaceMember).filter(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == current_user.id
    ).first()

    if membership is None:
        raise HTTPException(
            status_code=403,
            detail="You do not have access to this workspace"
        )

    return {"role": membership.role}

@router.get(
    "/{workspace_id}/members",
    response_model=list[WorkspaceMemberResponse]
)
def list_workspace_members(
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
            status_code=404,
            detail="Workspace not found"
        )

    members = db.query(WorkspaceMember).filter(
        WorkspaceMember.workspace_id == workspace_id
    ).all()

    return members


# Remove a member from a workspace
@router.delete(
    "/{workspace_id}/members/{user_id}"
)
def remove_workspace_member(
    workspace_id: int,
    user_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    workspace = db.query(Workspace).filter(
        Workspace.id == workspace_id,
        Workspace.owner_id == current_user.id
    ).first()

    if workspace is None:
        raise HTTPException(
            status_code=404,
            detail="Workspace not found"
        )

    member = db.query(WorkspaceMember).filter(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == user_id
    ).first()

    if member is None:
        raise HTTPException(
            status_code=404,
            detail="Workspace member not found"
        )

    db.delete(member)
    db.commit()

    return {
        "message": "Workspace member removed successfully",
        "workspace_id": workspace_id,
        "user_id": user_id
    }

# Update a member's role
@router.patch(
    "/{workspace_id}/members/{user_id}",
    response_model=WorkspaceMemberResponse
)
def update_workspace_member_role(
    workspace_id: int,
    user_id: int,
    member_data: WorkspaceMemberUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Only the workspace owner can update member roles
    workspace = db.query(Workspace).filter(
        Workspace.id == workspace_id,
        Workspace.owner_id == current_user.id
    ).first()

    if workspace is None:
        raise HTTPException(
            status_code=404,
            detail="Workspace not found"
        )

    member = db.query(WorkspaceMember).filter(
        WorkspaceMember.workspace_id == workspace_id,
        WorkspaceMember.user_id == user_id
    ).first()

    if member is None:
        raise HTTPException(
            status_code=404,
            detail="Workspace member not found"
        )

    member.role = member_data.role

    db.commit()
    db.refresh(member)

    return member

