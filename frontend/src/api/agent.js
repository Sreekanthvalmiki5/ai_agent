import api from './client'

export const startAgent = (userId) => api.post(`/api/agent/start/${userId}`)
export const getJobs    = (userId, status) =>
  api.get(`/api/agent/jobs/${userId}`, { params: { status } })