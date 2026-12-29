import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import App from './App.tsx'
import { DiagramView } from './diagram/DiagramView'
import { Shell } from './shell/Shell'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <Shell
      panels={[
        { id: 'chat', label: 'Chat', content: <App /> },
        { id: 'how-it-works', label: 'How it works', content: <DiagramView /> },
      ]}
    />
  </StrictMode>,
)
