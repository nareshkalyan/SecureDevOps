
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

def test_home_endpoint(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "message": "Welcome to SecureDevOps API",
        "status": "running"
    }

def test_database_connection(client, db_session):
    from sqlalchemy import text

    result = db_session.execute(text("SELECT 1")).scalar()

    assert result == 1


def test_user_registration(client):
    response = client.post(
        "/auth/register",
        json={
            "username": "pytest_user",
            "email": "pytest@example.com",
            "password": "SecureTest@123"
        }
    )

    assert response.status_code == 201
    assert response.json()["username"] == "pytest_user"
    assert response.json()["email"] == "pytest@example.com"
    assert "hashed_password" not in response.json()


def test_user_login(client):
    # Register a user first
    client.post(
        "/auth/register",
        json={
            "username": "login_test",
            "email": "login@example.com",
            "password": "SecureLogin@123"
        }
    )

    # Attempt login
    response = client.post(
        "/auth/login",
        json={
            "username_or_email": "login_test",
            "password": "SecureLogin@123"
        }
    )

    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_with_wrong_password(client):
    # Register a user
    client.post(
        "/auth/register",
        json={
            "username": "wrongpass_test",
            "email": "wrongpass@example.com",
            "password": "CorrectPass@123"
        }
    )

    # Attempt login with an incorrect password
    response = client.post(
        "/auth/login",
        json={
            "username_or_email": "wrongpass_test",
            "password": "WrongPass@123"
        }
    )

    assert response.status_code == 401
    assert "access_token" not in response.json()

def test_login_rolls_back_when_hash_update_fails(client, monkeypatch):
    client.post(
        "/auth/register",
        json={
            "username": "rollback_test",
            "email": "rollback@example.com",
            "password": "CorrectPass@123"
        }
    )

    rollback_called = False

    def mock_verify_and_update(password, hashed_password):
        return True, "updated_test_hash"

    def mock_commit(self):
        raise SQLAlchemyError("Simulated database failure")

    original_rollback = Session.rollback

    def mock_rollback(self):
        nonlocal rollback_called
        rollback_called = True
        original_rollback(self)

    monkeypatch.setattr(
        "app.api.auth.verify_and_update_password",
        mock_verify_and_update
    )
    monkeypatch.setattr(Session, "commit", mock_commit)
    monkeypatch.setattr(Session, "rollback", mock_rollback)

    response = client.post(
        "/auth/login",
        json={
            "username_or_email": "rollback_test",
            "password": "CorrectPass@123"
        }
    )

    assert response.status_code == 500
    assert rollback_called is True
    assert response.json()["detail"] == (
        "Unable to complete login. Please try again."
    )

def test_duplicate_user_registration(client):
    user_data = {
        "username": "duplicate_test",
        "email": "duplicate@example.com",
        "password": "SecureDuplicate@123"
    }

    # First registration should succeed
    first_response = client.post(
        "/auth/register",
        json=user_data
    )

    assert first_response.status_code == 201

    # Second registration with the same details should fail
    second_response = client.post(
        "/auth/register",
        json=user_data
    )

    assert second_response.status_code == 409


def test_access_protected_endpoint_without_token(client):
    response = client.get("/users/me")

    assert response.status_code == 401


