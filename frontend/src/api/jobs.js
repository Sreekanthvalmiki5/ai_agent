import api from './client'

export const listJobs    = (userId, params = {}) =>
  api.get(`/api/jobs/${userId}`, { params })

export const getJob      = (userId, jobId) =>
  api.get(`/api/jobs/${userId}/${jobId}`)

export const getStats    = (userId) =>
  api.get(`/api/jobs/${userId}/stats/summary`)

export const updateStatus = (userId, jobId, status, note) =>
  api.patch(`/api/jobs/${userId}/${jobId}/status`, { status, note })

export const deleteJob   = (userId, jobId) =>
  api.delete(`/api/jobs/${userId}/${jobId}`)

export const retryJob    = (userId, jobId) =>
  api.post(`/api/jobs/${userId}/${jobId}/retry`)