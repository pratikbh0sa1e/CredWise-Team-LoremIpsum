import React, { useEffect, useCallback } from 'react'
import { Link } from 'react-router-dom'
import { 
  TrendingUp, 
  Calculator, 
  CheckCircle, 
  BarChart3, 
  GitCompare, 
  User, 
  AlertCircle,
  ArrowRight,
  CreditCard,
  DollarSign,
  Target,
  Shield
} from 'lucide-react'
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card'
import { Progress } from '@/components/ui/progress'
import { formatCurrency, getCreditScoreColor, getCreditScoreLabel } from '@/lib/utils'
import useStore from '@/store/useStore'
import { apiEndpoints } from '@/lib/api'

const quickActions = [
  {
    title: 'EMI Calculator',
    description: 'Calculate loan EMIs with interactive sliders',
    icon: Calculator,
    href: '/emi-calculator',
    color: 'bg-blue-50 text-blue-600 border-blue-200'
  },
  {
    title: 'Check Eligibility',
    description: 'Get instant loan eligibility assessment',
    icon: CheckCircle,
    href: '/eligibility-checker',
    color: 'bg-green-50 text-green-600 border-green-200'
  },
  {
    title: 'What-If Simulator',
    description: 'Explore different financial scenarios',
    icon: TrendingUp,
    href: '/what-if-simulator',
    color: 'bg-purple-50 text-purple-600 border-purple-200'
  },
  {
    title: 'Credit Tracker',
    description: 'Monitor your credit score trends',
    icon: BarChart3,
    href: '/credit-tracker',
    color: 'bg-orange-50 text-orange-600 border-orange-200'
  },
  {
    title: 'Compare Loans',
    description: 'Compare different loan options',
    icon: GitCompare,
    href: '/loan-comparison',
    color: 'bg-teal-50 text-teal-600 border-teal-200'
  },
  {
    title: 'Profile Setup',
    description: 'Update your financial information',
    icon: User,
    href: '/profile-setup',
    color: 'bg-stone-50 text-stone-600 border-stone-200'
  }
]

