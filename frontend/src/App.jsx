
import { useEffect, useState } from 'react'
import { checkAPIConnection } from './services/api'
import { getCurrentUser } from './services/auth'
import {
  getWorkspaces,
  createWorkspace,
  updateWorkspace,
  deleteWorkspace
} from './services/workspaces'

import {
  getWorkspaceDocuments,
  uploadDocument,
  downloadDocument,
  deleteDocument
} from './services/documents'

import './App.css'
import Login from './components/Login'
import Register from './components/Register'
import {
  getWorkspaceMembers,
  getMyWorkspaceRole,
  addWorkspaceMember,
  updateWorkspaceMember,
  removeWorkspaceMember
} from './services/members'

function App() {
    const [isAuthenticated, setIsAuthenticated] = useState(
    Boolean(sessionStorage.getItem('access_token'))
  )

  const [authPage, setAuthPage] = useState('login')
  const [currentUser, setCurrentUser] = useState(null)

const [workspaces, setWorkspaces] = useState([])
const [documents, setDocuments] = useState([])
const [totalDocuments, setTotalDocuments] = useState(0)
const [totalMembers, setTotalMembers] = useState(0)
const [members, setMembers] = useState([])
const [memberLoading, setMemberLoading] = useState(false)
const [memberError, setMemberError] = useState('')
const [selectedMemberWorkspaceId, setSelectedMemberWorkspaceId] = useState('')
const [newMemberUserId, setNewMemberUserId] = useState('')
const [newMemberRole, setNewMemberRole] = useState('viewer')

const [selectedWorkspaceId, setSelectedWorkspaceId] = useState(null)
const [selectedWorkspaceRole, setSelectedWorkspaceRole] = useState('')
const [documentLoading, setDocumentLoading] = useState(false)
const [documentError, setDocumentError] = useState('')

const [selectedFile, setSelectedFile] = useState(null)
const [uploadingDocument, setUploadingDocument] = useState(false)
const [uploadError, setUploadError] = useState('')
const [uploadSuccess, setUploadSuccess] = useState('')

const [workspaceLoading, setWorkspaceLoading] = useState(false)
const [workspaceError, setWorkspaceError] = useState('')

const [showWorkspaceForm, setShowWorkspaceForm] = useState(false)
const [workspaceName, setWorkspaceName] = useState('')
const [workspaceDescription, setWorkspaceDescription] = useState('')
const [createWorkspaceError, setCreateWorkspaceError] = useState('')
const [creatingWorkspace, setCreatingWorkspace] = useState(false)

const [editingWorkspaceId, setEditingWorkspaceId] = useState(null)
const [editWorkspaceName, setEditWorkspaceName] = useState('')
const [editWorkspaceDescription, setEditWorkspaceDescription] = useState('')
const [workspaceActionError, setWorkspaceActionError] = useState('')

  const handleLoginSuccess = () => {
    setIsAuthenticated(true)
  }
  const handleLogout = () => {
  sessionStorage.removeItem('access_token')
  setCurrentUser(null)
  setIsAuthenticated(false)
  setAuthPage('login')
}
  const loadUserProfile = async () => {
  const token = sessionStorage.getItem('access_token')

  if (!token) return

  try {
    const user = await getCurrentUser(token)
    setCurrentUser(user)
  } catch (error) {
    console.error('Profile loading failed:', error)
    sessionStorage.removeItem('access_token')
    setIsAuthenticated(false)
  }
}
const loadWorkspaces = async () => {
  const token = sessionStorage.getItem('access_token')

  if (!token) return

  setWorkspaceLoading(true)
  setWorkspaceError('')

  try {
    const data = await getWorkspaces(token)
    setWorkspaces(data)
    await loadDocumentStats(data)
    await loadMemberStats(data)
  } catch (error) {
    console.error('Workspace loading failed:', error)
    setWorkspaceError(error.message)
  } finally {
    setWorkspaceLoading(false)
  }
}
const loadDocumentStats = async (workspaceList) => {
  const token = sessionStorage.getItem('access_token')

  if (!token || workspaceList.length === 0) {
    setTotalDocuments(0)
    return
  }

  try {
    const documentLists = await Promise.all(
      workspaceList.map((workspace) =>
        getWorkspaceDocuments(workspace.id, token)
      )
    )

    const total = documentLists.reduce(
      (sum, list) => sum + list.length,
      0
    )

    setTotalDocuments(total)
  } catch (error) {
    console.error('Document statistics loading failed:', error)
  }
}

const loadMemberStats = async (workspaceList) => {
  const token = sessionStorage.getItem('access_token')

  if (!token || workspaceList.length === 0) {
    setTotalMembers(0)
    return
  }

  try {
    const memberLists = await Promise.all(
      workspaceList.map((workspace) =>
        getWorkspaceMembers(workspace.id, token)
      )
    )

    const total = memberLists.reduce(
      (sum, members) => sum + members.length,
      0
    )

    setTotalMembers(total)
  } catch (error) {
    console.error('Member statistics loading failed:', error)
  }
}

const loadDocuments = async (workspaceId) => {
  const token = sessionStorage.getItem('access_token')

  if (!token) return

  setSelectedWorkspaceId(workspaceId)
  setSelectedWorkspaceRole('')
  setDocumentLoading(true)
  setDocumentError('')
  setDocuments([])

  try {
    const [data, roleData] = await Promise.all([
      getWorkspaceDocuments(workspaceId, token),
      getMyWorkspaceRole(workspaceId, token)
    ])

    setDocuments(data)
    setSelectedWorkspaceRole(roleData.role)
  } catch (error) {
    console.error('Document loading failed:', error)
    setDocumentError(error.message)
  } finally {
    setDocumentLoading(false)
  }
}

const loadMembers = async (workspaceId) => {
  const token = sessionStorage.getItem('access_token')

  if (!token || !workspaceId) return

  setSelectedMemberWorkspaceId(workspaceId)
  setMemberLoading(true)
  setMemberError('')
  setMembers([])

  try {
    const data = await getWorkspaceMembers(workspaceId, token)
    setMembers(data)
  } catch (error) {
    console.error('Member loading failed:', error)
    setMemberError(error.message)
  } finally {
    setMemberLoading(false)
  }
}

const handleAddMember = async (event) => {
  event.preventDefault()

  const token = sessionStorage.getItem('access_token')

  try {
    await addWorkspaceMember(
      selectedMemberWorkspaceId,
      newMemberUserId,
      newMemberRole,
      token
    )

    setNewMemberUserId('')
    setNewMemberRole('viewer')

    await loadMembers(selectedMemberWorkspaceId)
    await loadMemberStats(workspaces)
  } catch (error) {
    setMemberError(error.message)
  }
}

const handleUpdateMemberRole = async (userId, role) => {
  const token = sessionStorage.getItem('access_token')

  try {
    await updateWorkspaceMember(
      selectedMemberWorkspaceId,
      userId,
      role,
      token
    )

    await loadMembers(selectedMemberWorkspaceId)
  } catch (error) {
    setMemberError(error.message)
  }
}

const handleRemoveMember = async (userId) => {
  const confirmed = window.confirm(
    'Are you sure you want to remove this member?'
  )

  if (!confirmed) return

  const token = sessionStorage.getItem('access_token')

  try {
    await removeWorkspaceMember(
      selectedMemberWorkspaceId,
      userId,
      token
    )

    await loadMembers(selectedMemberWorkspaceId)
    await loadMemberStats(workspaces)
  } catch (error) {
    setMemberError(error.message)
  }
}

const handleDocumentUpload = async (event) => {
  event.preventDefault()

  if (!selectedFile || !selectedWorkspaceId) {
    setUploadError('Please select a file and workspace.')
    return
  }

  const token = sessionStorage.getItem('access_token')

  setUploadingDocument(true)
  setUploadError('')
  setUploadSuccess('')

  try {
    await uploadDocument(selectedWorkspaceId, selectedFile, token)

    setUploadSuccess('Document uploaded successfully!')
    setSelectedFile(null)

    await loadDocuments(selectedWorkspaceId)
  } catch (error) {
    setUploadError(error.message)
  } finally {
    setUploadingDocument(false)
  }
}

const handleDocumentDownload = async (file) => {
  const token = sessionStorage.getItem('access_token')

  try {
    const blob = await downloadDocument(file.id, token)

    const url = window.URL.createObjectURL(blob)
    const link = window.document.createElement('a')

    link.href = url
    link.download = file.original_filename

    window.document.body.appendChild(link)
    link.click()
    window.document.body.removeChild(link)

    window.URL.revokeObjectURL(url)
    setDocumentError('')
  } catch (error) {
    console.error('Document download failed:', error)
    setDocumentError(error.message)
  }
}

const handleDocumentDelete = async (file) => {
  const confirmed = window.confirm(
    `Are you sure you want to delete "${file.original_filename}"?`
  )

  if (!confirmed) return

  const token = sessionStorage.getItem('access_token')

  try {
    await deleteDocument(file.id, token)

    setDocumentError('')
    await loadDocuments(selectedWorkspaceId)
  } catch (error) {
    setDocumentError(error.message)
  }
}

const handleCreateWorkspace = async (event) => {
  event.preventDefault()

  const token = sessionStorage.getItem('access_token')

  if (!token) return

  setCreatingWorkspace(true)
  setCreateWorkspaceError('')

  try {
    await createWorkspace(
      {
        name: workspaceName,
        description: workspaceDescription || null
      },
      token
    )

    setWorkspaceName('')
    setWorkspaceDescription('')
    setShowWorkspaceForm(false)

    await loadWorkspaces()
  } catch (error) {
    setCreateWorkspaceError(error.message)
  } finally {
    setCreatingWorkspace(false)
  }
}
const handleUpdateWorkspace = async (event) => {
  event.preventDefault()

  const token = sessionStorage.getItem('access_token')

  if (!token || !editingWorkspaceId) return

  setWorkspaceActionError('')

  try {
    await updateWorkspace(
      editingWorkspaceId,
      {
        name: editWorkspaceName,
        description: editWorkspaceDescription || null
      },
      token
    )

    setEditingWorkspaceId(null)
    setEditWorkspaceName('')
    setEditWorkspaceDescription('')

    await loadWorkspaces()
  } catch (error) {
    setWorkspaceActionError(error.message)
  }
}

const handleDeleteWorkspace = async (workspaceId) => {
  const confirmed = window.confirm(
    'Are you sure you want to delete this workspace? All associated documents and memberships will also be deleted.'
  )

  if (!confirmed) return

  const token = sessionStorage.getItem('access_token')

  if (!token) return

  setWorkspaceActionError('')

  try {
    await deleteWorkspace(workspaceId, token)

    if (editingWorkspaceId === workspaceId) {
      setEditingWorkspaceId(null)
    }

    await loadWorkspaces()
  } catch (error) {
    setWorkspaceActionError(error.message)
  }
}

useEffect(() => {
  if (isAuthenticated) {
    loadUserProfile()
  }
}, [isAuthenticated])
useEffect(() => {
  if (isAuthenticated) loadWorkspaces()
}, [isAuthenticated])
    const [apiStatus, setApiStatus] = useState('Checking...')

  useEffect(() => {
    const verifyAPI = async () => {
      const result = await checkAPIConnection()

      setApiStatus(result ? 'Connected' : 'Disconnected')
    }

    verifyAPI()
  }, [])
    if (!isAuthenticated) {
    return authPage === 'login' ? (
      <Login
        onLoginSuccess={handleLoginSuccess}
        onShowRegister={() => setAuthPage('register')}
      />
    ) : (
      <Register
        onShowLogin={() => setAuthPage('login')}
      />
    )
  }
  return (
    <div className="app-container">

      {/* Sidebar */}
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-icon">S</div>
          <h2>SecureDevOps</h2>
        </div>

        <nav className="sidebar-nav">
          <p className="nav-heading">MAIN MENU</p>

          <a href="#dashboard" className="nav-link active">
            <span>▦</span> Dashboard
          </a>

          <a href="#workspaces" className="nav-link">
            <span>◫</span> Workspaces
          </a>

          <a href="#documents" className="nav-link">
            <span>▤</span> Documents
          </a>

          <a href="#members" className="nav-link">
            <span>♙</span> Members
          </a>

          <p className="nav-heading security-heading">SECURITY</p>
          <a href="#settings" className="nav-link">
            <span>⚙</span> Settings
          </a>
        </nav>

       <div className="sidebar-footer">
         <div className="user-avatar">U</div>

         <div>
            <strong>{currentUser ? currentUser.username : 'Loading...'}</strong>
            <small>{currentUser ? currentUser.role : 'Loading profile...'}</small>
         </div>

        <button className="logout-button" onClick={handleLogout}>
              Logout
        </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="main-content">

        <header className="topbar">
          <div>
            <h2>Dashboard</h2>
            <p>Welcome to your secure workspace.</p>
          </div>

          <div className="topbar-status">
            <span className="status-dot"></span>
            API Status: {apiStatus}
          </div>
        </header>

        <section className="dashboard-content">

          <div className="welcome-section">
            <div>
              <h1>Welcome to SecureDevOps</h1>
              <p>
                Manage your team, collaborate securely, and protect
                your documents from one place.
              </p>
            </div>

              <button
                className="primary-button"
                onClick={() => {
                setShowWorkspaceForm(true)
                setCreateWorkspaceError('')
               }}
>
                + Create Workspace
              </button>
          </div>
          {showWorkspaceForm && (
  <section className="content-card">
    <div className="section-header">
      <div>
        <h2>Create New Workspace</h2>
        <p>Set up a secure collaboration space.</p>
      </div>

      <button
        className="secondary-button"
        onClick={() => setShowWorkspaceForm(false)}
      >
        Cancel
      </button>
    </div>

    <form onSubmit={handleCreateWorkspace}>
      <div className="form-group">
        <label>Workspace Name</label>
        <input
          type="text"
          value={workspaceName}
          onChange={(e) => setWorkspaceName(e.target.value)}
          placeholder="Enter workspace name"
          minLength={3}
          maxLength={100}
          required
        />
      </div>

      <div className="form-group">
        <label>Description</label>
        <textarea
          value={workspaceDescription}
          onChange={(e) => setWorkspaceDescription(e.target.value)}
          placeholder="Describe your workspace (optional)"
        />
      </div>

      {createWorkspaceError && (
        <p className="error-message">{createWorkspaceError}</p>
      )}

      <button
        type="submit"
        className="primary-button"
        disabled={creatingWorkspace}
      >
        {creatingWorkspace ? 'Creating...' : 'Create Workspace'}
      </button>
    </form>
  </section>
)}

          {/* Statistics */}
          <div className="stats-grid">

            <div className="stat-card">
              <span className="stat-label">Total Workspaces</span>
              <h2>{workspaces.length}</h2>
              <p>Your managed workspaces</p>
            </div>

            <div className="stat-card">
              <span className="stat-label">Total Documents</span>
              <h2>{totalDocuments}</h2>
              <p>Stored documents</p>
            </div>

            <div className="stat-card">
              <span className="stat-label">Team Members</span>
              <h2>{totalMembers}</h2>
              <p>People collaborating</p>
            </div>

            <div className="stat-card security-card">
              <span className="stat-label">Security Status</span>
              <h2>Protected</h2>
              <p>Access control enabled</p>
            </div>

          </div>

          {/* Workspace Section */}
          <section className="content-card" id="workspaces">
            <div className="section-header">
              <div>
                <h2>Your Workspaces</h2>
                <p>Manage your team collaboration spaces.</p>
              </div>

              <button className="secondary-button">
                View All
              </button>
            </div>

            {workspaceLoading ? (
  <div className="empty-state">
    <h3>Loading workspaces...</h3>
  </div>
) : workspaceError ? (
  <div className="empty-state">
    <h3>Failed to load workspaces</h3>
    <p>{workspaceError}</p>
  </div>
) : workspaces.length === 0 ? (
  <div className="empty-state">
    <div className="empty-icon">◫</div>
    <h3>No workspaces yet</h3>
    <p>
      Create your first workspace to start collaborating
      securely with your team.
    </p>
  </div>
) : (
  <div className="workspace-list">
    {workspaces.map((workspace) => (
      <div className="workspace-item" key={workspace.id}>
        <h3>{workspace.name}</h3>
        <p>{workspace.description || 'No description provided.'}</p>
        <small>Workspace ID: {workspace.id}</small>
         <button
           className="primary-button"
           onClick={() => loadDocuments(workspace.id)}
         >
          View Documents
         </button>
        <button
           className="secondary-button"
           onClick={() => {
           setEditingWorkspaceId(workspace.id)
           setEditWorkspaceName(workspace.name)
           setEditWorkspaceDescription(workspace.description || '')
           setWorkspaceActionError('')
            }}
>
           Edit Workspace
        </button>
        <button
           className="delete-button"
           onClick={() => handleDeleteWorkspace(workspace.id)}
        >
            Delete Workspace
        </button>
           
        {editingWorkspaceId === workspace.id && (
      <form onSubmit={handleUpdateWorkspace}>
          <div className="form-group">
          <label>Workspace Name</label>
        <input
        type="text"
        value={editWorkspaceName}
        onChange={(e) => setEditWorkspaceName(e.target.value)}
        minLength={3}
        maxLength={100}
        required
      />
     </div>

    <div className="form-group">
      <label>Description</label>
      <textarea
        value={editWorkspaceDescription}
        onChange={(e) => setEditWorkspaceDescription(e.target.value)}
      />
    </div>

    {workspaceActionError && (
      <p className="error-message">{workspaceActionError}</p>
    )}

    <button type="submit" className="primary-button">
      Save Changes
    </button>

     <button
      type="button"
      className="secondary-button"
      onClick={() => setEditingWorkspaceId(null)}
     >
      Cancel
      </button>
     </form>
      )}
      </div>
    ))}
  </div>
)}
          </section>
          {/* Documents Section */}
<section className="content-card" id="documents">
  <div className="section-header">
    <div>
      <h2>Workspace Documents</h2>
      <p>
        {selectedWorkspaceId
          ? `Documents in Workspace ID: ${selectedWorkspaceId}`
          : 'Select a workspace to view its documents.'}
      </p>
    </div>
  </div>

  {selectedWorkspaceId &&
  ['owner', 'editor'].includes(selectedWorkspaceRole) && (
  <form onSubmit={handleDocumentUpload} className="upload-form">
    <div className="form-group">
      <label htmlFor="document-file">Upload Document</label>
      <input
        id="document-file"
        type="file"
        onChange={(event) => {
          setSelectedFile(event.target.files[0])
          setUploadError('')
          setUploadSuccess('')
        }}
        required
      />
    </div>

    <button
      type="submit"
      className="primary-button"
      disabled={uploadingDocument}
    >
      {uploadingDocument ? 'Uploading...' : 'Upload Document'}
    </button>

    {uploadError && (
      <p className="error-message">{uploadError}</p>
    )}

    {uploadSuccess && (
      <p className="success-message">{uploadSuccess}</p>
    )}
  </form>
)}

  {documentLoading ? (
    <div className="empty-state">
      <h3>Loading documents...</h3>
    </div>
  ) : documentError ? (
    <div className="empty-state">
      <h3>Failed to load documents</h3>
      <p>{documentError}</p>
    </div>
  ) : !selectedWorkspaceId ? (
    <div className="empty-state">
      <h3>No workspace selected</h3>
      <p>Click View Documents on a workspace to continue.</p>
    </div>
  ) : documents.length === 0 ? (
    <div className="empty-state">
      <div className="empty-icon">▤</div>
      <h3>No documents yet</h3>
      <p>This workspace does not contain any documents.</p>
    </div>
  ) : (
    <div className="workspace-list">
      {documents.map((document) => (
  <div className="workspace-item" key={document.id}>
    <h3>{document.original_filename}</h3>
    <p>File type: {document.content_type}</p>
    <small>Document ID: {document.id}</small>

    <button
      className="primary-button"
      onClick={() => handleDocumentDownload(document)}
    >
      Download
    </button>

    {['owner', 'editor'].includes(selectedWorkspaceRole) && (
  <button
    className="delete-button"
    onClick={() => handleDocumentDelete(document)}
  >
    Delete
  </button>
)}
  </div>
))}
    </div>
  )}
</section>

{/* Members Section */}
<section className="content-card" id="members">
  <div className="section-header">
    <div>
      <h2>Workspace Members</h2>
      <p>Manage members and their workspace permissions.</p>
    </div>
  </div>

  <div className="form-group">
    <label htmlFor="member-workspace">Select Workspace</label>
    <select
      id="member-workspace"
      value={selectedMemberWorkspaceId}
      onChange={(event) => loadMembers(event.target.value)}
    >
      <option value="">Select a workspace</option>
      {workspaces.map((workspace) => (
        <option key={workspace.id} value={workspace.id}>
          {workspace.name}
        </option>
      ))}
    </select>
  </div>
  {memberLoading ? (
  <div className="empty-state">
    <h3>Loading members...</h3>
  </div>
) : memberError ? (
  <div className="empty-state">
    <h3>Failed to load members</h3>
    <p>{memberError}</p>
  </div>
) : !selectedMemberWorkspaceId ? (
  <div className="empty-state">
    <h3>No workspace selected</h3>
    <p>Select a workspace to manage its members.</p>
  </div>
) : members.length === 0 ? (
  <div className="empty-state">
    <h3>No members yet</h3>
    <p>This workspace does not have any additional members.</p>
  </div>
) : (
  <div className="workspace-list">
    {members.map((member) => (
      <div className="workspace-item" key={member.id}>
        <h3>User ID: {member.user_id}</h3>
        <p>Current Role: {member.role}</p>
        <div className="form-group">
  <label>Change Role</label>
  <select
    value={member.role}
    onChange={(event) =>
      handleUpdateMemberRole(member.user_id, event.target.value)
    }
  >
    <option value="viewer">Viewer</option>
    <option value="editor">Editor</option>
  </select>
</div>

<button
  className="delete-button"
  onClick={() => handleRemoveMember(member.user_id)}
>
  Remove Member
</button>
      </div>
    ))}
  </div>
)}
{selectedMemberWorkspaceId && (
  <form onSubmit={handleAddMember} className="upload-form">
    <h3>Add Workspace Member</h3>

    <div className="form-group">
      <label htmlFor="new-member-id">User ID</label>
      <input
        id="new-member-id"
        type="number"
        min="1"
        value={newMemberUserId}
        onChange={(event) => setNewMemberUserId(event.target.value)}
        placeholder="Enter registered user ID"
        required
      />
    </div>

    <div className="form-group">
      <label htmlFor="new-member-role">Member Role</label>
      <select
        id="new-member-role"
        value={newMemberRole}
        onChange={(event) => setNewMemberRole(event.target.value)}
      >
        <option value="viewer">Viewer</option>
        <option value="editor">Editor</option>
      </select>
    </div>

    <button type="submit" className="primary-button">
      Add Member
    </button>
  </form>
)}
</section>
  </section>

        <footer className="app-footer">
          SecureDevOps · Secure Application Development & Monitoring
        </footer>

      </main>
    </div>
  )
}

export default App