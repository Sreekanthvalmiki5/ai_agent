import api from './client'

export const listCompanies = (userId) => api.get(`/api/companies/${userId}`)
export const addCompany    = (data)   => api.post('/api/companies/', data)
export const deleteCompany = (id)     => api.delete(`/api/companies/${id}`)