/**
 * SchemeSarthi — AI Government Scheme Advisor
 * Complete React Frontend Application
 */

import { useState, useEffect, useRef, useCallback } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import {
  Send, FileText, ClipboardList, ExternalLink,
  Check, X, Shield, Search,
  Loader2, Sparkles,
  CheckCircle, AlertCircle, Lightbulb, ArrowRight,
  MessageCircleQuestion, Bot, User, Landmark,
  MapPin, Wheat, Home, HeartPulse, GraduationCap,
  Briefcase, Wallet, PiggyBank, ShieldCheck, Zap,
  Users, Banknote, Hammer, UserSquare2, Sun, Target,
  Tag,
} from 'lucide-react'
import { api } from './api'
import './App.css'

/* ================================================================
   Helpers
   ================================================================ */

let _msgId = 0
const msg = (type, content, questionData = null) => ({
  id: ++_msgId,
  type,
  content,
  questionData,
})

const categoryIcons = {
  agriculture: Wheat,
  housing: Home,
  health: HeartPulse,
  education: GraduationCap,
  employment: Briefcase,
  business: Wallet,
  savings: PiggyBank,
  insurance: ShieldCheck,
  energy: Zap,
  pension: UserSquare2,
  financial_inclusion: Banknote,
  artisan: Hammer,
  women: Users,
  solar: Sun,
  internship: Target,
}

const CategoryIcon = ({ tag, size = 16, className }) => {
  const Icon = categoryIcons[tag] || Tag
  return <Icon size={size} className={className} aria-hidden="true" />
}

const eligLevel = (score) =>
  score >= 70 ? 'high' : score >= 40 ? 'medium' : 'low'

/* ================================================================
   Header
   ================================================================ */

function Header({ language, onLang, status }) {
  return (
    <header className="header">
      <div className="header-inner">
        <div className="header-brand">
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
        </div>
      </div>
    </header>
  )
}

/* ================================================================
   Typing Indicator
   ================================================================ */

function TypingIndicator() {
  return (
    <div className="chat-message bot">
      <div className="message-avatar" aria-hidden="true">
        <Landmark size={14} />
      </div>
      <div className="message-bubble">
        <div className="typing-indicator">
          <div className="typing-dot" />
          <div className="typing-dot" />
          <div className="typing-dot" />
        </div>
      </div>
    </div>
  )
}

/* ================================================================
   Chat Message
   ================================================================ */

function ChatMessage({ message, active, onAnswer, language }) {
  const [multi, setMulti] = useState([])

  const toggleMulti = (val) => {
    if (val === 'none') return setMulti([])
    setMulti((p) =>
      p.includes(val) ? p.filter((v) => v !== val) : [...p.filter((v) => v !== 'none'), val]
    )
  }

  const submitMulti = () => {
    const vals = multi.length > 0 ? multi : ['none']
    const labels =
      multi.length > 0
        ? message.questionData.options
            .filter((o) => multi.includes(o.value))
            .map((o) => o.label)
            .join(', ')
        : language === 'hi'
          ? 'इनमें से कोई नहीं'
          : 'None'
    onAnswer(vals, labels)
  }

  const q = message.questionData
  return (
    <motion.div
      className={`chat-message ${message.type}`}
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
    >
      <div className="message-avatar" aria-hidden="true">
        {message.type === 'bot' ? <Landmark size={14} /> : <User size={14} />}
      </div>
      <div className="message-bubble">
        <div style={{ whiteSpace: 'pre-line' }}>{message.content}</div>

        {active && q && (
          <>
            {/* Single choice */}
            {q.type === 'choice' && (
              <div className="quick-replies">
                {q.options.map((o) => (
                  <button
                    key={String(o.value)}
                    className="quick-reply-btn"
                    onClick={() => onAnswer(o.value, o.label)}
                  >
                    {o.label}
                  </button>
                ))}
              </div>
            )}

            {/* Dropdown select */}
            {q.type === 'select' && (
              <select
                className="state-select"
                defaultValue=""
                onChange={(e) => {
                  if (!e.target.value) return
                  const opt = q.options.find((o) => o.value === e.target.value)
                  onAnswer(e.target.value, opt?.label || e.target.value)
                }}
              >
                <option value="" disabled>
                  {language === 'hi' ? '— चुनें —' : '— Select —'}
                </option>
                {q.options.map((o) => (
                  <option key={o.value} value={o.value}>
                    {o.label}
                  </option>
                ))}
              </select>
            )}

            {/* Multi-choice */}
            {q.type === 'multi_choice' && (
              <div>
                <div className="quick-replies">
                  {q.options.map((o) => (
                    <button
                      key={String(o.value)}
                      className={`quick-reply-btn ${multi.includes(o.value) ? 'selected' : ''}`}
                      onClick={() => toggleMulti(o.value)}
                    >
                      {multi.includes(o.value) && (
                        <Check size={14} style={{ marginRight: 4 }} />
                      )}
                      {o.label}
                    </button>
                  ))}
                </div>
                <button
                  className="btn btn-primary"
                  style={{ marginTop: 12, width: '100%' }}
                  onClick={submitMulti}
                >
                  {language === 'hi' ? 'आगे बढ़ें' : 'Continue'}{' '}
                  <ArrowRight size={16} />
                </button>
              </div>
            )}
          </>
        )}
      </div>
    </motion.div>
  )
}

