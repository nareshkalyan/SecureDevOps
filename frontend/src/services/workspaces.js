
import API_BASE_URL from './api'

// Get all workspaces owned by the logged-in user
export const getWorkspaces = async (token) => {
  const response = await fetch(`${API_BASE_URL}/workspaces/`, {
    headers: {
      Authorization: `Bearer ${token}`
    }
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Failed to fetch workspaces')
  }

  return data
}

// Create a new workspace
export const createWorkspace = async (workspaceData, token) => {
  const response = await fetch(`${API_BASE_URL}/workspaces/`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`
    },
    body: JSON.stringify(workspaceData)
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Failed to create workspace')
  }

  return data
}

// Update an existing workspace
export const updateWorkspace = async (workspaceId, workspaceData, token) => {
  const response = await fetch(`${API_BASE_URL}/workspaces/${workspaceId}`, {
    method: 'PUT',
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${token}`
    },
    body: JSON.stringify(workspaceData)
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Failed to update workspace')
  }

  return data
}

// Delete a workspace
export const deleteWorkspace = async (workspaceId, token) => {
  const response = await fetch(`${API_BASE_URL}/workspaces/${workspaceId}`, {
    method: 'DELETE',
    headers: {
      Authorization: `Bearer ${token}`
    }
  })

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Failed to delete workspace')
  }

  return data
}
