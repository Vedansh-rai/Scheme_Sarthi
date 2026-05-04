import { useEffect, useRef } from 'react'
import { motion } from 'framer-motion'
import {
  Search, Shield, ClipboardList, FileText, MessageCircleQuestion,
  Globe, ArrowRight, Sparkles, Landmark, Wheat, HeartPulse,
  GraduationCap, Briefcase, Home, Users, PiggyBank, Zap,
  ChevronRight, Database, Bot, CheckCircle2,
} from 'lucide-react'

/* ── Animation variants ── */
const fadeUp = {
  hidden: { opacity: 0, y: 30 },
  visible: (i = 0) => ({
    opacity: 1,
    y: 0,
    transition: { delay: i * 0.1, duration: 0.5, ease: 'easeOut' },
  }),
}

const stagger = {
  visible: { transition: { staggerChildren: 0.1 } },
}

/* ── Scroll-triggered section ── */
function Section({ children, className = '', id = '' }) {
  const ref = useRef(null)
  useEffect(() => {
    const el = ref.current
    if (!el) return
    const obs = new IntersectionObserver(
      ([entry]) => {
        if (entry.isIntersecting) {
          el.classList.add('in-view')
          obs.unobserve(el)
        }
      },
      { threshold: 0.15 }
    )
    obs.observe(el)
    return () => obs.disconnect()
  }, [])

  return (
    <section ref={ref} className={`landing-section scroll-reveal ${className}`} id={id}>
      {children}
    </section>
  )
}

/* ── Counter animation ── */
function AnimatedCounter({ end, suffix = '', duration = 2000 }) {
  const ref = useRef(null)
  useEffect(() => {
    const el = ref.current
    if (!el) return
    let start = 0
    const step = end / (duration / 16)
    const timer = setInterval(() => {
      start += step
      if (start >= end) {
        start = end
        clearInterval(timer)
      }
      el.textContent = Math.floor(start).toLocaleString('en-IN') + suffix
    }, 16)
    return () => clearInterval(timer)
  }, [end, suffix, duration])
  return <span ref={ref}>0{suffix}</span>
}

/* ================================================================
   ★  LANDING PAGE
   ================================================================ */
