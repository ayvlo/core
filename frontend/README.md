# Ayvlo Frontend

React-based frontend for the Ayvlo autonomous data intelligence platform.

## Setup

```bash
cd frontend
npm install
npm run dev
```

## Structure

```
frontend/
├── src/
│   ├── pages/          # Page components
│   │   ├── Dashboard.jsx
│   │   ├── Anomalies.jsx
│   │   ├── CausalAnalysis.jsx
│   │   ├── Actions.jsx
│   │   ├── NL2SQL.jsx
│   │   └── Feedback.jsx
│   ├── components/     # Reusable components
│   ├── App.jsx         # Main app component
│   └── main.jsx        # Entry point
├── public/             # Static assets
└── package.json
```

## Features

- React 18 with Vite
- React Router for navigation
- TanStack Query for data fetching
- Tailwind CSS for styling
- Axios for API calls

## Development

Frontend runs on `http://localhost:5173` and proxies API calls to `http://localhost:8000`