/* ================================================================
   Chat Panel
   ================================================================ */

function ChatPanel({
  messages,
  currentQuestion,
  isTyping,
  onAnswer,
  onSend,
  language,
  step,
  totalSteps,
  done,
  inputValue,
  setInputValue,
}) {
  const endRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, isTyping])

  const submit = (e) => {
    e.preventDefault()
    if (!inputValue.trim()) return
    onSend(inputValue.trim())
    setInputValue('')
  }

  const showText =
    done ||
    (currentQuestion &&
      (currentQuestion.type === 'text' || currentQuestion.type === 'number'))

  return (
    <div className="chat-panel">
      <div className="chat-container">
        {/* Header */}
        <div className="chat-header">
          <div className="chat-header-avatar" aria-hidden="true">
            <Landmark size={16} />
          </div>
          <div className="chat-header-info">
            <h3>
              {language === 'hi' ? 'योजना सलाहकार' : 'Scheme Advisor'}
            </h3>
            <span>● {language === 'hi' ? 'ऑनलाइन' : 'Online'}</span>
          </div>
        </div>

        {/* Progress */}
        {!done && (
          <div className="progress-bar-container">
            <div className="progress-bar-label">
              <span>{language === 'hi' ? 'प्रोफ़ाइल' : 'Profile'}</span>
              <span>{Math.round((step / totalSteps) * 100)}%</span>
            </div>
            <div className="progress-bar">
              <div
                className="progress-bar-fill"
                style={{ width: `${(step / totalSteps) * 100}%` }}
              />
            </div>
          </div>
        )}

        {/* Messages */}
        <div className="chat-messages">
          {messages.map((m, idx) => (
            <ChatMessage
              key={m.id}
              message={m}
              active={
                !done &&
                m.questionData !== null &&
                idx === messages.length - 1 &&
                !isTyping
              }
              onAnswer={onAnswer}
              language={language}
            />
          ))}
          {isTyping && <TypingIndicator />}
          <div ref={endRef} />
        </div>

        {/* Input */}
        <form className="chat-input-area" onSubmit={submit}>
          <input
            ref={inputRef}
            className="chat-input"
            type={currentQuestion?.type === 'number' ? 'number' : 'text'}
            min={currentQuestion?.min}
            max={currentQuestion?.max}
            placeholder={
              showText
                ? currentQuestion?.placeholder ||
                  (done
                    ? language === 'hi'
                      ? 'कोई प्रश्न पूछें...'
                      : 'Ask a question...'
                    : language === 'hi'
                      ? 'अपना उत्तर टाइप करें...'
                      : 'Type your answer...')
                : language === 'hi'
                  ? 'ऊपर विकल्प चुनें'
                  : 'Select an option above'
            }
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            disabled={!showText}
          />
          <button
            type="submit"
            className="chat-send-btn"
            disabled={!inputValue.trim() || !showText}
          >
            <Send size={18} />
          </button>
        </form>
      </div>
    </div>
  )
}

/* ================================================================
   Welcome Screen
   ================================================================ */

function WelcomeScreen({ language }) {
  const features =
    language === 'hi'
      ? [
          { icon: <Search size={18} />, text: 'AI-पावर्ड योजना खोज' },
          { icon: <Shield size={18} />, text: 'पात्रता स्कोरिंग' },
          { icon: <ClipboardList size={18} />, text: 'दस्तावेज़ चेकलिस्ट' },
          { icon: <FileText size={18} />, text: 'फॉर्म भरने की सहायता' },
        ]
      : [
          { icon: <Search size={18} />, text: 'AI-Powered Scheme Discovery' },
          { icon: <Shield size={18} />, text: 'Eligibility Scoring' },
          {
            icon: <ClipboardList size={18} />,
            text: 'Document Checklist',
          },
          { icon: <FileText size={18} />, text: 'Form-Filling Assistance' },
        ]

  return (
    <div className="welcome-screen">
      <motion.div
        className="welcome-icon"
        initial={{ scale: 0 }}
        animate={{ scale: 1 }}
        transition={{ type: 'spring', stiffness: 200, damping: 10 }}
        aria-hidden="true"
      >
        <Landmark size={28} strokeWidth={2.2} />
      </motion.div>
      <motion.h2
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.2 }}
      >
        {language === 'hi' ? 'आपकी योजनाएं खोजें' : 'Discover Your Schemes'}
      </motion.h2>
      <motion.p
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.3 }}
      >
        {language === 'hi'
          ? 'बाईं ओर चैट में कुछ सवालों का जवाब दें और हम आपके लिए सबसे उपयुक्त सरकारी योजनाएं खोज लेंगे।'
          : "Answer a few questions in the chat to discover government schemes you're eligible for. Powered by AI + data.gov.in + ChromaDB."}
      </motion.p>
      <motion.div
        className="welcome-features"
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        transition={{ delay: 0.4 }}
      >
        {features.map((f, i) => (
          <motion.div
            key={i}
            className="welcome-feature"
            initial={{ opacity: 0, x: -10 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.5 + i * 0.1 }}
          >
            <span className="welcome-feature-icon">{f.icon}</span>
            <span>{f.text}</span>
          </motion.div>
        ))}
      </motion.div>
    </div>
  )
}

