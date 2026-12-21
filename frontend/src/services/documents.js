import API_BASE_URL from './api'

// Get documents belonging to a workspace
export const getWorkspaceDocuments = async (workspaceId, token) => {
  const response = await fetch(
    `${API_BASE_URL}/documents/workspace/${workspaceId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`
      }
    }
  )

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Failed to fetch documents')
  }

  return data
}

// Upload a document to a workspace
export const uploadDocument = async (workspaceId, file, token) => {
  const formData = new FormData()
  formData.append('file', file)

  const response = await fetch(
    `${API_BASE_URL}/documents/upload/${workspaceId}`,
    {
      method: 'POST',
      headers: {
        Authorization: `Bearer ${token}`
      },
      body: formData
    }
  )

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Failed to upload document')
  }

  return data
}

// Download a document
export const downloadDocument = async (documentId, token) => {
  const response = await fetch(
    `${API_BASE_URL}/documents/download/${documentId}`,
    {
      headers: {
        Authorization: `Bearer ${token}`
      }
    }
  )

  if (!response.ok) {
    const data = await response.json()
    throw new Error(data.detail || 'Failed to download document')
  }

  const blob = await response.blob()

  return blob
}

// Delete a document
export const deleteDocument = async (documentId, token) => {
  const response = await fetch(
    `${API_BASE_URL}/documents/${documentId}`,
    {
      method: 'DELETE',
      headers: {
        Authorization: `Bearer ${token}`
      }
    }
  )

  const data = await response.json()

  if (!response.ok) {
    throw new Error(data.detail || 'Failed to delete document')
  }

  return data
}