def test_access_protected_endpoint_with_valid_token(client):
    # Register a user
    client.post(
        "/auth/register",
        json={
            "username": "auth_test",
            "email": "auth@example.com",
            "password": "SecureAuth@123"
        }
    )

    # Login and obtain JWT token
    login_response = client.post(
        "/auth/login",
        json={
            "username_or_email": "auth_test",
            "password": "SecureAuth@123"
        }
    )

    token = login_response.json()["access_token"]

    # Access protected endpoint using the token
    response = client.get(
        "/users/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert response.json()["username"] == "auth_test"


def test_normal_user_cannot_access_admin_endpoint(client):
    # Register a normal user
    client.post(
        "/auth/register",
        json={
            "username": "rbac_test",
            "email": "rbac@example.com",
            "password": "SecureRBAC@123"
        }
    )

    # Login as the normal user
    login_response = client.post(
        "/auth/login",
        json={
            "username_or_email": "rbac_test",
            "password": "SecureRBAC@123"
        }
    )

    token = login_response.json()["access_token"]

    # Attempt to access the admin endpoint
    response = client.get(
        "/users/admin",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 403


def test_admin_can_access_admin_endpoint(client, db_session):
    from app.models.user import User
    from app.security.password import hash_password

    # Create an administrator directly in the test database
    admin = User(
        username="pytest_admin",
        email="pytest_admin@example.com",
        hashed_password=hash_password("SecureAdmin@123"),
        role="admin",
        is_active=True
    )

    db_session.add(admin)
    db_session.commit()

    # Login as administrator
    login_response = client.post(
        "/auth/login",
        json={
            "username_or_email": "pytest_admin",
            "password": "SecureAdmin@123"
        }
    )

    assert login_response.status_code == 200

    token = login_response.json()["access_token"]

    # Access admin dashboard
    response = client.get(
        "/users/admin",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 200
    assert response.json()["username"] == "pytest_admin"
    assert response.json()["role"] == "admin"


def test_user_cannot_access_another_users_workspace(client):
    # Register the workspace owner
    client.post(
        "/auth/register",
        json={
            "username": "workspace_owner",
            "email": "owner@example.com",
            "password": "SecureOwner@123"
        }
    )

    # Login as owner
    owner_login = client.post(
        "/auth/login",
        json={
            "username_or_email": "workspace_owner",
            "password": "SecureOwner@123"
        }
    )

    owner_token = owner_login.json()["access_token"]

    # Create a private workspace
    workspace_response = client.post(
        "/workspaces/",
        json={
            "name": "Private Workspace",
            "description": "Owner-only workspace"
        },
        headers={
            "Authorization": f"Bearer {owner_token}"
        }
    )

    assert workspace_response.status_code == 201

    workspace_id = workspace_response.json()["id"]

    # Register another user
    client.post(
        "/auth/register",
        json={
            "username": "unauthorized_user",
            "email": "unauthorized@example.com",
            "password": "SecureUser@123"
        }
    )

    # Login as the second user
    user_login = client.post(
        "/auth/login",
        json={
            "username_or_email": "unauthorized_user",
            "password": "SecureUser@123"
        }
    )

    user_token = user_login.json()["access_token"]

    # Attempt to access the owner's workspace
    response = client.get(
        f"/workspaces/{workspace_id}",
        headers={
            "Authorization": f"Bearer {user_token}"
        }
    )

    assert response.status_code == 404


def test_workspace_creation_without_token(client):
    response = client.post(
        "/workspaces/",
        json={
            "name": "Unauthorized Workspace",
            "description": "This should not be created"
        }
    )

    assert response.status_code == 401


def test_user_cannot_update_another_users_workspace(client):
    # Register owner
    client.post(
        "/auth/register",
        json={
            "username": "update_owner",
            "email": "update_owner@example.com",
            "password": "SecureOwner@123"
        }
    )

    owner_login = client.post(
        "/auth/login",
        json={
            "username_or_email": "update_owner",
            "password": "SecureOwner@123"
        }
    )

    owner_token = owner_login.json()["access_token"]

    # Create workspace
    workspace_response = client.post(
        "/workspaces/",
        json={
            "name": "Original Workspace",
            "description": "Owner's private workspace"
        },
        headers={"Authorization": f"Bearer {owner_token}"}
    )

    workspace_id = workspace_response.json()["id"]

    # Register another user
    client.post(
        "/auth/register",
        json={
            "username": "update_attacker",
            "email": "update_attacker@example.com",
            "password": "SecureUser@123"
        }
    )

    attacker_login = client.post(
        "/auth/login",
        json={
            "username_or_email": "update_attacker",
            "password": "SecureUser@123"
        }
    )

    attacker_token = attacker_login.json()["access_token"]

    # Attempt unauthorized workspace modification
    response = client.put(
        f"/workspaces/{workspace_id}",
        json={"name": "Hacked Workspace"},
        headers={"Authorization": f"Bearer {attacker_token}"}
    )

    assert response.status_code == 404


def test_user_cannot_delete_another_users_workspace(client):
    # Register workspace owner
    client.post(
        "/auth/register",
        json={
            "username": "delete_owner",
            "email": "delete_owner@example.com",
            "password": "SecureOwner@123"
        }
    )

    owner_login = client.post(
        "/auth/login",
        json={
            "username_or_email": "delete_owner",
            "password": "SecureOwner@123"
        }
    )

    owner_token = owner_login.json()["access_token"]

    # Create workspace
    workspace_response = client.post(
        "/workspaces/",
        json={
            "name": "Protected Workspace",
            "description": "Should not be deleted by another user"
        },
        headers={"Authorization": f"Bearer {owner_token}"}
    )

    workspace_id = workspace_response.json()["id"]

    # Register another user
    client.post(
        "/auth/register",
        json={
            "username": "delete_attacker",
            "email": "delete_attacker@example.com",
            "password": "SecureUser@123"
        }
    )

    attacker_login = client.post(
        "/auth/login",
        json={
            "username_or_email": "delete_attacker",
            "password": "SecureUser@123"
        }
    )

    attacker_token = attacker_login.json()["access_token"]

    # Attempt unauthorized deletion
    response = client.delete(
        f"/workspaces/{workspace_id}",
        headers={"Authorization": f"Bearer {attacker_token}"}
    )

    assert response.status_code == 404


def test_non_member_cannot_view_workspace_members(client):
    # Register workspace owner
    client.post(
        "/auth/register",
        json={
            "username": "members_owner",
            "email": "members_owner@example.com",
            "password": "SecureOwner@123"
        }
    )

    owner_login = client.post(
        "/auth/login",
        json={
            "username_or_email": "members_owner",
            "password": "SecureOwner@123"
        }
    )

    owner_token = owner_login.json()["access_token"]

    # Create workspace
    workspace_response = client.post(
        "/workspaces/",
        json={
            "name": "Members Test Workspace",
            "description": "Testing member-list access"
        },
        headers={"Authorization": f"Bearer {owner_token}"}
    )

    workspace_id = workspace_response.json()["id"]

    # Register non-member
    client.post(
        "/auth/register",
        json={
            "username": "members_outsider",
            "email": "members_outsider@example.com",
            "password": "SecureUser@123"
        }
    )

    outsider_login = client.post(
        "/auth/login",
        json={
            "username_or_email": "members_outsider",
            "password": "SecureUser@123"
        }
    )

    outsider_token = outsider_login.json()["access_token"]

    # Attempt to view workspace members
    response = client.get(
        f"/workspaces/{workspace_id}/members",
        headers={"Authorization": f"Bearer {outsider_token}"}
    )

    assert response.status_code == 404

def test_non_owner_cannot_add_workspace_member(client):
    # Register workspace owner
    owner_register = client.post(
        "/auth/register",
        json={
            "username": "add_owner",
            "email": "add_owner@example.com",
            "password": "SecureOwner@123"
        }
    )

    assert owner_register.status_code == 201

    owner_login = client.post(
        "/auth/login",
        json={
            "username_or_email": "add_owner",
            "password": "SecureOwner@123"
        }
    )

    assert owner_login.status_code == 200
    owner_token = owner_login.json()["access_token"]

    # Create workspace
    workspace_response = client.post(
        "/workspaces/",
        json={
            "name": "Member Addition Test",
            "description": "Testing member addition permissions"
        },
        headers={"Authorization": f"Bearer {owner_token}"}
    )

    assert workspace_response.status_code == 201
    workspace_id = workspace_response.json()["id"]

    # Register another user
    outsider_register = client.post(
        "/auth/register",
        json={
            "username": "add_outsider",
            "email": "add_outsider@example.com",
            "password": "SecureUser@123"
        }
    )

    assert outsider_register.status_code == 201
    outsider_id = outsider_register.json()["id"]

    outsider_login = client.post(
        "/auth/login",
        json={
            "username_or_email": "add_outsider",
            "password": "SecureUser@123"
        }
    )

    assert outsider_login.status_code == 200
    outsider_token = outsider_login.json()["access_token"]

    # Attempt to add another user as a workspace member
    response = client.post(
        f"/workspaces/{workspace_id}/members",
        json={
            "user_id": outsider_id,
            "role": "viewer"
        },
        headers={"Authorization": f"Bearer {outsider_token}"}
    )

    assert response.status_code in (403, 404)


def test_non_owner_cannot_remove_workspace_member(client):
    # Register workspace owner
    owner_register = client.post(
        "/auth/register",
        json={
            "username": "remove_owner",
            "email": "remove_owner@example.com",
            "password": "SecureOwner@123"
        }
    )

    assert owner_register.status_code == 201

    owner_login = client.post(
        "/auth/login",
        json={
            "username_or_email": "remove_owner",
            "password": "SecureOwner@123"
        }
    )

    assert owner_login.status_code == 200
    owner_token = owner_login.json()["access_token"]

    # Create workspace
    workspace_response = client.post(
        "/workspaces/",
        json={
            "name": "Member Removal Test",
            "description": "Testing member removal permissions"
        },
        headers={"Authorization": f"Bearer {owner_token}"}
    )

    assert workspace_response.status_code == 201
    workspace_id = workspace_response.json()["id"]

    # Register another user
    member_register = client.post(
        "/auth/register",
        json={
            "username": "remove_member",
            "email": "remove_member@example.com",
            "password": "SecureUser@123"
        }
    )

    assert member_register.status_code == 201
    member_id = member_register.json()["id"]

    # Register an outsider
    outsider_register = client.post(
        "/auth/register",
        json={
            "username": "remove_outsider",
            "email": "remove_outsider@example.com",
            "password": "SecureUser@123"
        }
    )

    assert outsider_register.status_code == 201

    outsider_login = client.post(
        "/auth/login",
        json={
            "username_or_email": "remove_outsider",
            "password": "SecureUser@123"
        }
    )

    assert outsider_login.status_code == 200
    outsider_token = outsider_login.json()["access_token"]

    # Owner adds a viewer
    add_response = client.post(
        f"/workspaces/{workspace_id}/members",
        json={
            "user_id": member_id,
            "role": "viewer"
        },
        headers={"Authorization": f"Bearer {owner_token}"}
    )

    assert add_response.status_code == 201

    # Outsider attempts to remove the member
    response = client.delete(
        f"/workspaces/{workspace_id}/members/{member_id}",
        headers={"Authorization": f"Bearer {outsider_token}"}
    )

    assert response.status_code in (403, 404)


def test_non_owner_cannot_update_workspace_member_role(client):
    # Register workspace owner
    owner_register = client.post(
        "/auth/register",
        json={
            "username": "role_owner",
            "email": "role_owner@example.com",
            "password": "SecureOwner@123"
        }
    )

    assert owner_register.status_code == 201

    owner_login = client.post(
        "/auth/login",
        json={
            "username_or_email": "role_owner",
            "password": "SecureOwner@123"
        }
    )

    assert owner_login.status_code == 200
    owner_token = owner_login.json()["access_token"]

    # Create workspace
    workspace_response = client.post(
        "/workspaces/",
        json={
            "name": "Role Update Test",
            "description": "Testing member role permissions"
        },
        headers={"Authorization": f"Bearer {owner_token}"}
    )

    assert workspace_response.status_code == 201
    workspace_id = workspace_response.json()["id"]

    # Register a workspace member
    member_register = client.post(
        "/auth/register",
        json={
            "username": "role_member",
            "email": "role_member@example.com",
            "password": "SecureUser@123"
        }
    )

    assert member_register.status_code == 201
    member_user_id = member_register.json()["id"]

    # Owner adds the member as a viewer
    add_response = client.post(
        f"/workspaces/{workspace_id}/members",
        json={
            "user_id": member_user_id,
            "role": "viewer"
        },
        headers={"Authorization": f"Bearer {owner_token}"}
    )

    assert add_response.status_code == 201

    # Register an outsider
    outsider_register = client.post(
        "/auth/register",
        json={
            "username": "role_outsider",
            "email": "role_outsider@example.com",
            "password": "SecureUser@123"
        }
    )

    assert outsider_register.status_code == 201

    outsider_login = client.post(
        "/auth/login",
        json={
            "username_or_email": "role_outsider",
            "password": "SecureUser@123"
        }
    )

    assert outsider_login.status_code == 200
    outsider_token = outsider_login.json()["access_token"]

    # Outsider attempts to promote the viewer to editor
    response = client.patch(
        f"/workspaces/{workspace_id}/members/{member_user_id}",
        json={"role": "editor"},
        headers={"Authorization": f"Bearer {outsider_token}"}
    )

    assert response.status_code == 404

def test_document_list_without_token(client):
    response = client.get("/documents/workspace/1")

    assert response.status_code == 401


def test_document_upload_without_token(client):
    response = client.post(
        "/documents/upload/1",
        files={
            "file": (
                "test.txt",
                b"Unauthorized document upload test",
                "text/plain"
            )
        }
    )

    assert response.status_code == 401


def test_document_deletion_without_token(client):
    response = client.delete("/documents/1")

    assert response.status_code == 401


def test_document_download_without_token(client):
    response = client.get("/documents/download/1")

    assert response.status_code == 401

def test_non_member_cannot_download_document(client, db_session):
    from app.models.user import User
    from app.models.workspace import Workspace
    from app.models.document import Document
    from app.security.password import hash_password

    # Create workspace owner
    owner = User(
        username="owner_test",
        email="owner_test@example.com",
        hashed_password=hash_password("OwnerPass123")
    )
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    # Create another user who is not a workspace member
    outsider = User(
        username="outsider_test",
        email="outsider_test@example.com",
        hashed_password=hash_password("OutsiderPass123")
    )
    db_session.add(outsider)
    db_session.commit()
    db_session.refresh(outsider)

    # Create workspace
    workspace = Workspace(
        name="Private Workspace",
        description="Private test workspace",
        owner_id=owner.id
    )
    db_session.add(workspace)
    db_session.commit()
    db_session.refresh(workspace)

    # Create document record
    document = Document(
        original_filename="private.txt",
        stored_filename="test_private_file",
        content_type="text/plain",
        file_size=20,
        workspace_id=workspace.id,
        uploaded_by=owner.id
    )
    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)

    # Login as outsider
    login_response = client.post(
        "/auth/login",
        json={
            "username_or_email": "outsider_test",
            "password": "OutsiderPass123"
        }
    )

    token = login_response.json()["access_token"]

    # Attempt to download another user's document
    response = client.get(
        f"/documents/download/{document.id}",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "You do not have access to this workspace"

def test_viewer_cannot_upload_document(client, db_session):
    from app.models.user import User
    from app.models.workspace import Workspace
    from app.models.workspace_member import WorkspaceMember
    from app.security.password import hash_password

    # Create workspace owner
    owner = User(
        username="viewer_owner",
        email="viewer_owner@example.com",
        hashed_password=hash_password("OwnerPass123")
    )
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    # Create viewer
    viewer = User(
        username="test_viewer",
        email="test_viewer@example.com",
        hashed_password=hash_password("ViewerPass123")
    )
    db_session.add(viewer)
    db_session.commit()
    db_session.refresh(viewer)

    # Create workspace
    workspace = Workspace(
        name="Viewer Test Workspace",
        description="Testing viewer permissions",
        owner_id=owner.id
    )
    db_session.add(workspace)
    db_session.commit()
    db_session.refresh(workspace)

    # Add viewer to workspace
    membership = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=viewer.id,
        role="viewer"
    )
    db_session.add(membership)
    db_session.commit()

    # Login as viewer
    login_response = client.post(
        "/auth/login",
        json={
            "username_or_email": "test_viewer",
            "password": "ViewerPass123"
        }
    )

    token = login_response.json()["access_token"]

    # Attempt document upload
    response = client.post(
        f"/documents/upload/{workspace.id}",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "viewer_test.txt",
                b"Viewer upload test",
                "text/plain"
            )
        }
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "You do not have permission to upload documents"

def test_viewer_cannot_delete_document(client, db_session):
    from app.models.user import User
    from app.models.workspace import Workspace
    from app.models.workspace_member import WorkspaceMember
    from app.models.document import Document
    from app.security.password import hash_password

    owner = User(
        username="delete_owner",
        email="delete_owner@example.com",
        hashed_password=hash_password("OwnerPass123")
    )
    viewer = User(
        username="delete_viewer",
        email="delete_viewer@example.com",
        hashed_password=hash_password("ViewerPass123")
    )

    db_session.add_all([owner, viewer])
    db_session.commit()
    db_session.refresh(owner)
    db_session.refresh(viewer)

    workspace = Workspace(
        name="Delete Test Workspace",
        description="Testing viewer deletion permissions",
        owner_id=owner.id
    )
    db_session.add(workspace)
    db_session.commit()
    db_session.refresh(workspace)

    membership = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=viewer.id,
        role="viewer"
    )
    db_session.add(membership)
    db_session.commit()

    document = Document(
        original_filename="delete_test.txt",
        stored_filename="test_delete_file",
        content_type="text/plain",
        file_size=20,
        workspace_id=workspace.id,
        uploaded_by=owner.id
    )
    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)

    login_response = client.post(
        "/auth/login",
        json={
            "username_or_email": "delete_viewer",
            "password": "ViewerPass123"
        }
    )

    token = login_response.json()["access_token"]

    response = client.delete(
        f"/documents/{document.id}",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403
    assert response.json()["detail"] == "You do not have permission to delete documents"

def test_viewer_can_download_document(client, db_session, tmp_path, monkeypatch):
    from app.models.user import User
    from app.models.workspace import Workspace
    from app.models.workspace_member import WorkspaceMember
    from app.models.document import Document
    from app.security.password import hash_password

    # Use a temporary upload directory for this test
    monkeypatch.setattr(
        "app.api.documents.UPLOAD_DIR",
        str(tmp_path)
    )

    owner = User(
        username="download_owner",
        email="download_owner@example.com",
        hashed_password=hash_password("OwnerPass123")
    )

    viewer = User(
        username="download_viewer",
        email="download_viewer@example.com",
        hashed_password=hash_password("ViewerPass123")
    )

    db_session.add_all([owner, viewer])
    db_session.commit()
    db_session.refresh(owner)
    db_session.refresh(viewer)

    workspace = Workspace(
        name="Viewer Download Workspace",
        description="Testing viewer download permissions",
        owner_id=owner.id
    )

    db_session.add(workspace)
    db_session.commit()
    db_session.refresh(workspace)

    membership = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=viewer.id,
        role="viewer"
    )

    db_session.add(membership)
    db_session.commit()

    document = Document(
        original_filename="viewer_download.txt",
        stored_filename="viewer_download_test_file",
        content_type="text/plain",
        file_size=23,
        workspace_id=workspace.id,
        uploaded_by=owner.id
    )

    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)

    file_path = tmp_path / document.stored_filename
    file_path.write_bytes(b"Viewer download test!")

    try:
        login_response = client.post(
            "/auth/login",
            json={
                "username_or_email": "download_viewer",
                "password": "ViewerPass123"
            }
        )

        assert login_response.status_code == 200
        token = login_response.json()["access_token"]

        response = client.get(
            f"/documents/download/{document.id}",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        assert response.content == b"Viewer download test!"

    finally:
        if file_path.is_file():
            file_path.unlink()

def test_upload_rejects_unsupported_file_type(client, db_session):
    from app.models.user import User
    from app.models.workspace import Workspace
    from app.security.password import hash_password

    owner = User(
        username="filetype_owner",
        email="filetype_owner@example.com",
        hashed_password=hash_password("OwnerPass123")
    )
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    workspace = Workspace(
        name="File Type Test Workspace",
        description="Testing unsupported file types",
        owner_id=owner.id
    )
    db_session.add(workspace)
    db_session.commit()
    db_session.refresh(workspace)

    login_response = client.post(
        "/auth/login",
        json={
            "username_or_email": "filetype_owner",
            "password": "OwnerPass123"
        }
    )

    token = login_response.json()["access_token"]

    response = client.post(
        f"/documents/upload/{workspace.id}",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "malicious.exe",
                b"test executable content",
                "application/octet-stream"
            )
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "File type not allowed"

def test_upload_rejects_invalid_file_signature(client, db_session):
    from app.models.user import User
    from app.models.workspace import Workspace
    from app.security.password import hash_password

    owner = User(
        username="signature_owner",
        email="signature_owner@example.com",
        hashed_password=hash_password("OwnerPass123")
    )
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    workspace = Workspace(
        name="Signature Test Workspace",
        description="Testing invalid file signatures",
        owner_id=owner.id
    )
    db_session.add(workspace)
    db_session.commit()
    db_session.refresh(workspace)

    login_response = client.post(
        "/auth/login",
        json={
            "username_or_email": "signature_owner",
            "password": "OwnerPass123"
        }
    )

    token = login_response.json()["access_token"]

    response = client.post(
        f"/documents/upload/{workspace.id}",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "malicious.pdf",
                b"This is executable content, not a PDF",
                "application/pdf"
            )
        }
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "File content does not match the declared file type"
    )