/* ================================================================
   Profile Summary
   ================================================================ */

function ProfileSummary({ profile, language }) {
  const fields = [
    { key: 'name', label: language === 'hi' ? 'नाम' : 'Name' },
    { key: 'age', label: language === 'hi' ? 'उम्र' : 'Age' },
    { key: 'gender', label: language === 'hi' ? 'लिंग' : 'Gender' },
    { key: 'state', label: language === 'hi' ? 'राज्य' : 'State' },
    { key: 'area', label: language === 'hi' ? 'क्षेत्र' : 'Area' },
    { key: 'occupation', label: language === 'hi' ? 'पेशा' : 'Occupation' },
    {
      key: 'income',
      label: language === 'hi' ? 'आय' : 'Income',
      fmt: (v) => `₹${Number(v).toLocaleString('en-IN')}`,
    },
    { key: 'education', label: language === 'hi' ? 'शिक्षा' : 'Education' },
    { key: 'category', label: language === 'hi' ? 'वर्ग' : 'Category' },
  ]

  return (
    <motion.div
      className="profile-summary"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
    >
      <h3>
        <Users size={18} style={{ marginRight: 8 }} />
        {language === 'hi' ? 'आपकी प्रोफ़ाइल' : 'Your Profile'}
      </h3>
      <div className="profile-grid">
        {fields.map((f) => {
          const v = profile[f.key]
          if (!v && v !== 0) return null
          return (
            <div key={f.key} className="profile-item">
              <div className="profile-item-label">{f.label}</div>
              <div className="profile-item-value">
                {f.fmt ? f.fmt(v) : String(v).replace(/_/g, ' ')}
              </div>
            </div>
          )
        })}
      </div>
    </motion.div>
  )
}

/* ================================================================
   Scheme Card
   ================================================================ */

function SchemeCard({ scheme, language, onChecklist, onFormAssist, index }) {
  const level = eligLevel(scheme.eligibility_score)

  return (
    <motion.div
      className="scheme-card"
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: index * 0.08 }}
    >
      <div className="scheme-card-header">
        <div className="scheme-card-title-row">
          <span className="scheme-card-icon" aria-hidden="true">
            <CategoryIcon tag={scheme.category_tag} size={18} />
          </span>
          <div>
            <div className="scheme-card-title">{scheme.name}</div>
            <div className="scheme-card-ministry">{scheme.ministry}</div>
          </div>
        </div>
        <div className={`eligibility-badge ${level}`}>
          {scheme.eligibility_score}%{' '}
          {language === 'hi' ? 'पात्र' : 'Match'}
        </div>
      </div>

      <div className="scheme-card-desc">{scheme.description}</div>

      {scheme.benefits && (
        <div className="scheme-card-benefits">
          <h4>{language === 'hi' ? 'लाभ' : 'Benefits'}</h4>
          <p>{scheme.benefits}</p>
        </div>
      )}

      {scheme.eligibility_reasons?.length > 0 && (
        <div className="scheme-card-reasons">
          <h4>
            {language === 'hi' ? 'पात्रता कारण' : 'Why You Qualify'}
          </h4>
          {scheme.eligibility_reasons.map((r, i) => (
            <div key={i} className="reason-item">
              <CheckCircle size={14} className="reason-icon" aria-hidden="true" />
              <span>{r}</span>
            </div>
          ))}
        </div>
      )}

      {scheme.disqualifiers?.length > 0 && (
        <div className="scheme-card-reasons">
          <h4 style={{ color: 'var(--warning)' }}>
            {language === 'hi' ? 'ध्यान दें' : 'Notes'}
          </h4>
          {scheme.disqualifiers.map((d, i) => (
            <div key={i} className="reason-item">
              <AlertCircle
                size={14}
                style={{
                  color: 'var(--warning)',
                  flexShrink: 0,
                  marginTop: 2,
                }}
                aria-hidden="true"
              />
              <span>{d}</span>
            </div>
          ))}
        </div>
      )}

      <div className="scheme-card-tags">
        <span className="tag">{scheme.category_tag}</span>
        {scheme.data_sources?.map((s, i) => (
          <span key={i} className="tag source">
            {s}
          </span>
        ))}
      </div>

      <div className="scheme-card-actions">
        {scheme.application_url && (
          <a
            href={scheme.application_url}
            target="_blank"
            rel="noopener noreferrer"
            className="btn btn-saffron"
          >
            <ExternalLink size={16} />
            {language === 'hi' ? 'आवेदन करें' : 'Apply Now'}
          </a>
        )}
        <button
          className="btn btn-secondary"
          onClick={() => onChecklist(scheme.scheme_id)}
        >
          <ClipboardList size={16} />
          {language === 'hi' ? 'दस्तावेज़' : 'Checklist'}
        </button>
        <button
          className="btn btn-secondary"
          onClick={() => onFormAssist(scheme.scheme_id)}
        >
          <FileText size={16} />
          {language === 'hi' ? 'फॉर्म' : 'Form Help'}
        </button>
      </div>
    </motion.div>
  )
}

