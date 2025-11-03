import { useState, useEffect } from 'react'
import axios from 'axios'

export default function Dashboard() {
  const [stats, setStats] = useState({
    anomalies: 0,
    actions: 0,
    queries: 0,
    feedback: 0
  })

  useEffect(() => {
    // Fetch dashboard stats
    // This would call backend API
    setStats({
      anomalies: 42,
      actions: 128,
      queries: 356,
      feedback: 89
    })
  }, [])

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <h1 className="text-3xl font-bold mb-8">Ayvlo Dashboard</h1>
      
      <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-gray-600 text-sm font-medium">Anomalies Detected</h3>
          <p className="text-3xl font-bold text-red-600 mt-2">{stats.anomalies}</p>
        </div>
        
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-gray-600 text-sm font-medium">Actions Executed</h3>
          <p className="text-3xl font-bold text-blue-600 mt-2">{stats.actions}</p>
        </div>
        
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-gray-600 text-sm font-medium">NL2SQL Queries</h3>
          <p className="text-3xl font-bold text-green-600 mt-2">{stats.queries}</p>
        </div>
        
        <div className="bg-white rounded-lg shadow p-6">
          <h3 className="text-gray-600 text-sm font-medium">Feedback Entries</h3>
          <p className="text-3xl font-bold text-purple-600 mt-2">{stats.feedback}</p>
        </div>
      </div>
    </div>
  )
}

