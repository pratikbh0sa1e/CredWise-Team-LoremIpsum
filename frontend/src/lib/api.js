import axios from 'axios'

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor for auth tokens (when implemented)
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('authToken')
    if (token) {
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => {
    return Promise.reject(error)
  }
)

// Response interceptor for error handling
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('authToken')
      window.location.href = '/login'
    }
    return Promise.reject(error)
  }
)

// API endpoints
export const apiEndpoints = {
  // Health check
  health: () => api.get('/'),
  
  // User Profile
  createProfile: (data) => api.post('/user/profile', data),
  getProfile: (id) => api.get(`/user/profile/${id}`),
  getAllProfiles: () => api.get('/user/profiles'),
  updateProfile: (id, data) => api.put(`/user/profile/${id}`, data),
  
  // EMI Calculator
  calculateEMI: (data) => api.post('/emi/calculate', data),
  
  // Loan Eligibility
  checkEligibility: (data) => api.post('/loan/eligibility', data),
  
  // What-If Simulator
  simulateWhatIf: (data) => api.post('/simulate/whatif', data),
  
  // Credit Score
  getCreditScore: (userId) => api.get(`/credit/score/${userId}`),
  
  // Loan Comparison
  compareLoan: (data) => api.post('/loan/compare', data),
}

export default api