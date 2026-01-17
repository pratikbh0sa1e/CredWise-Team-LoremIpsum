import { create } from 'zustand'
import { persist } from 'zustand/middleware'

const useStore = create(
  persist(
    (set, get) => ({
      // User state
      user: null,
      isAuthenticated: false,
      
      // UI state
      loading: false,
      error: null,
      
      // Financial data
      userProfile: null,
      creditScore: null,
      loanEligibility: null,
      emiCalculation: null,
      whatIfResults: null,
      
      // Actions
      setUser: (user) => set({ user, isAuthenticated: !!user }),
      
      setLoading: (loading) => set({ loading }),
      
      setError: (error) => set({ error }),
      
      clearError: () => set({ error: null }),
      
      setUserProfile: (profile) => set({ userProfile: profile }),
      
      setCreditScore: (score) => set({ creditScore: score }),
      
      setLoanEligibility: (eligibility) => set({ loanEligibility: eligibility }),
      
      setEmiCalculation: (calculation) => set({ emiCalculation: calculation }),
      
      setWhatIfResults: (results) => set({ whatIfResults: results }),
      
      // Reset all data
      reset: () => set({
        user: null,
        isAuthenticated: false,
        userProfile: null,
        creditScore: null,
        loanEligibility: null,
        emiCalculation: null,
        whatIfResults: null,
        error: null,
      }),
      
      // Computed values
      getFinancialHealth: () => {
        const { userProfile, creditScore } = get()
        if (!userProfile || !creditScore) return null
        
        const incomeStability = userProfile.employment_type === 'salaried' ? 85 : 65
        const debtBurden = Math.max(0, 100 - (userProfile.existing_emis / userProfile.monthly_income * 100 * 2))
        const spendingDiscipline = Math.max(0, 100 - (userProfile.monthly_expenses / userProfile.monthly_income * 100 * 1.5))
        const creditBehavior = Math.min(100, (creditScore / 850) * 100)
        
        return {
          incomeStability,
          debtBurden,
          spendingDiscipline,
          creditBehavior,
          overall: (incomeStability + debtBurden + spendingDiscipline + creditBehavior) / 4
        }
      }
    }),
    {
      name: 'creditcoach-storage',
      partialize: (state) => ({
        user: state.user,
        isAuthenticated: state.isAuthenticated,
        userProfile: state.userProfile,
      }),
    }
  )
)

export default useStore