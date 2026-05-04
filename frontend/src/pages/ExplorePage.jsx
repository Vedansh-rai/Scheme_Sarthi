import { useState, useEffect, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Search, X, ExternalLink, Loader2,
  Wheat, Home, HeartPulse, GraduationCap,
  Briefcase, Wallet, PiggyBank, ShieldCheck, Zap,
  UserSquare2, Banknote, Hammer, Users, Sun, Target, Tag,
} from 'lucide-react'
import { api } from '../api'

const categoryIcons = {
  agriculture: Wheat, housing: Home, health: HeartPulse,
  education: GraduationCap, employment: Briefcase, business: Wallet,
  savings: PiggyBank, insurance: ShieldCheck, energy: Zap,
  pension: UserSquare2, financial_inclusion: Banknote, artisan: Hammer,
  women: Users, solar: Sun, internship: Target,
}

const CategoryIcon = ({ tag, size = 16 }) => {
  const Icon = categoryIcons[tag] || Tag
  return <Icon size={size} aria-hidden="true" />
}

const CATEGORIES = [
  'All', 'education', 'health', 'agriculture', 'employment',
  'housing', 'women', 'business', 'savings', 'energy', 'pension',
]

export default function ExplorePage({ language }) {
  const [schemes, setSchemes] = useState([])
  const [filtered, setFiltered] = useState([])
  const [loading, setLoading] = useState(true)
  const [query, setQuery] = useState('')
  const [activeCategory, setActiveCategory] = useState('All')
  const [selectedScheme, setSelectedScheme] = useState(null)
  const debounceRef = useRef(null)

  // Load all schemes on mount
  useEffect(() => {
    const load = async () => {
      try {
        const data = await api.getAllSchemes()
        const list = data.schemes || data || []
        setSchemes(list)
        setFiltered(list)
      } catch {
        setSchemes([])
        setFiltered([])
      }
      setLoading(false)
    }
    load()
  }, [])

  // Filter when query or category changes
  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current)
    debounceRef.current = setTimeout(() => {
      let result = schemes
      if (activeCategory !== 'All') {
        result = result.filter(
          (s) => (s.category_tag || '').toLowerCase() === activeCategory.toLowerCase()
        )
      }
      if (query.trim()) {
        const q = query.toLowerCase()
        result = result.filter(
          (s) =>
            (s.name || '').toLowerCase().includes(q) ||
            (s.description || '').toLowerCase().includes(q) ||
            (s.ministry || '').toLowerCase().includes(q)
        )
      }
      setFiltered(result)
    }, 200)
    return () => clearTimeout(debounceRef.current)
  }, [query, activeCategory, schemes])

  return (
    <div className="explore-page">
      <div className="explore-container">
        {/* Header */}
        <motion.div
          className="explore-header"
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
        >
          <h1>
            {language === 'hi' ? 'सरकारी योजनाएं खोजें' : 'Explore Government Schemes'}
          </h1>
          <p>
            {language === 'hi'
              ? 'केंद्र और राज्य सरकार की 3,400+ योजनाएं ब्राउज़ और खोजें'
              : 'Browse and search through 3,400+ central and state government schemes'}
          </p>
        </motion.div>

        {/* Search */}
        <motion.div
          className="explore-search-bar"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.1 }}
        >
          <Search size={20} className="explore-search-icon" />
          <input
            type="text"
            className="explore-search-input"
            placeholder={
              language === 'hi'
                ? 'योजना का नाम, मंत्रालय, या विवरण खोजें...'
                : 'Search by scheme name, ministry, or description...'
            }
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
          {query && (
            <button className="explore-search-clear" onClick={() => setQuery('')}>
              <X size={16} />
            </button>
          )}
        </motion.div>

        {/* Category Filter Chips */}
        <motion.div
          className="explore-filters"
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          transition={{ delay: 0.2 }}
        >
          {CATEGORIES.map((cat) => (
            <button
              key={cat}
              className={`filter-chip ${activeCategory === cat ? 'active' : ''}`}
              onClick={() => setActiveCategory(cat)}
            >
              {cat !== 'All' && <CategoryIcon tag={cat} size={14} />}
              {cat === 'All'
                ? language === 'hi' ? 'सभी' : 'All'
                : cat.charAt(0).toUpperCase() + cat.slice(1).replace(/_/g, ' ')}
            </button>
          ))}
        </motion.div>

        {/* Results count */}
        <div className="explore-results-info">
          <span>
            {loading
              ? language === 'hi' ? 'लोड हो रहा है...' : 'Loading...'
              : language === 'hi'
                ? `${filtered.length} योजनाएं मिलीं`
                : `${filtered.length} schemes found`}
          </span>
        </div>

        {/* Grid */}
        {loading ? (
          <div className="explore-loading">
            <Loader2 size={32} className="spin" />
            <p>{language === 'hi' ? 'योजनाएं लोड हो रही हैं...' : 'Loading schemes...'}</p>
          </div>
        ) : filtered.length === 0 ? (
          <div className="explore-empty">
            <Search size={40} />
            <p>
              {language === 'hi'
                ? 'कोई योजना नहीं मिली। कृपया अपनी खोज बदलें।'
                : 'No schemes found. Try a different search or filter.'}
            </p>
          </div>
        ) : (
          <div className="explore-grid">
            {filtered.slice(0, 60).map((scheme, i) => (
              <motion.div
                key={scheme.scheme_id || i}
                className="explore-card"
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: Math.min(i * 0.03, 0.5) }}
                onClick={() => setSelectedScheme(scheme)}
                whileHover={{ y: -3 }}
              >
                <div className="explore-card-top">
                  <div className="explore-card-icon">
                    <CategoryIcon tag={scheme.category_tag} size={18} />
                  </div>
                  <span className="explore-card-tag">
                    {(scheme.category_tag || 'general').replace(/_/g, ' ')}
                  </span>
                </div>
                <h3 className="explore-card-title">{scheme.name}</h3>
                {scheme.ministry && (
                  <p className="explore-card-ministry">{scheme.ministry}</p>
                )}
                <p className="explore-card-desc">
                  {(scheme.description || '').slice(0, 120)}
                  {(scheme.description || '').length > 120 ? '...' : ''}
                </p>
                {scheme.application_url && (
                  <div className="explore-card-link">
                    <ExternalLink size={12} />
                    <span>{language === 'hi' ? 'आवेदन उपलब्ध' : 'Application Available'}</span>
                  </div>
                )}
              </motion.div>
            ))}
          </div>
        )}

        {filtered.length > 60 && (
          <div className="explore-more-note">
            <p>
              {language === 'hi'
                ? `${filtered.length - 60} और योजनाएं हैं। खोज का उपयोग करके फ़िल्टर करें।`
                : `${filtered.length - 60} more schemes available. Use search to narrow results.`}
            </p>
          </div>
        )}
      </div>

      {/* Detail Modal */}
      <AnimatePresence>
        {selectedScheme && (
          <motion.div
            className="explore-modal"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
          >
            <div className="explore-modal-overlay" onClick={() => setSelectedScheme(null)} />
            <motion.div
              className="explore-modal-content"
              initial={{ scale: 0.9, y: 20 }}
              animate={{ scale: 1, y: 0 }}
              exit={{ scale: 0.9, y: 20 }}
            >
              <div className="explore-modal-header">
                <div className="explore-modal-icon">
                  <CategoryIcon tag={selectedScheme.category_tag} size={22} />
                </div>
                <div style={{ flex: 1 }}>
                  <h2>{selectedScheme.name}</h2>
                  {selectedScheme.ministry && (
                    <p className="explore-modal-ministry">{selectedScheme.ministry}</p>
                  )}
                </div>
                <button className="close-btn" onClick={() => setSelectedScheme(null)}>
                  <X size={16} />
                </button>
              </div>
              <div className="explore-modal-body">
                {selectedScheme.description && (
                  <div className="explore-modal-section">
                    <h4>{language === 'hi' ? 'विवरण' : 'Description'}</h4>
                    <p>{selectedScheme.description}</p>
                  </div>
                )}
                {selectedScheme.benefits && (
                  <div className="explore-modal-section benefits">
                    <h4>{language === 'hi' ? 'लाभ' : 'Benefits'}</h4>
                    <p>{selectedScheme.benefits}</p>
                  </div>
                )}
                {selectedScheme.application_url && (
                  <a
                    href={selectedScheme.application_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn btn-saffron"
                    style={{ marginTop: 16, display: 'inline-flex' }}
                  >
                    <ExternalLink size={16} />
                    {language === 'hi' ? 'अभी आवेदन करें' : 'Apply Now'}
                  </a>
                )}
              </div>
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  )
}
