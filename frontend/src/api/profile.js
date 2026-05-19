import api from './client'

export const setupProfile = (formData) =>
  api.post('/api/profile/setup', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })

export const getProfile = (userId) =>
  api.get(`/api/profile/${userId}`)