def test_upload_rejects_empty_file(client, db_session):
    from app.models.user import User
    from app.models.workspace import Workspace
    from app.security.password import hash_password

    owner = User(
        username="emptyfile_owner",
        email="emptyfile_owner@example.com",
        hashed_password=hash_password("OwnerPass123")
    )
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    workspace = Workspace(
        name="Empty File Test Workspace",
        description="Testing empty file uploads",
        owner_id=owner.id
    )
    db_session.add(workspace)
    db_session.commit()
    db_session.refresh(workspace)

    login_response = client.post(
        "/auth/login",
        json={
            "username_or_email": "emptyfile_owner",
            "password": "OwnerPass123"
        }
    )

    token = login_response.json()["access_token"]

    response = client.post(
        f"/documents/upload/{workspace.id}",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "empty.txt",
                b"",
                "text/plain"
            )
        }
    )

    assert response.status_code == 400

def test_upload_rejects_oversized_file(client, db_session):
    from app.models.user import User
    from app.models.workspace import Workspace
    from app.security.password import hash_password
    from app.config import MAX_FILE_SIZE

    owner = User(
        username="oversize_owner",
        email="oversize_owner@example.com",
        hashed_password=hash_password("OwnerPass123")
    )
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    workspace = Workspace(
        name="Oversized File Test Workspace",
        description="Testing oversized uploads",
        owner_id=owner.id
    )
    db_session.add(workspace)
    db_session.commit()
    db_session.refresh(workspace)

    login_response = client.post(
        "/auth/login",
        json={
            "username_or_email": "oversize_owner",
            "password": "OwnerPass123"
        }
    )

    token = login_response.json()["access_token"]

    oversized_content = b"A" * (MAX_FILE_SIZE + 1)

    response = client.post(
        f"/documents/upload/{workspace.id}",
        headers={"Authorization": f"Bearer {token}"},
        files={
            "file": (
                "large.txt",
                oversized_content,
                "text/plain"
            )
        }
    )

    assert response.status_code == 413

