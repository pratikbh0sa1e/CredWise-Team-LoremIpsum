import React, { useState, useEffect } from 'react';
import { Sparkles, RefreshCw, ChevronDown, ChevronUp, X, Building2, Bot, Filter, CheckCircle, AlertCircle, Clock, Star, Zap, ArrowRight, Info, ExternalLink } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { useAuth } from '../../contexts/AuthContext';
import toast from 'react-hot-toast';
import { loanRecommendationsApi } from './api';
import RecommendationCard from './components/RecommendationCard';
import BehavioralInsights from './components/BehavioralInsights';
import QuestionnaireForm from './components/QuestionnaireForm';
import axios from 'axios';

/**
 * AI Loan Recommendations Page
 * 
 * Feature: AI Loan Recommendations (F014) + Real Loan Browser (merged)
 * API: /api/v2/loan-recommendations + /api/loans/browse + /api/loans/ai-analysis
 */

// Helper function to clean JSON artifacts from AI analysis summary
const cleanAnalysisSummary = (text) => {
  if (!text) return '';
  let clean = text;
  // Remove markdown code fences
  clean = clean.replace(/```json\s*/gi, '');
  clean = clean.replace(/```\s*/g, '');
  // Remove JSON opening/closing braces at start/end
  clean = clean.replace(/^\s*\{\s*/, '');
  clean = clean.replace(/\s*\}\s*$/, '');
  // Remove JSON field names like "analysis_summary": 
  clean = clean.replace(/"[a-z_]+"\s*:\s*/gi, '');
  // Remove leading/trailing quotes
  clean = clean.replace(/^["']|["']$/g, '');
  // Clean up double spaces and trim
  clean = clean.replace(/\s+/g, ' ').trim();
  return clean;
};

const formatCurrency = (amount) => {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0
  }).format(amount);
};

const getEligibilityColor = (level) => {
  switch (level) {
    case 'high': return 'text-emerald-700 bg-emerald-50 border-emerald-200';
    case 'medium': return 'text-blue-700 bg-blue-50 border-blue-200';
    case 'low': return 'text-amber-700 bg-amber-50 border-amber-200';
    case 'very_low': return 'text-red-700 bg-red-50 border-red-200';
    default: return 'text-stone-700 bg-stone-50 border-stone-200';
  }
};

const getTimingLabel = (timing) => {
  switch (timing) {
    case 'apply_now': return { text: 'Apply Now', color: 'text-emerald-600', icon: <CheckCircle className="w-3.5 h-3.5" /> };
    case 'wait_3_months': return { text: 'Wait 3 Months', color: 'text-amber-600', icon: <Clock className="w-3.5 h-3.5" /> };
    case 'wait_6_months': return { text: 'Wait 6 Months', color: 'text-orange-600', icon: <AlertCircle className="w-3.5 h-3.5" /> };
    default: return { text: timing?.replace(/_/g, ' ') || 'N/A', color: 'text-stone-600', icon: <Info className="w-3.5 h-3.5" /> };
  }
};

