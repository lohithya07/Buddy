import { useState } from 'react'
import { Navigate, Route, Routes, useLocation } from 'react-router-dom'
import Layout from './components/Layout'
import { ToastProvider } from './components/Toast'
import Welcome from './pages/Welcome'
import Dashboard from './pages/Dashboard'
import AddExpense from './pages/AddExpense'
import Transactions from './pages/Transactions'
import Insights from './pages/Insights'
import Reflection from './pages/Reflection'
import WhatIf from './pages/WhatIf'
import Plan from './pages/Plan'
import Goals from './pages/Goals'
import Settings from './pages/Settings'

const ONBOARD_KEY = 'budgetbuddy.onboarded'

export default function App() {
  const [onboarded, setOnboarded] = useState(() => {
    try {
      return window.localStorage.getItem(ONBOARD_KEY) === '1'
    } catch {
      return false
    }
  })
  const location = useLocation()

  const finishOnboarding = () => {
    try {
      window.localStorage.setItem(ONBOARD_KEY, '1')
    } catch {
      // private browsing - onboarding simply shows again next time
    }
    setOnboarded(true)
  }

  if (!onboarded && location.pathname !== '/welcome') {
    return <Navigate to="/welcome" replace />
  }

  return (
    <ToastProvider>
      <Routes>
        <Route path="/welcome" element={<Welcome onDone={finishOnboarding} />} />
        <Route element={<Layout />}>
          <Route index element={<Dashboard />} />
          <Route path="/add" element={<AddExpense />} />
          <Route path="/transactions" element={<Transactions />} />
          <Route path="/insights" element={<Insights />} />
          <Route path="/reflection" element={<Reflection />} />
          <Route path="/whatif" element={<WhatIf />} />
          <Route path="/plan" element={<Plan />} />
          <Route path="/goals" element={<Goals />} />
          <Route path="/settings" element={<Settings />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </ToastProvider>
  )
}
