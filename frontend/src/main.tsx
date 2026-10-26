import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import './utils/theme'
import App from './App.tsx'
import { refreshSession } from './auth/session'

void refreshSession() // find out whether this browser is already signed in

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