export default function LoanRecommendationsPage() {
  const { user, isAuthenticated, loading: authLoading } = useAuth();
  const [loading, setLoading] = useState(false);
  const [recommendations, setRecommendations] = useState([]);
  const [behavioralProfile, setBehavioralProfile] = useState(null);
  const [analysisSummary, setAnalysisSummary] = useState('');
  const [showQuestionnaire, setShowQuestionnaire] = useState(false);
  const [apiAvailable, setApiAvailable] = useState(true);
  const [selectedExplanation, setSelectedExplanation] = useState(null);
  const [cachedAt, setCachedAt] = useState(null);

  // Real Loan Browser state
  const [realLoans, setRealLoans] = useState([]);
  const [realLoansLoading, setRealLoansLoading] = useState(false);
  const [aiAnalyses, setAiAnalyses] = useState([]);
  const [aiRecommendation, setAiRecommendation] = useState(null);
  const [userProfile, setUserProfile] = useState(null);
  const [selectedLoanType, setSelectedLoanType] = useState('all');
  const [selectedBank, setSelectedBank] = useState('all');
  const [aiAnalysisRun, setAiAnalysisRun] = useState(false);

  // Cache configuration
  const CACHE_KEY = `ai_recommendations_${user?.id || 'guest'}`;
  const CACHE_EXPIRY_MS = 10 * 60 * 1000; // 10 minutes

  // Check API health on mount
  useEffect(() => {
    checkApiHealth();
  }, []);

  // Load user profile and real loans
  useEffect(() => {
    if (!authLoading && isAuthenticated) {
      loadUserProfile();
      loadRealLoans();
    }
  }, [authLoading, isAuthenticated]);

  const loadUserProfile = async () => {
    try {
      const apiUrl = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';
      const token = localStorage.getItem('credwise_token');
      
      const response = await axios.get(`${apiUrl}/user/profiles`, {
        headers: { Authorization: `Bearer ${token}` }
      });
      
      if (response.data && response.data.length > 0) {
        const profile = response.data[0];
        setUserProfile({
          monthly_income: profile.monthly_income || 50000,
          monthly_expenses: profile.monthly_expenses || 25000,
          existing_emis: profile.existing_emis || 0,
          age: profile.age || 30,
          credit_score: profile.credit_score || 650,
          employment_type: profile.employment_type || 'salaried',
          isFromDatabase: true
        });
      } else {
        setUserProfile({
          monthly_income: 50000,
          monthly_expenses: 25000,
          existing_emis: 0,
          age: 30,
          credit_score: 650,
          employment_type: 'salaried',
          isFromDatabase: false
        });
      }
    } catch (error) {
      console.error('Error loading user profile:', error);
      setUserProfile({
        monthly_income: 50000,
        monthly_expenses: 25000,
        existing_emis: 0,
        age: 30,
        credit_score: 650,
        employment_type: 'salaried',
        isFromDatabase: false
      });
    }
  };

  const loadRealLoans = async () => {
    setRealLoansLoading(true);
    try {
      const apiUrl = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';
      const token = localStorage.getItem('credwise_token');
      
      const response = await axios.get(`${apiUrl}/loans/browse`, {
        headers: { Authorization: `Bearer ${token}` }
      });

      if (response.data.success) {
        setRealLoans(response.data.loans || []);
      }
    } catch (error) {
      console.error('Error loading loans:', error);
    } finally {
      setRealLoansLoading(false);
    }
  };

  const runAIAnalysis = async () => {
    if (!userProfile) {
      toast.error('User profile not loaded. Please wait...');
      return;
    }

    setRealLoansLoading(true);
    try {
      const apiUrl = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';
      const token = localStorage.getItem('credwise_token');
      
      const response = await axios.post(
        `${apiUrl}/loans/ai-analysis`,
        { user_profile: userProfile },
        { headers: { Authorization: `Bearer ${token}` } }
      );

      if (response.data.success) {
        setAiAnalyses(response.data.analyses);
        setAiRecommendation(response.data.recommendation);
        setAiAnalysisRun(true);
        toast.success('AI analysis completed!');
      } else {
        toast.error(response.data.error || 'AI analysis failed');
      }
    } catch (error) {
      console.error('Error running AI analysis:', error);
      toast.error('AI analysis failed. Please try again.');
    } finally {
      setRealLoansLoading(false);
    }
  };

  const checkApiHealth = async () => {
    try {
      const health = await loanRecommendationsApi.healthCheck();
      setApiAvailable(health.status === 'healthy');
      if (health.status === 'healthy') {
        loadRecommendations();
      }
    } catch (error) {
      console.warn('v2 API not available:', error);
      setApiAvailable(false);
    }
  };

  // Try to load from cache first, then fetch if needed
  const loadRecommendations = async () => {
    try {
      const cached = sessionStorage.getItem(CACHE_KEY);
      if (cached) {
        const cacheData = JSON.parse(cached);
        const now = Date.now();
        
        if (cacheData.timestamp && (now - cacheData.timestamp) < CACHE_EXPIRY_MS) {
          setRecommendations(cacheData.recommendations || []);
          setBehavioralProfile(cacheData.behavioralProfile);
          setAnalysisSummary(cacheData.analysisSummary || '');
          setCachedAt(new Date(cacheData.timestamp));
          return;
        }
      }
    } catch (e) {
      console.warn('Error reading cache:', e);
    }

    await fetchRecommendations();
  };

  const fetchRecommendations = async (forceRefresh = false) => {
    setLoading(true);
    try {
      const result = await loanRecommendationsApi.getRecommendations(5, true);
      if (result.success) {
        const recs = result.data.recommendations || [];
        const profile = result.data.behavioral_profile;
        const rawSummary = result.data.analysis_summary || '';
        const cleanSummary = cleanAnalysisSummary(rawSummary);

        setRecommendations(recs);
        setBehavioralProfile(profile);
        setAnalysisSummary(cleanSummary);
        setCachedAt(new Date());

        try {
          const cacheData = {
            recommendations: recs,
            behavioralProfile: profile,
            analysisSummary: cleanSummary,
            timestamp: Date.now()
          };
          sessionStorage.setItem(CACHE_KEY, JSON.stringify(cacheData));
        } catch (e) {
          console.warn('Error saving to cache:', e);
        }

        if (forceRefresh) {
          toast.success('Recommendations refreshed!');
        }
      }
    } catch (error) {
      console.error('Error fetching recommendations:', error);
      toast.error('Failed to fetch recommendations');
    } finally {
      setLoading(false);
    }
  };

  const handleRefresh = () => {
    sessionStorage.removeItem(CACHE_KEY);
    fetchRecommendations(true);
    loadRealLoans();
  };

  const handleQuestionnaireSubmit = async (questionnaire) => {
    setLoading(true);
    try {
      const result = await loanRecommendationsApi.analyzeWithQuestionnaire({
        questionnaire,
        include_reasoning: true,
        limit: 5
      });
      
      if (result.success) {
        const recs = result.data.recommendations || [];
        const profile = result.data.behavioral_profile;
        const cleanSummary = cleanAnalysisSummary(result.data.analysis_summary || '');
        
        setRecommendations(recs);
        setBehavioralProfile(profile);
        setAnalysisSummary(cleanSummary);
        setShowQuestionnaire(false);
        setCachedAt(new Date());
        
        try {
          const cacheData = {
            recommendations: recs,
            behavioralProfile: profile,
            analysisSummary: cleanSummary,
            timestamp: Date.now()
          };
          sessionStorage.setItem(CACHE_KEY, JSON.stringify(cacheData));
        } catch (e) {
          console.warn('Error saving to cache:', e);
        }
        
        toast.success('Personalized recommendations generated!');
      }
    } catch (error) {
      console.error('Error analyzing:', error);
      toast.error('Failed to analyze preferences');
    } finally {
      setLoading(false);
    }
  };

  const handleExplain = async (recommendationId) => {
    try {
      const result = await loanRecommendationsApi.explainRecommendation(recommendationId, 'full');
      if (result.success) {
        setSelectedExplanation(result.data);
      }
    } catch (error) {
      console.error('Error getting explanation:', error);
      toast.error('Failed to get explanation');
    }
  };

  // Filter real loans
  const filteredLoans = realLoans.filter(loan => {
    const typeMatch = selectedLoanType === 'all' || loan.loan_type === selectedLoanType;
    const bankMatch = selectedBank === 'all' || loan.bank_name === selectedBank;
    return typeMatch && bankMatch;
  });

  const uniqueBanks = [...new Set(realLoans.map(loan => loan.bank_name))];
  const uniqueLoanTypes = [...new Set(realLoans.map(loan => loan.loan_type))];

  // Find AI analysis for a specific loan
  const getAnalysisForLoan = (loan) => {
    if (!aiAnalyses || aiAnalyses.length === 0) return null;
    return aiAnalyses.find(a => 
      a.bank_name === loan.bank_name && a.loan_type === loan.loan_type
    ) || aiAnalyses.find(a => 
      a.product_name === loan.product_name
    );
  };

  if (!apiAvailable && realLoans.length === 0) {
    return (
      <div className="min-h-screen bg-stone-50 py-8 px-4 sm:px-6 lg:px-8">
        <div className="max-w-4xl mx-auto">
          <div className="bg-amber-50 border border-amber-200 rounded-2xl p-8 text-center shadow-sm">
            <div className="w-16 h-16 bg-amber-100 rounded-full flex items-center justify-center mx-auto mb-4">
              <Sparkles className="w-8 h-8 text-amber-600" />
            </div>
            <h2 className="text-xl font-semibold text-amber-800 mb-2">
              AI Recommendations Coming Soon
            </h2>
            <p className="text-sm text-amber-600">
              This feature is currently being deployed. Please check back later.
            </p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-stone-50 py-8 px-4 sm:px-6 lg:px-8">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-8">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center gap-3">
              <div className="p-2 bg-gradient-to-br from-teal-500 to-teal-600 rounded-xl shadow-sm">
                <Sparkles className="w-6 h-6 text-white" />
              </div>
              <h1 className="text-2xl sm:text-3xl font-bold text-stone-900">
                AI Loan Recommendations
              </h1>
            </div>
            <button
              onClick={handleRefresh}
              disabled={loading || realLoansLoading}
              className="flex items-center gap-2 px-4 py-2 bg-white border border-stone-200 rounded-xl text-stone-700 hover:bg-stone-50 hover:border-stone-300 transition-all shadow-sm disabled:opacity-50 disabled:cursor-not-allowed"
              title="Refresh recommendations"
            >
              <RefreshCw className={`w-4 h-4 ${(loading || realLoansLoading) ? 'animate-spin' : ''}`} />
              <span className="hidden sm:inline text-sm font-medium">Refresh</span>
            </button>
          </div>
          <div className="flex items-center justify-between ml-14">
            <p className="text-stone-600">
              Personalized loan suggestions powered by AI — featuring real bank products
            </p>
            {cachedAt && !loading && (
              <span className="text-xs text-stone-400 hidden sm:block">
                Last updated: {cachedAt.toLocaleTimeString()}
              </span>
            )}
          </div>
        </div>

        {/* Analysis Summary */}
        {analysisSummary && (
          <div className="bg-gradient-to-r from-teal-600 to-teal-500 rounded-2xl p-6 mb-8 text-white shadow-lg">
            <div className="flex items-start gap-3">
              <div className="p-2 bg-white/20 rounded-lg flex-shrink-0">
                <Sparkles className="w-5 h-5" />
              </div>
              <div className="min-w-0 flex-1">
                <h2 className="text-lg font-semibold mb-2">AI Analysis</h2>
                <p className="text-teal-50 text-sm sm:text-base leading-relaxed break-words">
                  {analysisSummary}
                </p>
              </div>
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 lg:gap-8">
          {/* Left Column - Behavioral Profile & Questionnaire */}
          <div className="lg:col-span-1 space-y-6">
            {/* Toggle Questionnaire */}
            <button
              onClick={() => setShowQuestionnaire(!showQuestionnaire)}
              className="w-full py-3.5 px-4 bg-white border border-stone-200 rounded-xl text-stone-700 font-medium hover:bg-stone-50 hover:border-stone-300 transition-all shadow-sm flex items-center justify-center gap-2"
            >
              <Sparkles className="w-4 h-4 text-teal-600" />
              <span>{showQuestionnaire ? 'Hide Preferences' : 'Customize Preferences'}</span>
              {showQuestionnaire ? (
                <ChevronUp className="w-4 h-4 text-stone-400" />
              ) : (
                <ChevronDown className="w-4 h-4 text-stone-400" />
              )}
            </button>

            {/* Questionnaire Form */}
            {showQuestionnaire && (
              <QuestionnaireForm onSubmit={handleQuestionnaireSubmit} loading={loading} />
            )}

            {/* Behavioral Insights */}
            <BehavioralInsights profile={behavioralProfile} />

            {/* User Profile Summary */}
            {userProfile && (
              <div className="bg-white rounded-2xl border border-stone-200 p-5 shadow-sm">
                <div className="flex items-center gap-2 mb-3">
                  <Info className="w-4 h-4 text-teal-600" />
                  <h3 className="text-sm font-semibold text-stone-900">Your Profile</h3>
                </div>
                <div className="space-y-2 text-sm text-stone-600">
                  <div className="flex justify-between">
                    <span>Monthly Income</span>
                    <span className="font-medium text-stone-900">₹{userProfile.monthly_income?.toLocaleString()}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Credit Score</span>
                    <span className="font-medium text-stone-900">{userProfile.credit_score}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Age</span>
                    <span className="font-medium text-stone-900">{userProfile.age}</span>
                  </div>
                  <div className="flex justify-between">
                    <span>Employment</span>
                    <span className="font-medium text-stone-900 capitalize">{userProfile.employment_type}</span>
                  </div>
                </div>
                {!userProfile.isFromDatabase && (
                  <p className="text-xs text-amber-600 mt-3 bg-amber-50 rounded-lg p-2">
                    Using default values — complete your profile for personalized analysis
                  </p>
                )}
              </div>
            )}
          </div>

          {/* Right Column - Recommendations */}
          <div className="lg:col-span-2 space-y-8">
            {/* AI-Powered Recommendations */}
            {apiAvailable && (
              <div>
                <div className="flex justify-between items-center mb-4">
                  <h2 className="text-xl font-semibold text-stone-900">
                    Top Recommendations
                  </h2>
                  <button
                    onClick={fetchRecommendations}
                    disabled={loading}
                    className="flex items-center gap-2 text-sm text-teal-600 hover:text-teal-700 disabled:opacity-50 font-medium transition-colors"
                  >
                    <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
                    {loading ? 'Loading...' : 'Refresh'}
                  </button>
                </div>

                {loading && recommendations.length === 0 ? (
                  <div className="bg-white rounded-2xl border border-stone-200 p-8 text-center shadow-sm">
                    <div className="w-12 h-12 border-4 border-teal-600 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
                    <p className="text-stone-600">Analyzing your profile with AI...</p>
                  </div>
                ) : recommendations.length > 0 ? (
                  <div className="space-y-4">
                    {recommendations.map((rec, idx) => (
                      <RecommendationCard 
                        key={rec.id || idx} 
                        recommendation={rec}
                        onExplain={handleExplain}
                      />
                    ))}
                  </div>
                ) : (
                  <div className="bg-white rounded-2xl border border-stone-200 p-8 text-center shadow-sm">
                    <div className="w-16 h-16 bg-stone-100 rounded-full flex items-center justify-center mx-auto mb-4">
                      <Sparkles className="w-8 h-8 text-stone-400" />
                    </div>
                    <p className="text-stone-600">
                      No recommendations available. Complete the questionnaire to get personalized suggestions.
                    </p>
                  </div>
                )}
              </div>
            )}

            {/* Real Bank Loans Section */}
            <div>
              <div className="flex items-center justify-between mb-4">
                <div className="flex items-center gap-2">
                  <Building2 className="w-5 h-5 text-teal-600" />
                  <h2 className="text-xl font-semibold text-stone-900">
                    Real Bank Loans
                  </h2>
                  <span className="text-sm text-stone-500">({filteredLoans.length})</span>
                </div>
                <button
                  onClick={runAIAnalysis}
                  disabled={realLoansLoading || !userProfile}
                  className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-teal-600 to-teal-500 text-white text-sm font-medium rounded-xl hover:from-teal-700 hover:to-teal-600 transition-all shadow-sm disabled:opacity-50 disabled:cursor-not-allowed"
                >
                  <Bot className="w-4 h-4" />
                  {aiAnalysisRun ? 'Re-analyze' : 'AI Smart Analysis'}
                </button>
              </div>

              {/* Filters */}
              {realLoans.length > 0 && (
                <div className="flex flex-wrap gap-3 p-4 bg-white rounded-xl border border-stone-200 mb-4 shadow-sm">
                  <div className="flex items-center gap-2">
                    <Filter className="w-4 h-4 text-stone-400" />
                    <span className="text-xs font-medium text-stone-500 uppercase tracking-wide">Filters:</span>
                  </div>
                  
                  <select 
                    value={selectedLoanType} 
                    onChange={(e) => setSelectedLoanType(e.target.value)}
                    className="px-3 py-1.5 border border-stone-200 rounded-lg text-sm bg-stone-50 focus:outline-none focus:ring-2 focus:ring-teal-500/20 focus:border-teal-500"
                  >
                    <option value="all">All Loan Types</option>
                    {uniqueLoanTypes.map(type => (
                      <option key={type} value={type}>
                        {type.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
                      </option>
                    ))}
                  </select>

                  <select 
                    value={selectedBank} 
                    onChange={(e) => setSelectedBank(e.target.value)}
                    className="px-3 py-1.5 border border-stone-200 rounded-lg text-sm bg-stone-50 focus:outline-none focus:ring-2 focus:ring-teal-500/20 focus:border-teal-500"
                  >
                    <option value="all">All Banks</option>
                    {uniqueBanks.map(bank => (
                      <option key={bank} value={bank}>{bank}</option>
                    ))}
                  </select>
                </div>
              )}

              {/* AI Recommendation Summary */}
              {aiRecommendation && (
                <div className="bg-gradient-to-r from-indigo-600 to-purple-600 rounded-2xl p-6 mb-6 text-white shadow-lg">
                  <div className="flex items-start gap-3 mb-4">
                    <div className="p-2 bg-white/20 rounded-lg flex-shrink-0">
                      <Bot className="w-5 h-5" />
                    </div>
                    <div className="min-w-0 flex-1">
                      <h3 className="text-lg font-semibold mb-2">AI Smart Recommendation</h3>
                      <p className="text-indigo-100 text-sm leading-relaxed">
                        {aiRecommendation.overall_strategy}
                      </p>
                    </div>
                  </div>
                  
                  {aiRecommendation.key_insights && aiRecommendation.key_insights.length > 0 && (
                    <div className="mt-4 pt-4 border-t border-white/20">
                      <h4 className="text-sm font-medium mb-2 text-indigo-100">Key Insights</h4>
                      <ul className="space-y-1.5">
                        {aiRecommendation.key_insights.slice(0, 3).map((insight, idx) => (
                          <li key={idx} className="flex items-start gap-2 text-sm text-indigo-50">
                            <Zap className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" />
                            <span>{insight}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}

                  {aiRecommendation.next_steps && aiRecommendation.next_steps.length > 0 && (
                    <div className="mt-4 pt-4 border-t border-white/20">
                      <h4 className="text-sm font-medium mb-2 text-indigo-100">Next Steps</h4>
                      <ul className="space-y-1.5">
                        {aiRecommendation.next_steps.slice(0, 3).map((step, idx) => (
                          <li key={idx} className="flex items-start gap-2 text-sm text-indigo-50">
                            <ArrowRight className="w-3.5 h-3.5 mt-0.5 flex-shrink-0" />
                            <span>{step}</span>
                          </li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {/* Loan Cards */}
              {realLoansLoading && realLoans.length === 0 ? (
                <div className="bg-white rounded-2xl border border-stone-200 p-8 text-center shadow-sm">
                  <div className="w-12 h-12 border-4 border-teal-600 border-t-transparent rounded-full animate-spin mx-auto mb-4" />
                  <p className="text-stone-600">Loading real bank loan products...</p>
                </div>
              ) : filteredLoans.length > 0 ? (
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  {filteredLoans.map((loan, index) => {
                    const analysis = getAnalysisForLoan(loan);
                    const timing = analysis ? getTimingLabel(analysis.optimal_timing) : null;
                    
                    return (
                      <div
                        key={`${loan.bank_name}-${loan.loan_type}-${index}`}
                        className="bg-white rounded-2xl border border-stone-200 overflow-hidden hover:shadow-lg hover:border-stone-300 transition-all duration-200"
                      >
                        {/* Card Header */}
                        <div className="p-5">
                          <div className="flex items-start justify-between gap-2 mb-3">
                            <div className="min-w-0 flex-1">
                              <h3 className="text-base font-semibold text-stone-900 truncate">{loan.product_name}</h3>
                              <p className="text-xs text-stone-500 mt-0.5">
                                {loan.loan_type.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
                              </p>
                            </div>
                            <span className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium bg-stone-100 text-stone-700 border border-stone-200 flex-shrink-0">
                              {loan.bank_name}
                            </span>
                          </div>

                          {/* AI Analysis Badge */}
                          {analysis && (
                            <div className="flex flex-wrap items-center gap-2 mb-3">
                              <span className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-semibold border ${getEligibilityColor(analysis.eligibility_level)}`}>
                                <Star className="w-3 h-3" />
                                {(analysis.eligibility_probability * 100).toFixed(0)}% Eligible
                              </span>
                              {timing && (
                                <span className={`inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-stone-50 border border-stone-200 ${timing.color}`}>
                                  {timing.icon}
                                  {timing.text}
                                </span>
                              )}
                              <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs font-medium bg-yellow-50 text-yellow-700 border border-yellow-200">
                                <Star className="w-3 h-3" />
                                {analysis.recommendation_score}/100
                              </span>
                            </div>
                          )}

                          {/* Key Details */}
                          <div className="grid grid-cols-2 gap-2 mb-3">
                            <div className="bg-stone-50 rounded-xl p-2.5">
                              <p className="text-xs text-stone-500 mb-0.5">Interest Rate</p>
                              <p className="text-sm font-semibold text-stone-900">{loan.min_rate}% - {loan.max_rate}%</p>
                            </div>
                            <div className="bg-stone-50 rounded-xl p-2.5">
                              <p className="text-xs text-stone-500 mb-0.5">Loan Amount</p>
                              <p className="text-sm font-semibold text-stone-900">{formatCurrency(loan.min_amount)} - {formatCurrency(loan.max_amount)}</p>
                            </div>
                            <div className="bg-stone-50 rounded-xl p-2.5">
                              <p className="text-xs text-stone-500 mb-0.5">Tenure</p>
                              <p className="text-sm font-semibold text-stone-900">{loan.min_tenure} - {loan.max_tenure} mo</p>
                            </div>
                            <div className="bg-stone-50 rounded-xl p-2.5">
                              <p className="text-xs text-stone-500 mb-0.5">
                                {analysis ? 'Est. Approval' : 'Min Income'}
                              </p>
                              <p className="text-sm font-semibold text-stone-900">
                                {analysis ? formatCurrency(analysis.estimated_approval_amount) : formatCurrency(loan.min_income)}
                              </p>
                            </div>
                          </div>

                          {/* AI Pros/Cons */}
                          {analysis && (
                            <div className="space-y-2 mb-3">
                              {analysis.pros && analysis.pros.length > 0 && (
                                <div>
                                  <p className="text-xs text-stone-500 font-medium mb-1">Pros</p>
                                  <ul className="space-y-1">
                                    {analysis.pros.slice(0, 2).map((pro, idx) => (
                                      <li key={idx} className="flex items-start gap-1.5 text-xs text-stone-600">
                                        <CheckCircle className="w-3 h-3 mt-0.5 text-emerald-500 flex-shrink-0" />
                                        <span>{pro}</span>
                                      </li>
                                    ))}
                                  </ul>
                                </div>
                              )}
                              {analysis.cons && analysis.cons.length > 0 && (
                                <div>
                                  <p className="text-xs text-stone-500 font-medium mb-1">Consider</p>
                                  <ul className="space-y-1">
                                    {analysis.cons.slice(0, 2).map((con, idx) => (
                                      <li key={idx} className="flex items-start gap-1.5 text-xs text-stone-600">
                                        <AlertCircle className="w-3 h-3 mt-0.5 text-amber-500 flex-shrink-0" />
                                        <span>{con}</span>
                                      </li>
                                    ))}
                                  </ul>
                                </div>
                              )}
                            </div>
                          )}

                          {/* Special Features */}
                          {!analysis && loan.special_features && loan.special_features.length > 0 && (
                            <div className="flex flex-wrap gap-1.5 mb-3">
                              {loan.special_features.slice(0, 2).map((feature, idx) => (
                                <span key={idx} className="inline-flex items-center gap-1 text-xs bg-teal-50 text-teal-700 px-2 py-1 rounded-lg border border-teal-100">
                                  <CheckCircle className="w-3 h-3" />
                                  {feature}
                                </span>
                              ))}
                            </div>
                          )}
                        </div>

                        {/* Card Footer */}
                        <div className="px-5 py-3 bg-stone-50 border-t border-stone-100 flex items-center justify-between">
                          {analysis && (
                            <span className="text-xs text-stone-500">
                              Confidence: {(analysis.confidence_score * 100).toFixed(0)}% • 6M: {(analysis.probability_in_6_months * 100).toFixed(0)}%
                            </span>
                          )}
                          {!analysis && <span className="text-xs text-stone-400">Run AI Analysis for personalized insights</span>}
                          <button 
                            className="flex items-center gap-1.5 text-xs text-teal-600 hover:text-teal-700 font-medium transition-colors"
                            onClick={() => window.open(loan.url, '_blank')}
                          >
                            <ExternalLink className="w-3.5 h-3.5" />
                            View Details
                          </button>
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="bg-white rounded-2xl border border-stone-200 p-8 text-center shadow-sm">
                  <Building2 className="w-12 h-12 text-stone-400 mx-auto mb-4" />
                  <h3 className="text-lg font-medium mb-2 text-stone-900">No Loans Found</h3>
                  <p className="text-stone-500 text-sm mb-4">
                    {realLoansLoading ? 'Loading loan products...' : 'Try adjusting your filters or refresh'}
                  </p>
                  {!realLoansLoading && (
                    <button
                      onClick={loadRealLoans}
                      className="inline-flex items-center gap-2 px-4 py-2 bg-teal-600 text-white text-sm font-medium rounded-xl hover:bg-teal-700 transition-colors"
                    >
                      <RefreshCw className="w-4 h-4" />
                      Refresh Loans
                    </button>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Explanation Modal */}
        {selectedExplanation && (
          <div className="fixed inset-0 bg-black/50 backdrop-blur-sm flex items-center justify-center z-50 p-4">
            <div className="bg-white rounded-2xl max-w-2xl w-full max-h-[85vh] overflow-hidden shadow-2xl">
              {/* Modal Header */}
              <div className="flex justify-between items-center p-6 border-b border-stone-200">
                <div className="flex items-center gap-3">
                  <div className="p-2 bg-teal-50 rounded-lg">
                    <Sparkles className="w-5 h-5 text-teal-600" />
                  </div>
                  <h3 className="text-xl font-semibold text-stone-900">
                    Recommendation Analysis
                  </h3>
                </div>
                <button
                  onClick={() => setSelectedExplanation(null)}
                  className="p-2 text-stone-400 hover:text-stone-600 hover:bg-stone-100 rounded-lg transition-colors"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>
              {/* Modal Content */}
              <div className="p-6 overflow-y-auto max-h-[calc(85vh-80px)]">
                <div className="prose prose-stone prose-sm max-w-none prose-table:text-xs prose-th:bg-stone-100 prose-th:px-3 prose-th:py-2 prose-td:px-3 prose-td:py-2 prose-table:border-collapse prose-table:border prose-table:border-stone-200">
                  <ReactMarkdown 
                    remarkPlugins={[remarkGfm]}
                    components={{
                      h1: ({node, ...props}) => <h1 className="text-xl font-bold text-stone-900 mt-4 mb-3" {...props} />,
                      h2: ({node, ...props}) => <h2 className="text-lg font-semibold text-stone-900 mt-4 mb-2 border-b border-stone-200 pb-2" {...props} />,
                      h3: ({node, ...props}) => <h3 className="text-base font-semibold text-stone-800 mt-3 mb-2" {...props} />,
                      p: ({node, ...props}) => <p className="text-stone-700 leading-relaxed mb-3" {...props} />,
                      strong: ({node, ...props}) => <strong className="text-stone-900 font-semibold" {...props} />,
                      table: ({node, ...props}) => (
                        <div className="overflow-x-auto my-4 rounded-lg border border-stone-200">
                          <table className="min-w-full divide-y divide-stone-200 text-sm" {...props} />
                        </div>
                      ),
                      thead: ({node, ...props}) => <thead className="bg-stone-50" {...props} />,
                      th: ({node, ...props}) => <th className="px-3 py-2 text-left text-xs font-semibold text-stone-700 uppercase tracking-wider border-b border-stone-200" {...props} />,
                      td: ({node, ...props}) => <td className="px-3 py-2 text-stone-600 border-b border-stone-100 align-top" {...props} />,
                      tr: ({node, ...props}) => <tr className="hover:bg-stone-50 transition-colors" {...props} />,
                      ul: ({node, ...props}) => <ul className="list-disc list-inside space-y-1 text-stone-700 mb-3" {...props} />,
                      ol: ({node, ...props}) => <ol className="list-decimal list-inside space-y-1 text-stone-700 mb-3" {...props} />,
                      li: ({node, ...props}) => <li className="text-stone-700" {...props} />,
                      hr: ({node, ...props}) => <hr className="my-4 border-stone-200" {...props} />,
                      code: ({node, inline, ...props}) => 
                        inline ? (
                          <code className="bg-stone-100 text-stone-800 px-1.5 py-0.5 rounded text-sm" {...props} />
                        ) : (
                          <code className="block bg-stone-100 text-stone-800 p-3 rounded-lg text-sm overflow-x-auto" {...props} />
                        ),
                    }}
                  >
                    {selectedExplanation.explanation || 'No explanation available.'}
                  </ReactMarkdown>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