export default function Dashboard() {
  const { userProfile, creditScore, setUserProfile, setCreditScore, setLoading, getFinancialHealth } = useStore()
  
  const loadDashboardData = useCallback(async () => {
    try {
      setLoading(true)
      
      // Try to get existing profile or create a demo one
      let profile = userProfile
      if (!profile) {
        try {
          const profilesResponse = await apiEndpoints.getAllProfiles()
          if (profilesResponse.data.length > 0) {
            profile = profilesResponse.data[0]
            setUserProfile(profile)
          } else {
            // Create demo profile
            const demoProfile = {
              name: 'Demo User',
              email: 'demo@creditcoach.ai',
              age: 28,
              monthly_income: 75000,
              monthly_expenses: 35000,
              existing_emis: 5000,
              employment_type: 'salaried'
            }
            const createResponse = await apiEndpoints.createProfile(demoProfile)
            profile = createResponse.data
            setUserProfile(profile)
          }
        } catch (error) {
          console.error('Error loading profile:', error)
        }
      }

      // Get credit score data
      if (profile) {
        try {
          const creditResponse = await apiEndpoints.getCreditScore(profile.id)
          if (creditResponse.data && creditResponse.data.length > 0) {
            const latestScore = creditResponse.data[creditResponse.data.length - 1]
            setCreditScore(latestScore.score)
          }
        } catch (error) {
          console.error('Error loading credit score:', error)
          setCreditScore(650) // Default score
        }
      }
      
    } catch (error) {
      console.error('Error loading dashboard data:', error)
    } finally {
      setLoading(false)
    }
  }, [userProfile, setUserProfile, setCreditScore, setLoading])

  useEffect(() => {
    loadDashboardData()
  }, [loadDashboardData])

  const financialHealth = getFinancialHealth()
  const currentCreditScore = creditScore || 650

  const dashboardStats = [
    {
      title: 'Credit Score',
      value: currentCreditScore,
      label: getCreditScoreLabel(currentCreditScore),
      icon: CreditCard,
      color: getCreditScoreColor(currentCreditScore),
      change: '+15 this month'
    },
    {
      title: 'Monthly Income',
      value: formatCurrency(userProfile?.monthly_income || 75000),
      label: 'Salaried Employee',
      icon: DollarSign,
      color: 'text-green-600',
      change: 'Stable income'
    },
    {
      title: 'Available EMI',
      value: formatCurrency((userProfile?.monthly_income || 75000) * 0.4 - (userProfile?.existing_emis || 5000)),
      label: 'Max recommended EMI capacity',
      icon: Target,
      color: 'text-blue-600',
      change: '40% of income rule'
    },
    {
      title: 'Financial Health',
      value: `${Math.round(financialHealth?.overall || 75)}%`,
      label: 'Overall score',
      icon: Shield,
      color: 'text-purple-600',
      change: 'Good standing'
    }
  ]

  return (
    <div className="min-h-screen bg-background py-8">
      <div className="mx-auto max-w-7xl px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8">
          <h1 className="text-3xl font-heading font-bold text-stone-900">
            Welcome back, {userProfile?.name || 'Demo User'}! 👋
          </h1>
          <p className="mt-2 text-stone-600">
            Here's your financial overview and quick actions to improve your credit health.
          </p>
        </div>

        {/* Stats Grid */}
        <div className="grid grid-cols-1 gap-6 sm:grid-cols-2 lg:grid-cols-4 mb-8">
          {dashboardStats.map((stat) => {
            const Icon = stat.icon
            return (
              <Card key={stat.title} className="stat-card">
                <div className="flex items-center justify-between">
                  <div>
                    <p className="text-sm font-medium text-stone-600">{stat.title}</p>
                    <p className={`text-2xl font-bold ${stat.color}`}>{stat.value}</p>
                    <p className="text-xs text-stone-500 mt-1">{stat.label}</p>
                  </div>
                  <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-stone-50">
                    <Icon className={`h-6 w-6 ${stat.color}`} />
                  </div>
                </div>
                <div className="mt-4 flex items-center text-xs text-stone-500">
                  <TrendingUp className="h-3 w-3 mr-1" />
                  {stat.change}
                </div>
              </Card>
            )
          })}
        </div>

        {/* Financial Health Overview */}
        {financialHealth && (
          <Card className="mb-8">
            <CardHeader>
              <CardTitle className="flex items-center space-x-2">
                <Shield className="h-5 w-5 text-primary" />
                <span>Financial Health Radar</span>
              </CardTitle>
              <CardDescription>
                Your overall financial wellness across key dimensions
              </CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span>Income Stability</span>
                    <span className="font-medium">{Math.round(financialHealth.incomeStability)}%</span>
                  </div>
                  <Progress value={financialHealth.incomeStability} className="h-2" />
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span>Debt Burden</span>
                    <span className="font-medium">{Math.round(financialHealth.debtBurden)}%</span>
                  </div>
                  <Progress value={financialHealth.debtBurden} className="h-2" />
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span>Spending Discipline</span>
                    <span className="font-medium">{Math.round(financialHealth.spendingDiscipline)}%</span>
                  </div>
                  <Progress value={financialHealth.spendingDiscipline} className="h-2" />
                </div>
                <div className="space-y-2">
                  <div className="flex justify-between text-sm">
                    <span>Credit Behavior</span>
                    <span className="font-medium">{Math.round(financialHealth.creditBehavior)}%</span>
                  </div>
                  <Progress value={financialHealth.creditBehavior} className="h-2" />
                </div>
              </div>
            </CardContent>
          </Card>
        )}

        {/* Quick Actions */}
        <div className="mb-8">
          <h2 className="text-2xl font-heading font-semibold text-stone-900 mb-6">Quick Actions</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {quickActions.map((action) => {
              const Icon = action.icon
              return (
                <Link key={action.title} to={action.href}>
                  <Card className={`feature-card hover:shadow-lg transition-all duration-300 border ${action.color.split(' ')[2]}`}>
                    <CardHeader className="pb-4">
                      <div className={`inline-flex h-12 w-12 items-center justify-center rounded-lg ${action.color}`}>
                        <Icon className="h-6 w-6" />
                      </div>
                      <CardTitle className="text-lg">{action.title}</CardTitle>
                    </CardHeader>
                    <CardContent>
                      <CardDescription className="mb-4">
                        {action.description}
                      </CardDescription>
                      <div className="flex items-center text-sm font-medium text-primary">
                        <span>Get started</span>
                        <ArrowRight className="ml-1 h-4 w-4" />
                      </div>
                    </CardContent>
                  </Card>
                </Link>
              )
            })}
          </div>
        </div>

        {/* Recommendations */}
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center space-x-2">
              <AlertCircle className="h-5 w-5 text-secondary" />
              <span>Personalized Recommendations</span>
            </CardTitle>
            <CardDescription>
              AI-powered suggestions to improve your credit health
            </CardDescription>
          </CardHeader>
          <CardContent>
            <div className="space-y-4">
              <div className="flex items-start space-x-3 p-4 bg-green-50 rounded-lg border border-green-200">
                <CheckCircle className="h-5 w-5 text-green-600 mt-0.5" />
                <div>
                  <h4 className="font-medium text-green-900">Great EMI Management</h4>
                  <p className="text-sm text-green-700">Your current EMI-to-income ratio is healthy at 27%. Keep it below 40% for optimal financial health.</p>
                </div>
              </div>
              
              <div className="flex items-start space-x-3 p-4 bg-yellow-50 rounded-lg border border-yellow-200">
                <TrendingUp className="h-5 w-5 text-yellow-600 mt-0.5" />
                <div>
                  <h4 className="font-medium text-yellow-900">Credit Score Improvement</h4>
                  <p className="text-sm text-yellow-700">Your credit score of {currentCreditScore} is fair. Consider reducing credit utilization and maintaining consistent payments to reach 750+.</p>
                </div>
              </div>
              
              <div className="flex items-start space-x-3 p-4 bg-blue-50 rounded-lg border border-blue-200">
                <Calculator className="h-5 w-5 text-blue-600 mt-0.5" />
                <div>
                  <h4 className="font-medium text-blue-900">Loan Opportunity</h4>
                  <p className="text-sm text-blue-700">Based on your profile, you're eligible for loans up to ₹7.1L. Use our What-If Simulator to explore different scenarios.</p>
                </div>
              </div>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  )
}