import { useState } from 'react'
import axios from 'axios'

export default function NL2SQL() {
  const [query, setQuery] = useState('')
  const [results, setResults] = useState(null)
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setLoading(true)
    
    try {
      const response = await axios.post('/api/v1/nl2sql/query', {
        query: query
      })
      setResults(response.data)
    } catch (error) {
      console.error('Error:', error)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <h1 className="text-3xl font-bold mb-8">Natural Language to SQL</h1>
      
      <div className="bg-white rounded-lg shadow p-6">
        <form onSubmit={handleSubmit} className="mb-6">
          <input
            type="text"
            className="w-full p-3 border rounded"
            placeholder="Ask a question about your data..."
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          <button
            type="submit"
            className="mt-4 px-6 py-2 bg-green-600 text-white rounded hover:bg-green-700"
            disabled={loading}
          >
            {loading ? 'Querying...' : 'Query'}
          </button>
        </form>
        
        {results && (
          <div className="mt-6">
            <h2 className="text-xl font-semibold mb-4">Results</h2>
            <div className="bg-gray-100 p-4 rounded mb-4">
              <h3 className="font-semibold">SQL:</h3>
              <pre className="mt-2">{results.sql}</pre>
            </div>
            <div className="bg-blue-50 p-4 rounded">
              <h3 className="font-semibold">Explanation:</h3>
              <p className="mt-2">{results.explanation}</p>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}

