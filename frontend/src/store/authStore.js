import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export const useAuthStore = create(
  persist(
    (set) => ({
      token: null,
      employee: null,
      setAuth: (token, employee) => {
        localStorage.setItem('aem_token', token)
        localStorage.setItem('aem_employee', JSON.stringify(employee))
        set({ token, employee })
      },
      logout: () => {
        localStorage.removeItem('aem_token')
        localStorage.removeItem('aem_employee')
        set({ token: null, employee: null })
      },
    }),
    { name: 'aem-auth' }
  )
)