def test_upload_valid_text_file(client, db_session, tmp_path):
    from app.models.user import User
    from app.models.workspace import Workspace
    from app.security.password import hash_password

    owner = User(
        username="validfile_owner",
        email="validfile_owner@example.com",
        hashed_password=hash_password("OwnerPass123")
    )
    db_session.add(owner)
    db_session.commit()
    db_session.refresh(owner)

    workspace = Workspace(
        name="Valid Upload Test Workspace",
        description="Testing valid text file uploads",
        owner_id=owner.id
    )
    db_session.add(workspace)
    db_session.commit()
    db_session.refresh(workspace)

    login_response = client.post(
        "/auth/login",
        json={
            "username_or_email": "validfile_owner",
            "password": "OwnerPass123"
        }
    )

    token = login_response.json()["access_token"]

    file_content = b"SecureDevOps valid test document"

    file_path = tmp_path / "test_document.txt"
    file_path.write_bytes(file_content)

    with open(file_path, "rb") as test_file:
        response = client.post(
            f"/documents/upload/{workspace.id}",
            headers={"Authorization": f"Bearer {token}"},
            files={
                "file": (
                    "test_document.txt",
                    test_file,
                    "text/plain"
                )
            }
        )

    assert response.status_code == 201
    assert response.json()["original_filename"] == "test_document.txt"
    assert response.json()["content_type"] == "text/plain"
    assert response.json()["file_size"] == len(file_content)