/* ================================================================
   Checklist Modal
   ================================================================ */

function ChecklistModal({ data, language, onClose }) {
  const [checked, setChecked] = useState({})
  const toggle = (i) => setChecked((p) => ({ ...p, [i]: !p[i] }))
  const done = Object.values(checked).filter(Boolean).length

  return (
    <motion.div
      className="checklist-modal"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
    >
      <div className="checklist-overlay" onClick={onClose} />
      <motion.div
        className="checklist-content"
        initial={{ scale: 0.9, y: 20 }}
        animate={{ scale: 1, y: 0 }}
        exit={{ scale: 0.9, y: 20 }}
      >
        <div className="checklist-header">
          <h3>
            <ClipboardList size={18} aria-hidden="true" style={{ marginRight: 6, verticalAlign: '-3px' }} />
            {data.scheme_name} —{' '}
            {language === 'hi' ? 'दस्तावेज़ चेकलिस्ट' : 'Document Checklist'}
          </h3>
          <button className="close-btn" onClick={onClose} aria-label="Close dialog">
            <X size={16} />
          </button>
        </div>
        <div className="checklist-body">
          <div
            style={{
              marginBottom: 16,
              fontSize: '0.875rem',
              color: 'var(--text-muted)',
            }}
          >
            {done}/{data.total_documents}{' '}
            {language === 'hi' ? 'तैयार' : 'ready'}
          </div>

          {data.checklist.map((item, i) => (
            <div
              key={i}
              className={`checklist-item ${checked[i] ? 'checked' : ''}`}
              onClick={() => toggle(i)}
            >
              <div className="checklist-checkbox">
                {checked[i] && <Check size={14} />}
              </div>
              <div>
                <div className="checklist-doc-name">{item.document}</div>
                <div className="checklist-doc-source">
                  📍 {item.where_to_get}
                </div>
                {item.likely_available && (
                  <div className="checklist-doc-available">
                    ✅{' '}
                    {language === 'hi'
                      ? 'आपके पास संभवतः है'
                      : 'You likely have this'}
                  </div>
                )}
              </div>
            </div>
          ))}

          {data.guidance && (
            <div
              style={{
                marginTop: 16,
                padding: 16,
                background: 'var(--surface)',
                borderRadius: 'var(--radius-md)',
                border: '1px solid var(--glass-border)',
                fontSize: '0.875rem',
                color: 'var(--text-secondary)',
                whiteSpace: 'pre-line',
              }}
            >
              <h4
                style={{
                  color: 'var(--primary-light)',
                  marginBottom: 8,
                  display: 'flex',
                  alignItems: 'center',
                  gap: 6,
                }}
              >
                <Lightbulb size={14} aria-hidden="true" />
                {language === 'hi' ? 'मार्गदर्शन' : 'Guidance'}
              </h4>
              {data.guidance}
            </div>
          )}
        </div>
      </motion.div>
    </motion.div>
  )
}

/* ================================================================
   Form Assist Modal
   ================================================================ */

