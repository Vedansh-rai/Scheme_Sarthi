import { Landmark } from 'lucide-react'

export default function Footer({ language, setPage }) {
  const navigate = (id) => {
    setPage(id)
    window.location.hash = id === 'home' ? '' : id
    window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  return (
    <footer className="site-footer">
      <div className="footer-inner">
        <div className="footer-brand">
          <div className="footer-logo" aria-hidden="true">
            <Landmark size={18} strokeWidth={2.2} />
          </div>
          <div>
            <div className="footer-title">SchemeSarthi</div>
            <div className="footer-tagline">
              {language === 'hi'
                ? 'AI-पावर्ड सरकारी योजना सलाहकार'
                : 'AI-Powered Government Scheme Advisor'}
            </div>
          </div>
        </div>

        <div className="footer-links">
          <div className="footer-col">
            <h4>{language === 'hi' ? 'नेविगेशन' : 'Navigation'}</h4>
            <button onClick={() => navigate('home')}>
              {language === 'hi' ? 'होम' : 'Home'}
            </button>
            <button onClick={() => navigate('advisor')}>
              {language === 'hi' ? 'सलाहकार' : 'AI Advisor'}
            </button>
            <button onClick={() => navigate('explore')}>
              {language === 'hi' ? 'योजनाएं खोजें' : 'Explore Schemes'}
            </button>
          </div>

          <div className="footer-col">
            <h4>{language === 'hi' ? 'डेटा स्रोत' : 'Data Sources'}</h4>
            <a href="https://www.myscheme.gov.in/" target="_blank" rel="noopener noreferrer">
              MyScheme.gov.in
            </a>
            <a href="https://data.gov.in/" target="_blank" rel="noopener noreferrer">
              data.gov.in
            </a>
            <a href="https://huggingface.co/datasets/shrijayan/gov_myscheme" target="_blank" rel="noopener noreferrer">
              HuggingFace Dataset
            </a>
          </div>

          <div className="footer-col">
            <h4>{language === 'hi' ? 'तकनीक' : 'Powered By'}</h4>
            <span>Groq LLaMA AI</span>
            <span>ChromaDB Vector Search</span>
            <span>React + FastAPI</span>
          </div>
        </div>
      </div>

      <div className="footer-bottom">
        <div className="footer-bottom-inner">
          <span>
            © {new Date().getFullYear()} SchemeSarthi.{' '}
            {language === 'hi'
              ? 'सभी अधिकार सुरक्षित।'
              : 'All rights reserved.'}
          </span>
          <span className="footer-disclaimer">
            {language === 'hi'
              ? 'यह एक AI सहायता उपकरण है, आधिकारिक सरकारी पोर्टल नहीं।'
              : 'This is an AI assistance tool, not an official government portal.'}
          </span>
        </div>
      </div>
    </footer>
  )
}