def test_login_rejects_sql_injection_payload(client):
    response = client.post(
        "/auth/login",
        json={
            "username_or_email": "' OR '1'='1",
            "password": "anything"
        }
    )

    assert response.status_code == 401
    assert response.json()["detail"] == (
        "Invalid username/email or password"
    )

def test_registration_treats_sql_injection_payload_as_plain_text(client):
    response = client.post(
        "/auth/register",
        json={
            "username": "' OR '1'='1",
            "email": "sqltest@example.com",
            "password": "StrongPass123"
        }
    )

    assert response.status_code == 201
    assert response.json()["username"] == "' OR '1'='1"

def test_workspace_endpoint_rejects_sql_injection(client, db_session):
    from app.models.user import User
    from app.security.password import hash_password

    user = User(
        username="sql_workspace_user",
        email="sql_workspace@example.com",
        hashed_password=hash_password("OwnerPass123")
    )

    db_session.add(user)
    db_session.commit()

    login_response = client.post(
        "/auth/login",
        json={
            "username_or_email": "sql_workspace_user",
            "password": "OwnerPass123"
        }
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/workspaces/1 OR 1=1",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422

def test_document_download_rejects_sql_injection(client, db_session):
    from app.models.user import User
    from app.security.password import hash_password

    user = User(
        username="sql_document_user",
        email="sql_document@example.com",
        hashed_password=hash_password("OwnerPass123")
    )

    db_session.add(user)
    db_session.commit()

    login_response = client.post(
        "/auth/login",
        json={
            "username_or_email": "sql_document_user",
            "password": "OwnerPass123"
        }
    )

    token = login_response.json()["access_token"]

    response = client.get(
        "/documents/download/1 OR 1=1",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 422

def test_non_member_cannot_delete_another_users_document(
    client, db_session, tmp_path
):
    from app.models.user import User
    from app.models.workspace import Workspace
    from app.models.document import Document
    from app.security.password import hash_password
    import uuid

    owner = User(
        username="idor_owner",
        email="idor_owner@example.com",
        hashed_password=hash_password("OwnerPass123")
    )

    attacker = User(
        username="idor_attacker",
        email="idor_attacker@example.com",
        hashed_password=hash_password("AttackerPass123")
    )

    db_session.add_all([owner, attacker])
    db_session.commit()
    db_session.refresh(owner)
    db_session.refresh(attacker)

    workspace = Workspace(
        name="IDOR Test Workspace",
        description="Testing unauthorized document deletion",
        owner_id=owner.id
    )

    db_session.add(workspace)
    db_session.commit()
    db_session.refresh(workspace)

    stored_filename = uuid.uuid4().hex

    document = Document(
        original_filename="private.txt",
        stored_filename=stored_filename,
        content_type="text/plain",
        file_size=12,
        workspace_id=workspace.id,
        uploaded_by=owner.id
    )

    db_session.add(document)
    db_session.commit()
    db_session.refresh(document)

    owner_login = client.post(
        "/auth/login",
        json={
            "username_or_email": "idor_owner",
            "password": "OwnerPass123"
        }
    )

    attacker_login = client.post(
        "/auth/login",
        json={
            "username_or_email": "idor_attacker",
            "password": "AttackerPass123"
        }
    )

    attacker_token = attacker_login.json()["access_token"]

    response = client.delete(
        f"/documents/{document.id}",
        headers={
            "Authorization": f"Bearer {attacker_token}"
        }
    )

    assert response.status_code == 403

    remaining_document = db_session.query(Document).filter(
        Document.id == document.id
    ).first()

    assert remaining_document is not None

def test_non_member_cannot_list_another_users_documents(client, db_session):
    from app.models.user import User
    from app.models.workspace import Workspace
    from app.security.password import hash_password

    owner = User(
        username="list_idor_owner",
        email="list_idor_owner@example.com",
        hashed_password=hash_password("OwnerPass123")
    )

    attacker = User(
        username="list_idor_attacker",
        email="list_idor_attacker@example.com",
        hashed_password=hash_password("AttackerPass123")
    )

    db_session.add_all([owner, attacker])
    db_session.commit()
    db_session.refresh(owner)

    workspace = Workspace(
        name="Private Documents Workspace",
        description="Testing document listing access",
        owner_id=owner.id
    )

    db_session.add(workspace)
    db_session.commit()
    db_session.refresh(workspace)

    login_response = client.post(
        "/auth/login",
        json={
            "username_or_email": "list_idor_attacker",
            "password": "AttackerPass123"
        }
    )

    token = login_response.json()["access_token"]

    response = client.get(
        f"/documents/workspace/{workspace.id}",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 403

def test_editor_cannot_change_another_members_role(client, db_session):
    from app.models.user import User
    from app.models.workspace import Workspace
    from app.models.workspace_member import WorkspaceMember
    from app.security.password import hash_password

    owner = User(
        username="role_owner",
        email="role_owner@example.com",
        hashed_password=hash_password("OwnerPass123")
    )

    editor = User(
        username="role_editor",
        email="role_editor@example.com",
        hashed_password=hash_password("EditorPass123")
    )

    viewer = User(
        username="role_viewer",
        email="role_viewer@example.com",
        hashed_password=hash_password("ViewerPass123")
    )

    db_session.add_all([owner, editor, viewer])
    db_session.commit()

    db_session.refresh(owner)
    db_session.refresh(editor)
    db_session.refresh(viewer)

    workspace = Workspace(
        name="Role Authorization Test",
        description="Testing editor permissions",
        owner_id=owner.id
    )

    db_session.add(workspace)
    db_session.commit()
    db_session.refresh(workspace)

    db_session.add_all([
        WorkspaceMember(
            workspace_id=workspace.id,
            user_id=editor.id,
            role="editor"
        ),
        WorkspaceMember(
            workspace_id=workspace.id,
            user_id=viewer.id,
            role="viewer"
        )
    ])
    db_session.commit()

    login_response = client.post(
        "/auth/login",
        json={
            "username_or_email": "role_editor",
            "password": "EditorPass123"
        }
    )

    token = login_response.json()["access_token"]

    response = client.patch(
        f"/workspaces/{workspace.id}/members/{viewer.id}",
        json={"role": "editor"},
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404

    db_session.refresh(
        db_session.query(WorkspaceMember).filter_by(
            workspace_id=workspace.id,
            user_id=viewer.id
        ).first()
    )

    member = db_session.query(WorkspaceMember).filter_by(
        workspace_id=workspace.id,
        user_id=viewer.id
    ).first()

    assert member.role == "viewer"

def test_editor_cannot_view_workspace_members(client, db_session):
    from app.models.user import User
    from app.models.workspace import Workspace
    from app.models.workspace_member import WorkspaceMember
    from app.security.password import hash_password

    owner = User(
        username="members_owner",
        email="members_owner@example.com",
        hashed_password=hash_password("OwnerPass123")
    )

    editor = User(
        username="members_editor",
        email="members_editor@example.com",
        hashed_password=hash_password("EditorPass123")
    )

    db_session.add_all([owner, editor])
    db_session.commit()
    db_session.refresh(owner)
    db_session.refresh(editor)

    workspace = Workspace(
        name="Members Access Test",
        description="Testing membership access",
        owner_id=owner.id
    )

    db_session.add(workspace)
    db_session.commit()
    db_session.refresh(workspace)

    db_session.add(
        WorkspaceMember(
            workspace_id=workspace.id,
            user_id=editor.id,
            role="editor"
        )
    )
    db_session.commit()

    login_response = client.post(
        "/auth/login",
        json={
            "username_or_email": "members_editor",
            "password": "EditorPass123"
        }
    )

    token = login_response.json()["access_token"]

    response = client.get(
        f"/workspaces/{workspace.id}/members",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404

def test_editor_cannot_remove_workspace_member(client, db_session):
    from app.models.user import User
    from app.models.workspace import Workspace
    from app.models.workspace_member import WorkspaceMember
    from app.security.password import hash_password

    owner = User(
        username="remove_owner",
        email="remove_owner@example.com",
        hashed_password=hash_password("OwnerPass123")
    )

    editor = User(
        username="remove_editor",
        email="remove_editor@example.com",
        hashed_password=hash_password("EditorPass123")
    )

    viewer = User(
        username="remove_viewer",
        email="remove_viewer@example.com",
        hashed_password=hash_password("ViewerPass123")
    )

    db_session.add_all([owner, editor, viewer])
    db_session.commit()

    db_session.refresh(owner)
    db_session.refresh(editor)
    db_session.refresh(viewer)

    workspace = Workspace(
        name="Member Removal Test",
        description="Testing editor removal permissions",
        owner_id=owner.id
    )

    db_session.add(workspace)
    db_session.commit()
    db_session.refresh(workspace)

    db_session.add_all([
        WorkspaceMember(
            workspace_id=workspace.id,
            user_id=editor.id,
            role="editor"
        ),
        WorkspaceMember(
            workspace_id=workspace.id,
            user_id=viewer.id,
            role="viewer"
        )
    ])
    db_session.commit()

    login_response = client.post(
        "/auth/login",
        json={
            "username_or_email": "remove_editor",
            "password": "EditorPass123"
        }
    )

    token = login_response.json()["access_token"]

    response = client.delete(
        f"/workspaces/{workspace.id}/members/{viewer.id}",
        headers={"Authorization": f"Bearer {token}"}
    )

    assert response.status_code == 404

    member = db_session.query(WorkspaceMember).filter_by(
        workspace_id=workspace.id,
        user_id=viewer.id
    ).first()

    assert member is not None

def test_workspace_role_endpoint_returns_correct_role(client, db_session):
    from app.models.user import User
    from app.models.workspace import Workspace
    from app.models.workspace_member import WorkspaceMember
    from app.security.password import hash_password
    owner = User(
        username="endpoint_owner",
        email="endpoint_owner@example.com",
        hashed_password=hash_password("OwnerPass123")
    )

    editor = User(
        username="endpoint_editor",
        email="endpoint_editor@example.com",
        hashed_password=hash_password("EditorPass123")
    )

    viewer = User(
        username="endpoint_viewer",
        email="endpoint_viewer@example.com",
        hashed_password=hash_password("ViewerPass123")
    )

    outsider = User(
        username="endpoint_outsider",
        email="endpoint_outsider@example.com",
        hashed_password=hash_password("OutsiderPass123")
    )

    db_session.add_all([owner, editor, viewer, outsider])
    db_session.commit()

    db_session.refresh(owner)
    db_session.refresh(editor)
    db_session.refresh(viewer)
    db_session.refresh(outsider)

    workspace = Workspace(
        name="Role Endpoint Test",
        description="Testing workspace role endpoint",
        owner_id=owner.id
    )

    db_session.add(workspace)
    db_session.commit()
    db_session.refresh(workspace)

    db_session.add_all([
        WorkspaceMember(
            workspace_id=workspace.id,
            user_id=editor.id,
            role="editor"
        ),
        WorkspaceMember(
            workspace_id=workspace.id,
            user_id=viewer.id,
            role="viewer"
        )
    ])

    db_session.commit()

    test_accounts = [
        ("endpoint_owner", "OwnerPass123", "owner"),
        ("endpoint_editor", "EditorPass123", "editor"),
        ("endpoint_viewer", "ViewerPass123", "viewer")
    ]

    for username, password, expected_role in test_accounts:
        login_response = client.post(
            "/auth/login",
            json={
                "username_or_email": username,
                "password": password
            }
        )

        token = login_response.json()["access_token"]

        response = client.get(
            f"/workspaces/{workspace.id}/my-role",
            headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == 200
        assert response.json()["role"] == expected_role

    outsider_login = client.post(
        "/auth/login",
        json={
            "username_or_email": "endpoint_outsider",
            "password": "OutsiderPass123"
        }
    )

    outsider_token = outsider_login.json()["access_token"]

    outsider_response = client.get(
        f"/workspaces/{workspace.id}/my-role",
        headers={"Authorization": f"Bearer {outsider_token}"}
    )

    assert outsider_response.status_code == 403

def test_login_rate_limit(client):
    responses = []

    for _ in range(6):
        response = client.post(
            "/auth/login",
            json={
                "username_or_email": "rate_limit_test_user",
                "password": "InvalidTestPassword123"
            }
        )
        responses.append(response.status_code)

    assert responses == [401, 401, 401, 401, 401, 429]


def test_registration_rate_limit(client):
    responses = []

    for i in range(6):
        response = client.post(
            "/auth/register",
            json={
                "username": f"rate_limit_user_{i}",
                "email": f"rate_limit_{i}@example.com",
                "password": "SecureTest@123"
            }
        )
        responses.append(response.status_code)

    assert responses == [201, 201, 201, 201, 201, 429]
