import { useState } from 'react'

export default function Feedback() {
  const [feedback, setFeedback] = useState({
    model_id: '',
    is_correct: null,
    rating: 5,
    comments: ''
  })

  const handleSubmit = async (e) => {
    e.preventDefault()
    // Submit feedback
  }

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <h1 className="text-3xl font-bold mb-8">Learning & Feedback</h1>
      
      <div className="bg-white rounded-lg shadow p-6">
        <form onSubmit={handleSubmit}>
          <div className="mb-4">
            <label className="block text-sm font-medium mb-2">Model</label>
            <select
              className="w-full p-2 border rounded"
              value={feedback.model_id}
              onChange={(e) => setFeedback({...feedback, model_id: e.target.value})}
            >
              <option value="">Select model...</option>
              <option value="anomaly_detector">Anomaly Detector</option>
              <option value="causal_inference">Causal Inference</option>
            </select>
          </div>
          
          <div className="mb-4">
            <label className="block text-sm font-medium mb-2">Rating</label>
            <input
              type="range"
              min="1"
              max="5"
              value={feedback.rating}
              onChange={(e) => setFeedback({...feedback, rating: parseInt(e.target.value)})}
              className="w-full"
            />
            <span className="text-sm text-gray-600">{feedback.rating}/5</span>
          </div>
          
          <button
            type="submit"
            className="px-6 py-2 bg-purple-600 text-white rounded hover:bg-purple-700"
          >
            Submit Feedback
          </button>
        </form>
      </div>
    </div>
  )
}