function FormAssistModal({ data, language, onClose }) {
  return (
    <motion.div
      className="form-assist-modal"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
    >
      <div className="checklist-overlay" onClick={onClose} />
      <motion.div
        className="form-assist-content"
        initial={{ scale: 0.9, y: 20 }}
        animate={{ scale: 1, y: 0 }}
        exit={{ scale: 0.9, y: 20 }}
      >
        <div className="checklist-header">
          <h3>
            📝 {data.scheme_name} —{' '}
            {language === 'hi' ? 'फॉर्म सहायता' : 'Form Assistance'}
          </h3>
          <button className="close-btn" onClick={onClose}>
            <X size={16} />
          </button>
        </div>
        <div className="checklist-body">
          {data.application_url && (
            <a
              href={data.application_url}
              target="_blank"
              rel="noopener noreferrer"
              className="btn btn-saffron"
              style={{ marginBottom: 16, display: 'inline-flex' }}
            >
              <ExternalLink size={16} />
              {language === 'hi'
                ? 'आवेदन पोर्टल खोलें'
                : 'Open Application Portal'}
            </a>
          )}

          {data.form_fields?.map((field, i) => (
            <div key={i} className="form-field-card">
              <div className="form-field-name">
                {i + 1}. {field.field}
              </div>
              <div className="form-hint">
                <Lightbulb
                  size={14}
                  className="form-hint-icon"
                  style={{ color: 'var(--accent)' }}
                />
                <span>{field.hint}</span>
              </div>
              {field.common_mistake && (
                <div className="form-warning">
                  <AlertCircle size={13} aria-hidden="true" style={{ verticalAlign: '-2px', marginRight: 4 }} />
                  {field.common_mistake}
                </div>
              )}
              {field.suggested_value && (
                <div className="form-suggestion">
                  <Sparkles size={13} aria-hidden="true" style={{ verticalAlign: '-2px', marginRight: 4 }} />
                  {language === 'hi' ? 'सुझाव:' : 'Suggested:'}{' '}
                  {field.suggested_value}
                </div>
              )}
            </div>
          ))}

          {data.assistance && (
            <div
              style={{
                marginTop: 16,
                padding: 16,
                background: 'var(--surface)',
                borderRadius: 'var(--radius-md)',
                border: '1px solid var(--glass-border)',
                fontSize: '0.875rem',
                color: 'var(--text-secondary)',
                whiteSpace: 'pre-line',
              }}
            >
              <h4
                style={{
                  color: 'var(--primary-light)',
                  marginBottom: 8,
                  display: 'flex',
                  alignItems: 'center',
                  gap: 6,
                }}
              >
                <ClipboardList size={14} aria-hidden="true" />
                {language === 'hi'
                  ? 'विस्तृत सहायता'
                  : 'Detailed Guidance'}
              </h4>
              {data.assistance}
            </div>
          )}
        </div>
      </motion.div>
    </motion.div>
  )
}

/* ================================================================
   Ask Agent Panel — Free-form Q&A about schemes
   ================================================================ */

