import { useState, useRef, useEffect } from 'react'
import { MessageCircle, Send, X, Bot, User, Loader2, Trash2 } from 'lucide-react'

const API_URL = 'http://localhost:8000/api'

function ChatPanel() {
  const [isOpen, setIsOpen] = useState(false)
  const [messages, setMessages] = useState([
    { role: 'assistant', content: 'Halo! Gw GRC Assistant. Tanya apa aja soal ISO 27001, ISMS, risk management, atau dokumen GRC lu. 💡' }
  ])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const messagesEndRef = useRef(null)
  const inputRef = useRef(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  useEffect(() => {
    if (isOpen) inputRef.current?.focus()
  }, [isOpen])

  const sendMessage = async () => {
    const text = input.trim()
    if (!text || loading) return

    const newMessages = [...messages, { role: 'user', content: text }]
    setMessages(newMessages)
    setInput('')
    setLoading(true)

    try {
      const response = await fetch(`${API_URL}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          messages: newMessages.map(m => ({ role: m.role, content: m.content })),
        }),
      })

      if (!response.ok) {
        const err = await response.json()
        throw new Error(err.detail || 'Chat failed')
      }

      const data = await response.json()
      setMessages([...newMessages, { role: 'assistant', content: data.reply }])
    } catch (err) {
      setMessages([...newMessages, { role: 'assistant', content: `⚠️ Error: ${err.message}` }])
    } finally {
      setLoading(false)
    }
  }

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      sendMessage()
    }
  }

  const clearChat = () => {
    setMessages([
      { role: 'assistant', content: 'Chat di-reset. Mau tanya apa?' }
    ])
  }

  // Simple markdown-ish rendering
  const renderContent = (text) => {
    return text.split('\n').map((line, i) => {
      // Bold
      line = line.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      // Inline code
      line = line.replace(/`(.*?)`/g, '<code>$1</code>')
      // Bullet points
      if (line.startsWith('- ') || line.startsWith('• ')) {
        return <div key={i} className="chat-bullet" dangerouslySetInnerHTML={{ __html: '• ' + line.slice(2) }} />
      }
      if (line.startsWith('* ')) {
        return <div key={i} className="chat-bullet" dangerouslySetInnerHTML={{ __html: '• ' + line.slice(2) }} />
      }
      // Numbered
      const numMatch = line.match(/^(\d+)\.\s(.*)/)
      if (numMatch) {
        return <div key={i} className="chat-bullet" dangerouslySetInnerHTML={{ __html: `${numMatch[1]}. ${numMatch[2]}` }} />
      }
      // Empty line
      if (!line.trim()) return <div key={i} className="chat-spacer" />
      // Normal
      return <div key={i} dangerouslySetInnerHTML={{ __html: line }} />
    })
  }

  return (
    <>
      {/* Toggle Button */}
      {!isOpen && (
        <button className="chat-toggle" onClick={() => setIsOpen(true)}>
          <MessageCircle size={24} />
          <span>GRC Assistant</span>
        </button>
      )}

      {/* Chat Panel */}
      {isOpen && (
        <div className="chat-panel">
          {/* Header */}
          <div className="chat-header">
            <Bot size={20} />
            <span className="chat-header-title">GRC Assistant</span>
            <span className="chat-header-sub">Powered by Gemini</span>
            <button className="chat-header-btn" onClick={clearChat} title="Clear chat">
              <Trash2 size={16} />
            </button>
            <button className="chat-header-btn" onClick={() => setIsOpen(false)} title="Close">
              <X size={18} />
            </button>
          </div>

          {/* Messages */}
          <div className="chat-messages">
            {messages.map((msg, i) => (
              <div key={i} className={`chat-msg ${msg.role}`}>
                <div className="chat-msg-avatar">
                  {msg.role === 'assistant' ? <Bot size={16} /> : <User size={16} />}
                </div>
                <div className="chat-msg-content">
                  {renderContent(msg.content)}
                </div>
              </div>
            ))}
            {loading && (
              <div className="chat-msg assistant">
                <div className="chat-msg-avatar"><Bot size={16} /></div>
                <div className="chat-msg-content chat-typing">
                  <Loader2 size={16} className="spinning" />
                  <span>Thinking...</span>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input */}
          <div className="chat-input-area">
            <textarea
              ref={inputRef}
              className="chat-input"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Tanya soal GRC, ISO 27001, risk..."
              rows={1}
              disabled={loading}
            />
            <button
              className="chat-send"
              onClick={sendMessage}
              disabled={!input.trim() || loading}
            >
              <Send size={18} />
            </button>
          </div>
        </div>
      )}
    </>
  )
}

export default ChatPanel