export default function LandingPage({ language, setPage }) {
  const navigate = (id) => {
    setPage(id)
    window.location.hash = id === 'home' ? '' : id
  }

  /* ── Features data ── */
  const features = [
    {
      icon: <Search size={22} />,
      title: language === 'hi' ? 'AI-पावर्ड खोज' : 'AI-Powered Discovery',
      desc: language === 'hi'
        ? '3,400+ सरकारी योजनाओं में से आपके लिए सबसे उपयुक्त योजना खोजें।'
        : 'Search through 3,400+ government schemes to find the ones tailored for you.',
    },
    {
      icon: <Shield size={22} />,
      title: language === 'hi' ? 'पात्रता स्कोरिंग' : 'Eligibility Scoring',
      desc: language === 'hi'
        ? 'हर योजना के लिए आपकी पात्रता का प्रतिशत स्कोर देखें।'
        : 'Get a percentage match score for every scheme based on your profile.',
    },
    {
      icon: <ClipboardList size={22} />,
      title: language === 'hi' ? 'दस्तावेज़ चेकलिस्ट' : 'Document Checklist',
      desc: language === 'hi'
        ? 'हर योजना के लिए आवश्यक दस्तावेज़ों की पूरी सूची प्राप्त करें।'
        : 'Get a complete list of required documents for every scheme you qualify for.',
    },
    {
      icon: <FileText size={22} />,
      title: language === 'hi' ? 'फॉर्म सहायता' : 'Form-Filling Help',
      desc: language === 'hi'
        ? 'AI-जनित सुझावों से आवेदन फ़ॉर्म सही से भरें।'
        : 'Fill out application forms correctly with AI-generated field-by-field guidance.',
    },
    {
      icon: <MessageCircleQuestion size={22} />,
      title: language === 'hi' ? 'AI एजेंट' : 'Ask AI Agent',
      desc: language === 'hi'
        ? 'किसी भी सरकारी योजना, सब्सिडी या लाभ के बारे में सवाल पूछें।'
        : 'Ask questions about any government scheme, subsidy, or welfare program.',
    },
    {
      icon: <Globe size={22} />,
      title: language === 'hi' ? 'बहु-भाषा' : 'Multi-Language',
      desc: language === 'hi'
        ? 'हिंदी और अंग्रेज़ी दोनों भाषाओं में सहायता प्राप्त करें।'
        : 'Get assistance in both Hindi and English with seamless language switching.',
    },
  ]

  /* ── Categories ── */
  const categories = [
    { icon: <GraduationCap size={24} />, label: language === 'hi' ? 'शिक्षा' : 'Education', color: '#3B82F6' },
    { icon: <HeartPulse size={24} />, label: language === 'hi' ? 'स्वास्थ्य' : 'Health', color: '#EF4444' },
    { icon: <Wheat size={24} />, label: language === 'hi' ? 'कृषि' : 'Agriculture', color: '#10B981' },
    { icon: <Briefcase size={24} />, label: language === 'hi' ? 'रोज़गार' : 'Employment', color: '#F59E0B' },
    { icon: <Home size={24} />, label: language === 'hi' ? 'आवास' : 'Housing', color: '#8B5CF6' },
    { icon: <Users size={24} />, label: language === 'hi' ? 'महिला कल्याण' : 'Women Welfare', color: '#EC4899' },
    { icon: <PiggyBank size={24} />, label: language === 'hi' ? 'वित्तीय' : 'Financial', color: '#14B8A6' },
    { icon: <Zap size={24} />, label: language === 'hi' ? 'ऊर्जा' : 'Energy', color: '#F97316' },
  ]

  /* ── How It Works ── */
  const steps = [
    {
      num: '01',
      title: language === 'hi' ? 'प्रोफ़ाइल बनाएं' : 'Create Your Profile',
      desc: language === 'hi'
        ? 'AI चैट में कुछ सरल सवालों का जवाब दें — उम्र, राज्य, पेशा, आय।'
        : 'Answer a few simple questions in our AI chat — age, state, occupation, income.',
      icon: <Bot size={28} />,
    },
    {
      num: '02',
      title: language === 'hi' ? 'योजनाएं मैच करें' : 'Match Schemes',
      desc: language === 'hi'
        ? 'हमारा AI 3,400+ योजनाओं का विश्लेषण करके आपके लिए सबसे उपयुक्त खोजता है।'
        : 'Our AI analyzes 3,400+ schemes and finds the best matches for your profile.',
      icon: <Database size={28} />,
    },
    {
      num: '03',
      title: language === 'hi' ? 'आवेदन करें' : 'Apply with Confidence',
      desc: language === 'hi'
        ? 'दस्तावेज़ चेकलिस्ट और फॉर्म सहायता के साथ सही से आवेदन करें।'
        : 'Get document checklists, form-filling help, and apply through official portals.',
      icon: <CheckCircle2 size={28} />,
    },
  ]

  return (
    <div className="landing-page">
      {/* ═══════ HERO ═══════ */}
      <section className="hero">
        {/* Floating orbs */}
        <div className="hero-orb hero-orb-1" aria-hidden="true" />
        <div className="hero-orb hero-orb-2" aria-hidden="true" />
        <div className="hero-orb hero-orb-3" aria-hidden="true" />

        <div className="hero-content">
          <motion.div
            className="hero-badge"
            initial={{ opacity: 0, scale: 0.8 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.5 }}
          >
            <Sparkles size={14} />
            <span>{language === 'hi' ? 'AI-पावर्ड • 3,400+ योजनाएं' : 'AI-Powered • 3,400+ Schemes'}</span>
          </motion.div>

          <motion.h1
            className="hero-title"
            initial={{ opacity: 0, y: 40 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.7, delay: 0.1 }}
          >
            {language === 'hi' ? (
              <>
                <span className="gradient-text">सरकारी योजनाओं</span> का
                <br />AI-पावर्ड गेटवे
              </>
            ) : (
              <>
                Your <span className="gradient-text">AI-Powered</span> Gateway
                <br />to Government Schemes
              </>
            )}
          </motion.h1>

          <motion.p
            className="hero-desc"
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, delay: 0.3 }}
          >
            {language === 'hi'
              ? 'अपनी प्रोफ़ाइल के आधार पर केंद्र और राज्य सरकार की योजनाओं में अपनी पात्रता जानें। AI-संचालित मिलान, दस्तावेज़ सहायता, और सीधे आवेदन।'
              : 'Discover your eligibility across central and state government schemes based on your profile. AI-powered matching, document guidance, and direct application support.'}
          </motion.p>

          <motion.div
            className="hero-actions"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5, delay: 0.5 }}
          >
            <button className="btn-hero-primary" onClick={() => navigate('advisor')}>
              {language === 'hi' ? 'शुरू करें' : 'Get Started'}
              <ArrowRight size={18} />
            </button>
            <button className="btn-hero-secondary" onClick={() => navigate('explore')}>
              {language === 'hi' ? 'योजनाएं देखें' : 'Explore Schemes'}
              <ChevronRight size={18} />
            </button>
          </motion.div>
        </div>

        {/* Hero visual */}
        <motion.div
          className="hero-visual"
          initial={{ opacity: 0, x: 40 }}
          animate={{ opacity: 1, x: 0 }}
          transition={{ duration: 0.8, delay: 0.4 }}
        >
          <div className="hero-card-stack">
            <div className="hero-card hc-1">
              <div className="hc-icon" style={{ background: 'rgba(16,185,129,0.15)', color: '#10B981' }}>
                <Wheat size={20} />
              </div>
              <div>
                <div className="hc-name">PM-KISAN Yojana</div>
                <div className="hc-match">
                  <span className="hc-badge high">92% Match</span>
                </div>
              </div>
            </div>
            <div className="hero-card hc-2">
              <div className="hc-icon" style={{ background: 'rgba(59,130,246,0.15)', color: '#3B82F6' }}>
                <GraduationCap size={20} />
              </div>
              <div>
                <div className="hc-name">National Scholarship</div>
                <div className="hc-match">
                  <span className="hc-badge high">85% Match</span>
                </div>
              </div>
            </div>
            <div className="hero-card hc-3">
              <div className="hc-icon" style={{ background: 'rgba(245,158,11,0.15)', color: '#F59E0B' }}>
                <HeartPulse size={20} />
              </div>
              <div>
                <div className="hc-name">Ayushman Bharat</div>
                <div className="hc-match">
                  <span className="hc-badge medium">68% Match</span>
                </div>
              </div>
            </div>
          </div>
        </motion.div>
      </section>

      {/* ═══════ STATS BAR ═══════ */}
      <Section className="stats-section">
        <div className="stats-grid">
          <div className="stat-item">
            <div className="stat-number"><AnimatedCounter end={3420} suffix="+" /></div>
            <div className="stat-text">{language === 'hi' ? 'योजनाएं अनुक्रमित' : 'Schemes Indexed'}</div>
          </div>
          <div className="stat-divider" />
          <div className="stat-item">
            <div className="stat-number"><AnimatedCounter end={28} suffix="+" /></div>
            <div className="stat-text">{language === 'hi' ? 'राज्य कवर' : 'States Covered'}</div>
          </div>
          <div className="stat-divider" />
          <div className="stat-item">
            <div className="stat-number"><AnimatedCounter end={15} suffix="+" /></div>
            <div className="stat-text">{language === 'hi' ? 'श्रेणियां' : 'Categories'}</div>
          </div>
          <div className="stat-divider" />
          <div className="stat-item">
            <div className="stat-number" style={{ fontSize: 'inherit' }}>
              <Sparkles size={20} style={{ verticalAlign: '-3px', marginRight: 6 }} />
              AI
            </div>
            <div className="stat-text">{language === 'hi' ? 'ग्रोक LLaMA द्वारा' : 'Powered by Groq'}</div>
          </div>
        </div>
      </Section>

      {/* ═══════ HOW IT WORKS ═══════ */}
      <Section className="how-section" id="how-it-works">
        <div className="section-header">
          <h2>{language === 'hi' ? 'कैसे काम करता है' : 'How It Works'}</h2>
          <p>
            {language === 'hi'
              ? 'तीन आसान चरणों में अपनी पात्र योजनाएं खोजें'
              : 'Discover your eligible schemes in three simple steps'}
          </p>
        </div>
        <motion.div className="steps-grid" variants={stagger} initial="hidden" whileInView="visible" viewport={{ once: true }}>
          {steps.map((s, i) => (
            <motion.div key={i} className="step-card" variants={fadeUp} custom={i}>
              <div className="step-num">{s.num}</div>
              <div className="step-icon">{s.icon}</div>
              <h3>{s.title}</h3>
              <p>{s.desc}</p>
            </motion.div>
          ))}
        </motion.div>
      </Section>

      {/* ═══════ FEATURES ═══════ */}
      <Section className="features-section" id="features">
        <div className="section-header">
          <h2>{language === 'hi' ? 'प्रमुख विशेषताएं' : 'Key Features'}</h2>
          <p>
            {language === 'hi'
              ? 'सरकारी योजनाओं की खोज, पात्रता जांच, और आवेदन सहायता — सब एक जगह'
              : 'Scheme discovery, eligibility checks, and application assistance — all in one place'}
          </p>
        </div>
        <motion.div className="features-grid" variants={stagger} initial="hidden" whileInView="visible" viewport={{ once: true }}>
          {features.map((f, i) => (
            <motion.div key={i} className="feature-card" variants={fadeUp} custom={i}>
              <div className="feature-icon">{f.icon}</div>
              <h3>{f.title}</h3>
              <p>{f.desc}</p>
            </motion.div>
          ))}
        </motion.div>
      </Section>

      {/* ═══════ CATEGORIES ═══════ */}
      <Section className="categories-section" id="categories">
        <div className="section-header">
          <h2>{language === 'hi' ? 'योजना श्रेणियां' : 'Scheme Categories'}</h2>
          <p>
            {language === 'hi'
              ? 'विभिन्न क्षेत्रों में सरकारी योजनाएं ब्राउज़ करें'
              : 'Browse government schemes across various sectors'}
          </p>
        </div>
        <div className="categories-grid">
          {categories.map((c, i) => (
            <motion.div
              key={i}
              className="category-card"
              initial={{ opacity: 0, scale: 0.9 }}
              whileInView={{ opacity: 1, scale: 1 }}
              viewport={{ once: true }}
              transition={{ delay: i * 0.06 }}
              whileHover={{ y: -4, scale: 1.03 }}
              onClick={() => navigate('explore')}
            >
              <div className="category-icon" style={{ color: c.color, background: `${c.color}15` }}>
                {c.icon}
              </div>
              <span className="category-label">{c.label}</span>
            </motion.div>
          ))}
        </div>
      </Section>

      {/* ═══════ CTA ═══════ */}
      <Section className="cta-section">
        <div className="cta-card">
          <div className="cta-orb cta-orb-1" aria-hidden="true" />
          <div className="cta-orb cta-orb-2" aria-hidden="true" />
          <div className="cta-content">
            <Landmark size={32} className="cta-logo" />
            <h2>
              {language === 'hi'
                ? 'अभी अपनी पात्र योजनाएं खोजें'
                : 'Find Your Eligible Schemes Now'}
            </h2>
            <p>
              {language === 'hi'
                ? 'AI सलाहकार से बात करें और मिनटों में अपनी पात्र सरकारी योजनाएं जानें।'
                : 'Talk to our AI advisor and discover your eligible government schemes in minutes.'}
            </p>
            <button className="btn-hero-primary" onClick={() => navigate('advisor')}>
              {language === 'hi' ? 'AI सलाहकार से बात करें' : 'Talk to AI Advisor'}
              <ArrowRight size={18} />
            </button>
          </div>
        </div>
      </Section>
    </div>
  )
}