function AskAgentPanel({ language, profile }) {
  const [agentMessages, setAgentMessages] = useState([
    {
      id: 1,
      role: 'agent',
      text:
        language === 'hi'
          ? 'नमस्ते। मैं SchemeSarthi AI हूँ। किसी भी सरकारी योजना, सब्सिडी, या कल्याणकारी कार्यक्रम के बारे में पूछें।\n\nउदाहरण:\n• "PM Kisan के लिए कौन पात्र है?"\n• "छात्रों के लिए कौन सी योजनाएं हैं?"\n• "आयुष्मान भारत में कैसे आवेदन करें?"'
          : 'Hello. I\'m SchemeSarthi AI. Ask about any government scheme, subsidy, or welfare program.\n\nExamples:\n• "Who is eligible for PM Kisan?"\n• "What schemes are available for students?"\n• "How to apply for Ayushman Bharat?"\n• "What subsidies can I get for housing?"',
    },
  ])
  const [agentInput, setAgentInput] = useState('')
  const [agentLoading, setAgentLoading] = useState(false)
  const endRef = useRef(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [agentMessages, agentLoading])

  const askQuestion = async (e) => {
    e.preventDefault()
    const q = agentInput.trim()
    if (!q || agentLoading) return

    setAgentInput('')
    setAgentMessages((prev) => [
      ...prev,
      { id: Date.now(), role: 'user', text: q },
    ])
    setAgentLoading(true)

    try {
      const res = await api.askAgent(q, profile, language)
      setAgentMessages((prev) => [
        ...prev,
        {
          id: Date.now() + 1,
          role: 'agent',
          text: res.answer,
          related: res.related_schemes,
          sources: res.sources_used,
        },
      ])
    } catch {
      setAgentMessages((prev) => [
        ...prev,
        {
          id: Date.now() + 1,
          role: 'agent',
          text:
            language === 'hi'
              ? 'क्षमा करें, उत्तर देने में समस्या हुई। कृपया पुनः प्रयास करें।'
              : 'Sorry, I had trouble answering. Please try again.',
        },
      ])
    }
    setAgentLoading(false)
  }

  const suggestedQuestions =
    language === 'hi'
      ? [
          'छात्रों के लिए कौन सी योजनाएं हैं?',
          'PM Kisan के लिए कैसे आवेदन करें?',
          'महिलाओं के लिए सब्सिडी योजनाएं',
          'आयुष्मान भारत में पात्रता क्या है?',
        ]
      : [
          'What schemes are available for students?',
          'How to apply for PM Kisan?',
          'Subsidies for women entrepreneurs',
          'Am I eligible for Ayushman Bharat?',
        ]

  return (
    <div className="ask-agent-panel">
      <div className="ask-agent-header">
        <Bot size={20} />
        <div>
          <h3>{language === 'hi' ? 'AI एजेंट से पूछें' : 'Ask the AI Agent'}</h3>
          <span>
            {language === 'hi'
              ? 'किसी भी सरकारी योजना के बारे में पूछें'
              : 'Ask about any government scheme or subsidy'}
          </span>
        </div>
      </div>

      <div className="ask-agent-messages">
        {agentMessages.map((m) => (
          <div key={m.id} className={`ask-msg ${m.role}`}>
            <div className="ask-msg-avatar" aria-hidden="true">
              {m.role === 'agent' ? <Landmark size={14} /> : <User size={14} />}
            </div>
            <div className="ask-msg-bubble">
              <div style={{ whiteSpace: 'pre-line' }}>{m.text}</div>

              {m.related && m.related.length > 0 && (
                <div className="ask-related-schemes">
                  <div className="ask-related-title">
                    {language === 'hi' ? 'संबंधित योजनाएं' : 'Related schemes'}
                  </div>
                  {m.related.map((s) => (
                    <div key={s.scheme_id} className="ask-related-item">
                      <span className="ask-related-name">
                        <CategoryIcon tag={s.category_tag} size={12} />
                        <span style={{ marginLeft: 6 }}>{s.name}</span>
                      </span>
                      <div className="ask-related-meta">
                        {s.eligibility_score != null && (
                          <span
                            className={`ask-elig-badge ${eligLevel(s.eligibility_score)}`}
                          >
                            {s.eligibility_score}% {language === 'hi' ? 'पात्र' : 'match'}
                          </span>
                        )}
                        {s.application_url && (
                          <a
                            href={s.application_url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="ask-apply-link"
                          >
                            <ExternalLink size={12} />
                            {language === 'hi' ? 'आवेदन' : 'Apply'}
                          </a>
                        )}
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {m.sources && (
                <div className="ask-sources">
                  {m.sources.chromadb && <span className="ask-source-tag">ChromaDB</span>}
                  {m.sources.local_db && <span className="ask-source-tag">Local DB</span>}
                  {m.sources.llm && <span className="ask-source-tag">Groq AI</span>}
                </div>
              )}
            </div>
          </div>
        ))}

        {agentLoading && (
          <div className="ask-msg agent">
            <div className="ask-msg-avatar" aria-hidden="true">
              <Landmark size={14} />
            </div>
            <div className="ask-msg-bubble">
              <div className="typing-indicator">
                <div className="typing-dot" />
                <div className="typing-dot" />
                <div className="typing-dot" />
              </div>
            </div>
          </div>
        )}
        <div ref={endRef} />
      </div>

      {agentMessages.length <= 1 && !agentLoading && (
        <div className="ask-suggestions">
          {suggestedQuestions.map((q, i) => (
            <button
              key={i}
              className="ask-suggestion-btn"
              onClick={() => {
                setAgentInput(q)
              }}
            >
              <Sparkles size={12} /> {q}
            </button>
          ))}
        </div>
      )}

      <form className="ask-agent-input-area" onSubmit={askQuestion}>
        <input
          className="ask-agent-input"
          placeholder={
            language === 'hi'
              ? 'किसी भी योजना के बारे में पूछें...'
              : 'Ask about any scheme, subsidy, or benefit...'
          }
          value={agentInput}
          onChange={(e) => setAgentInput(e.target.value)}
          disabled={agentLoading}
        />
        <button
          type="submit"
          className="ask-agent-send"
          disabled={!agentInput.trim() || agentLoading}
        >
          {agentLoading ? <Loader2 size={18} className="spin" /> : <Send size={18} />}
        </button>
      </form>
    </div>
  )
}

/* ================================================================
   Results Panel
   ================================================================ */

function ResultsPanel({
  results,
  profile,
  language,
  loading,
  onChecklist,
  onFormAssist,
}) {
  if (loading) {
    return (
      <div className="results-panel">
        <div className="loading-container">
          <div className="loading-spinner" />
          <div className="loading-text">
            {language === 'hi'
              ? 'योजनाएं खोज रहे हैं...'
              : 'Finding eligible schemes...'}
          </div>
        </div>
      </div>
    )
  }

  if (!results) return null

  return (
    <div className="results-panel">
      <ProfileSummary profile={profile} language={language} />

      <div className="results-header">
        <h2>
          {language === 'hi' ? 'आपकी पात्र योजनाएं' : 'Your Eligible Schemes'}
        </h2>
        <p>
          {language === 'hi'
            ? `${results.total_schemes_analyzed} योजनाओं का विश्लेषण • ${results.eligible_count} पात्र`
            : `${results.total_schemes_analyzed} schemes analyzed • ${results.eligible_count} eligible`}
        </p>
      </div>

      <div className="results-stats">
        <div className="stat-card">
          <div className="stat-value">{results.eligible_count}</div>
          <div className="stat-label">
            {language === 'hi' ? 'पात्र योजनाएं' : 'Eligible'}
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{results.total_schemes_analyzed}</div>
          <div className="stat-label">
            {language === 'hi' ? 'कुल विश्लेषित' : 'Analyzed'}
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-value">
            {[
              results.data_sources_used?.chromadb && 'AI',
              results.data_sources_used?.data_gov_in && 'Gov',
              results.data_sources_used?.negd_api && 'NeGD',
            ]
              .filter(Boolean)
              .join('+') || 'Local'}
          </div>
          <div className="stat-label">
            {language === 'hi' ? 'डेटा स्रोत' : 'Sources'}
          </div>
        </div>
      </div>

      {results.eligible_schemes.length === 0 ? (
        <div className="empty-state">
          <div className="empty-state-icon" aria-hidden="true">
            <Search size={40} />
          </div>
          <p>
            {language === 'hi'
              ? 'कोई पात्र योजना नहीं मिली।'
              : 'No eligible schemes found.'}
          </p>
        </div>
      ) : (
        results.eligible_schemes.map((s, i) => (
          <SchemeCard
            key={s.scheme_id}
            scheme={s}
            language={language}
            onChecklist={onChecklist}
            onFormAssist={onFormAssist}
            index={i}
          />
        ))
      )}
    </div>
  )
}

/* ================================================================
   ★  Main App  ★
   ================================================================ */

export default function App() {
  /* ---------- state ---------- */
  const [language, setLanguage] = useState('en')
  const [step, setStep] = useState(0)
  const [totalSteps, setTotalSteps] = useState(13)
  const [profile, setProfile] = useState({})
  const profileRef = useRef({})
  const [done, setDone] = useState(false) // profiling complete
  const [messages, setMessages] = useState([])
  const [isTyping, setIsTyping] = useState(false)
  const [curQ, setCurQ] = useState(null) // current question
  const [input, setInput] = useState('')
  const [results, setResults] = useState(null)
  const [matching, setMatching] = useState(false)
  const [checklist, setChecklist] = useState(null)
  const [formAssist, setFormAssist] = useState(null)
  const [status, setStatus] = useState('checking')
  const [rightTab, setRightTab] = useState('results') // 'results' | 'ask'

  /* ---------- profile helpers ---------- */
  const updateProfile = useCallback((field, value) => {
    setProfile((prev) => {
      const next = { ...prev, [field]: value }
      profileRef.current = next
      return next
    })
  }, [])

  /* ---------- message helpers ---------- */
  const addBot = useCallback(
    (text, qData = null) =>
      setMessages((p) => [...p, msg('bot', text, qData)]),
    []
  )
  const addUser = useCallback(
    (text) => setMessages((p) => [...p, msg('user', text)]),
    []
  )

  /* ---------- backend health ---------- */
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

  /* ---------- load total steps ---------- */
  useEffect(() => {
    api.getTotalSteps().then((d) => setTotalSteps(d.total_steps)).catch(() => {})
  }, [])

  /* ---------- init ---------- */
  useEffect(() => {
    setMessages([
      msg(
        'bot',
        "Welcome. I'm SchemeSarthi, your assistant for finding government schemes you're eligible for. Answer a few questions and I'll find the best matches for you."
      ),
    ])
    const t = setTimeout(() => loadQuestion(0, 'en'), 800)
    return () => clearTimeout(t)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  /* ---------- load question ---------- */
  const loadQuestion = async (s, lang, latestProfile = null) => {
    setIsTyping(true)
    await new Promise((r) => setTimeout(r, 600))

    try {
      const q = await api.getQuestion(s, lang)
      if (q.done) {
        setDone(true)
        setMatching(true)
        addBot(
          lang === 'hi'
            ? 'बहुत अच्छा। आपकी प्रोफ़ाइल पूरी हो गई है। मैं आपके लिए सबसे उपयुक्त सरकारी योजनाएं खोज रहा हूँ…'
            : "Great. Your profile is complete. I'm now finding the best government schemes for you…"
        )
        setIsTyping(false)
        doMatch(lang, latestProfile || profileRef.current)
        return
      }
      setCurQ(q)
      addBot(q.question, q)
    } catch {
      addBot(
        'Could not load question. Make sure the backend is running on port 8000.\n\nRun: cd backend && python main.py'
      )
    }
    setIsTyping(false)
  }

  /* ---------- handle answer ---------- */
  const handleAnswer = async (answer, displayText) => {
    if (done) return
    const activeQ = curQ
    if (!activeQ) return

    addUser(displayText || String(answer))
    setCurQ(null)
    setIsTyping(true)

    try {
      const res = await api.validateAnswer(step, answer)

      if (res.valid) {
        let lang = language
        if (activeQ.field === 'language') {
          lang = res.value
          setLanguage(res.value)
        }

        updateProfile(activeQ.field, res.value)
        const nextStep = step + 1
        setStep(nextStep)

        // Build the latest profile for passing forward
        const latestProfile = { ...profileRef.current, [activeQ.field]: res.value }
        profileRef.current = latestProfile

        await loadQuestion(nextStep, lang, latestProfile)
      } else {
        setIsTyping(false)
        addBot(`${res.error}\n\n${activeQ.question}`, activeQ)
        setCurQ(activeQ)
      }
    } catch {
      setIsTyping(false)
      addBot('Error validating answer. Please try again.')
      setCurQ(activeQ)
    }
  }

  /* ---------- text input (during profiling & post-profiling chat) ---------- */
  const handleSend = async (text) => {
    if (done) {
      addUser(text)
      setIsTyping(true)
      try {
        const res = await api.chat(text, profileRef.current, language, {})
        addBot(res.response)
      } catch {
        addBot(
          language === 'hi'
            ? 'क्षमा करें, उत्तर नहीं मिल सका।'
            : "Sorry, I couldn't process your message."
        )
      }
      setIsTyping(false)
      return
    }

    if (curQ) {
      const val = curQ.type === 'number' ? parseInt(text, 10) : text
      handleAnswer(val, text)
    }
  }

  /* ---------- match schemes ---------- */
  const doMatch = async (lang, profileData) => {
    setMatching(true)
    try {
      const r = await api.matchSchemes(profileData)
      setResults(r)
      addBot(
        r.eligible_count > 0
          ? lang === 'hi'
            ? `मैंने ${r.total_schemes_analyzed} योजनाओं का विश्लेषण किया और ${r.eligible_count} योजनाएं आपके लिए पात्र पाईं। दाईं ओर अपनी पात्र योजनाएं देखें।`
            : `I analyzed ${r.total_schemes_analyzed} schemes and found ${r.eligible_count} you're eligible for. Check your eligible schemes on the right panel.`
          : lang === 'hi'
            ? 'दुर्भाग्यवश, कोई पात्र योजना नहीं मिली।'
            : 'Unfortunately, no eligible schemes found for your profile.'
      )
    } catch {
      addBot(
        'Error matching schemes. Make sure the backend is running.'
      )
    }
    setMatching(false)
  }

  /* ---------- modal handlers ---------- */
  const openChecklist = async (schemeId) => {
    try {
      const d = await api.getChecklist(schemeId, profileRef.current)
      setChecklist(d)
    } catch {
      /* ignore */
    }
  }

  const openFormAssist = async (schemeId) => {
    try {
      const d = await api.getFormAssist(schemeId, profileRef.current)
      setFormAssist(d)
    } catch {
      /* ignore */
    }
  }

  /* ---------- render ---------- */
  return (
    <>
      <Header language={language} onLang={setLanguage} status={status} />

      <main className="app-layout">
        <ChatPanel
          messages={messages}
          currentQuestion={curQ}
          isTyping={isTyping}
          onAnswer={handleAnswer}
          onSend={handleSend}
          language={language}
          step={step}
          totalSteps={totalSteps}
          done={done}
          inputValue={input}
          setInputValue={setInput}
        />

        <AnimatePresence mode="wait">
          {done ? (
            <motion.div
              key="results-area"
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: 20 }}
              style={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column' }}
            >
              {/* Tab Switcher */}
              <div className="right-tab-bar">
                <button
                  className={`right-tab-btn ${rightTab === 'results' ? 'active' : ''}`}
                  onClick={() => setRightTab('results')}
                >
                  <Shield size={16} />
                  {language === 'hi' ? 'योजनाएं' : 'Schemes'}
                  {results && (
                    <span className="right-tab-count">{results.eligible_count}</span>
                  )}
                </button>
                <button
                  className={`right-tab-btn ${rightTab === 'ask' ? 'active' : ''}`}
                  onClick={() => setRightTab('ask')}
                >
                  <MessageCircleQuestion size={16} />
                  {language === 'hi' ? 'AI से पूछें' : 'Ask Agent'}
                </button>
              </div>

              {rightTab === 'results' ? (
                <ResultsPanel
                  results={results}
                  profile={profile}
                  language={language}
                  loading={matching}
                  onChecklist={openChecklist}
                  onFormAssist={openFormAssist}
                />
              ) : (
                <AskAgentPanel
                  language={language}
                  profile={profileRef.current}
                />
              )}
            </motion.div>
          ) : (
            <motion.div
              key="welcome-area"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              style={{ flex: 1, minWidth: 0, display: 'flex', flexDirection: 'column' }}
            >
              {/* Pre-profiling: show Ask Agent tab too */}
              <div className="right-tab-bar">
                <button
                  className={`right-tab-btn ${rightTab === 'results' ? 'active' : ''}`}
                  onClick={() => setRightTab('results')}
                >
                  <Sparkles size={16} />
                  {language === 'hi' ? 'स्वागत' : 'Welcome'}
                </button>
                <button
                  className={`right-tab-btn ${rightTab === 'ask' ? 'active' : ''}`}
                  onClick={() => setRightTab('ask')}
                >
                  <MessageCircleQuestion size={16} />
                  {language === 'hi' ? 'AI से पूछें' : 'Ask Agent'}
                </button>
              </div>

              {rightTab === 'ask' ? (
                <AskAgentPanel language={language} profile={null} />
              ) : (
                <WelcomeScreen language={language} />
              )}
            </motion.div>
          )}
        </AnimatePresence>
      </main>

      <AnimatePresence>
        {checklist && (
          <ChecklistModal
            data={checklist}
            language={language}
            onClose={() => setChecklist(null)}
          />
        )}
        {formAssist && (
          <FormAssistModal
            data={formAssist}
            language={language}
            onClose={() => setFormAssist(null)}
          />
        )}
      </AnimatePresence>
    </>
  )
}
