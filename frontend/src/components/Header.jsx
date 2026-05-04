import { useState } from 'react'
import { Landmark, Menu, X } from 'lucide-react'

export default function Header({ language, onLang, status, page, setPage }) {
  const [mobileOpen, setMobileOpen] = useState(false)

  const navItems = [
    { id: 'home', label: language === 'hi' ? 'होम' : 'Home' },
    { id: 'advisor', label: language === 'hi' ? 'सलाहकार' : 'Advisor' },
    { id: 'explore', label: language === 'hi' ? 'योजनाएं खोजें' : 'Explore' },
  ]

  const navigate = (id) => {
    setPage(id)
    setMobileOpen(false)
    window.location.hash = id === 'home' ? '' : id
  }

  return (
    <header className="header">
      <div className="header-inner">
        <div className="header-brand" onClick={() => navigate('home')} style={{ cursor: 'pointer' }}>
          <div className="header-logo" aria-hidden="true">
            <Landmark size={20} strokeWidth={2.2} />
          </div>
          <div>
            <div className="header-title">SchemeSarthi</div>
            <div className="header-subtitle">
              {language === 'hi'
                ? 'AI सरकारी योजना सलाहकार'
                : 'AI Government Scheme Advisor'}
            </div>
          </div>
        </div>

        {/* Desktop Nav */}
        <nav className="header-nav desktop-only">
          {navItems.map((item) => (
            <button
              key={item.id}
              className={`nav-link ${page === item.id ? 'active' : ''}`}
              onClick={() => navigate(item.id)}
            >
              {item.label}
            </button>
          ))}
        </nav>

        <div className="header-actions">
          <div className="lang-toggle">
            <button
              className={`lang-btn ${language === 'en' ? 'active' : ''}`}
              onClick={() => onLang('en')}
              aria-pressed={language === 'en'}
            >
              EN
            </button>
            <button
              className={`lang-btn ${language === 'hi' ? 'active' : ''}`}
              onClick={() => onLang('hi')}
              aria-pressed={language === 'hi'}
            >
              हिं
            </button>
          </div>
          <div className="status-badge">
            <span
              className="status-dot"
              style={
                status !== 'connected'
                  ? { background: '#EF4444', animation: 'none' }
                  : {}
              }
            />
            {status === 'connected'
              ? language === 'hi'
                ? 'API जुड़ा'
                : 'API Connected'
              : language === 'hi'
                ? 'API ऑफ़लाइन'
                : 'API Offline'}
          </div>

          {/* Mobile hamburger */}
          <button
            className="mobile-menu-btn mobile-only"
            onClick={() => setMobileOpen(!mobileOpen)}
            aria-label="Toggle menu"
          >
            {mobileOpen ? <X size={22} /> : <Menu size={22} />}
          </button>
        </div>
      </div>

      {/* Mobile Nav */}
      {mobileOpen && (
        <nav className="mobile-nav mobile-only">
          {navItems.map((item) => (
            <button
              key={item.id}
              className={`mobile-nav-link ${page === item.id ? 'active' : ''}`}
              onClick={() => navigate(item.id)}
            >
              {item.label}
            </button>
          ))}
        </nav>
      )}
    </header>
  )
}
