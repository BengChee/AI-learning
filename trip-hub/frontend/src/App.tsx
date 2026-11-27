import { useEffect, useState } from 'react'
import './App.css'
import Trips from './pages/Trips'

const API_URL = import.meta.env.VITE_API_URL ?? 'http://localhost:8000'

type ApiStatus = 'checking' | 'ok' | 'down'

function App() {
  // useState holds a value React remembers between renders; changing it re-renders the UI.
  const [status, setStatus] = useState<ApiStatus>('checking')

  // useEffect runs after the first render, which is the right place to fetch data.
  useEffect(() => {
    fetch(`${API_URL}/health`)
      .then((res) => setStatus(res.ok ? 'ok' : 'down'))
      .catch(() => setStatus('down'))
  }, [])

  return (
    <main>
      <h1>Trip Hub</h1>
      <p>API status: {status}</p>
      <Trips />
    </main>
  )
}

export default App
