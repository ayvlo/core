import { BrowserRouter, Routes, Route } from 'react-router-dom'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import Dashboard from './pages/Dashboard'
import Anomalies from './pages/Anomalies'
import CausalAnalysis from './pages/CausalAnalysis'
import Actions from './pages/Actions'
import NL2SQL from './pages/NL2SQL'
import Feedback from './pages/Feedback'
import './App.css'

const queryClient = new QueryClient()

function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<Dashboard />} />
          <Route path="/anomalies" element={<Anomalies />} />
          <Route path="/causal" element={<CausalAnalysis />} />
          <Route path="/actions" element={<Actions />} />
          <Route path="/nl2sql" element={<NL2SQL />} />
          <Route path="/feedback" element={<Feedback />} />
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  )
}

export default App

