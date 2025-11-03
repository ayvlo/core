import { useState } from 'react'
import axios from 'axios'

export default function Anomalies() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState(null)
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    
    try {
      // This would call the backend API
      // const response = await axios.post('/api/v1/anomalies/detect', {
      //   metric_stream: [...],
      //   metric_name: 'value'
      // })
      // setResults(response.data)
      
      // Mock for now
      setResults({
        anomalies: [],
        total_analyzed: 0,
        anomalies_count: 0,
        execution_time: 0.0,
        confidence: 0.0
      })
    } catch (error) {
      console.error('Error:', error)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <h1 className="text-3xl font-bold mb-8">Anomaly Detection</h1>
      
      <div className="bg-white rounded-lg shadow p-6">
        <form onSubmit={handleSubmit} className="mb-6">
          <textarea
            className="w-full p-3 border rounded"
            placeholder="Enter metric data..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button
            type="submit"
            className="mt-4 px-6 py-2 bg-blue-600 text-white rounded hover:bg-blue-700"
            disabled={loading}
          >
            {loading ? 'Detecting...' : 'Detect Anomalies'}
          </button>
        </form>
        
        {results && (
          <div className="mt-6">
            <h2 className="text-xl font-semibold mb-4">Results</h2>
            <p>Anomalies detected: {results.anomalies_count}</p>
            <p>Total analyzed: {results.total_analyzed}</p>
            <p>Confidence: {(results.confidence * 100).toFixed(1)}%</p>
          </div>
        )}
      </div>
    </div>
  )
}

