import API_BASE_URL from './api'

// Get members of a workspace
export const getWorkspaceMembers = async (workspaceId, token) => {
  const response = await fetch(
    `${API_BASE_URL}/workspaces/${workspaceId}/members`,
    {
      headers: {
        Authorization: `Bearer ${token}`
      }
    }
  )

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Failed to fetch workspace members')
  }

  return data
}

// Add a member to a workspace
export const addWorkspaceMember = async (workspaceId, userId, role, token) => {
  const response = await fetch(
    `${API_BASE_URL}/workspaces/${workspaceId}/members`,
    {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`
      },
      body: JSON.stringify({
        user_id: Number(userId),
        role
      })
    }
  )

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Failed to add workspace member')
  }

  return data
}

// Update a workspace member's role
export const updateWorkspaceMember = async (
  workspaceId,
  userId,
  role,
  token
) => {
  const response = await fetch(
    `${API_BASE_URL}/workspaces/${workspaceId}/members/${userId}`,
    {
      method: 'PATCH',
      headers: {
        'Content-Type': 'application/json',
        Authorization: `Bearer ${token}`
      },
      body: JSON.stringify({ role })
    }
  )

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Failed to update member role')
  }

  return data
}

// Remove a member from a workspace
export const removeWorkspaceMember = async (
  workspaceId,
  userId,
  token
) => {
  const response = await fetch(
    `${API_BASE_URL}/workspaces/${workspaceId}/members/${userId}`,
    {
      method: 'DELETE',
      headers: {
        Authorization: `Bearer ${token}`
      }
    }
  )

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Failed to remove workspace member')
  }

  return data
}

// Get the current user's role in a workspace
export const getMyWorkspaceRole = async (workspaceId, token) => {
  const response = await fetch(
    `${API_BASE_URL}/workspaces/${workspaceId}/my-role`,
    {
      headers: {
        Authorization: `Bearer ${token}`
      }
    }
  )

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Failed to fetch workspace role')
  }

  return data
}