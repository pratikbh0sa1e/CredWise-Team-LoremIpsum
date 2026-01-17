import axios from 'axios'

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api'

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Request interceptor for auth tokens
api.interceptors.request.use(
  (config) => {
    const token = localStorage.getItem('credwise_token')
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
      localStorage.removeItem('credwise_token')
      window.location.href = '/auth'
    }
    return Promise.reject(error)
  }
)

// API endpoints
export const apiEndpoints = {
  // Health check
  health: () => api.get('/'),
  
  // Authentication
  login: (data) => api.post('/auth/login', data),
  signup: (data) => api.post('/auth/signup', data),
  getCurrentUser: () => api.get('/auth/me'),
  logout: () => api.post('/auth/logout'),
  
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
  
  // AI Endpoints
  aiCreditAnalysis: (data) => api.post('/ai/credit-analysis', data),
  aiPersonalizedRecommendations: (data) => api.post('/ai/personalized-recommendations', data),
  aiFraudDetection: (data) => api.post('/ai/fraud-detection', data),
  aiMarketIntelligence: () => api.get('/ai/market-intelligence'),
  aiLoanProductRecommendations: (data) => api.post('/ai/loan-product-recommendations', data),
  aiMarketOpportunityAnalysis: (data) => api.post('/ai/market-opportunity-analysis', data),
}

export { api }
export default api