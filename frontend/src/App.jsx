/**
 * SchemeSarthi — App Router Shell
 * Hash-based routing: #home | #advisor | #explore
 */

import { useState, useEffect } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import Header from './components/Header'
import Footer from './components/Footer'
import LandingPage from './pages/LandingPage'
import AdvisorPage from './pages/AdvisorPage'
import ExplorePage from './pages/ExplorePage'
import { api } from './api'
import './App.css'

function getPage() {
  const hash = window.location.hash.replace('#', '').toLowerCase()
  if (hash === 'advisor') return 'advisor'
  if (hash === 'explore') return 'explore'
  return 'home'
}

export default function App() {
  const [page, setPage] = useState(getPage)
  const [language, setLanguage] = useState('en')
  const [status, setStatus] = useState('checking')

  // Listen for hash changes (back/forward)
  useEffect(() => {
    const onHash = () => setPage(getPage())
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])

  // Backend health check
  useEffect(() => {
    const check = async () => {
      try {
        await api.healthCheck()
        setStatus('connected')
      } catch {
        setStatus('disconnected')
      }
    }
    check()
    const id = setInterval(check, 30000)
    return () => clearInterval(id)
  }, [])

  // Scroll to top on page change
  useEffect(() => {
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }, [page])

  return (
    <>
      <Header
        language={language}
        onLang={setLanguage}
        status={status}
        page={page}
        setPage={setPage}
      />

      <AnimatePresence mode="wait">
        {page === 'home' && (
          <motion.div
            key="home"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.3 }}
          >
            <LandingPage language={language} setPage={setPage} />
          </motion.div>
        )}

        {page === 'advisor' && (
          <motion.div
            key="advisor"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.3 }}
          >
            <AdvisorPage language={language} setLanguage={setLanguage} />
          </motion.div>
        )}

        {page === 'explore' && (
          <motion.div
            key="explore"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.3 }}
          >
            <ExplorePage language={language} />
          </motion.div>
        )}
      </AnimatePresence>

      <Footer language={language} setPage={setPage} />
    </>
  )
}
