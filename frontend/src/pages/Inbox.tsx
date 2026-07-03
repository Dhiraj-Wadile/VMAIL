import { useState, useEffect } from 'react'
import { RefreshCw, Trash2, Volume2, Mail, ChevronDown, Search, Sparkles, Reply } from 'lucide-react'
import { getInbox, deleteEmail, aiSearch, aiSummarize, aiReplyOptions } from '../api/client'
import { useVoice } from '../hooks/useVoice'
import type { EmailPreview } from '../api/client'

export default function Inbox() {
  const [emails, setEmails] = useState<EmailPreview[]>([])
  const [loading, setLoading] = useState(true)
  const [selectedEmail, setSelectedEmail] = useState<EmailPreview | null>(null)
  const { speak, startListening, isListening } = useVoice()
  const [searchQuery, setSearchQuery] = useState('')
  const [searching, setSearching] = useState(false)
  const [searchResults, setSearchResults] = useState<EmailPreview[] | null>(null)
  const [summarizing, setSummarizing] = useState(false)
  const [summary, setSummary] = useState<string | null>(null)
  const [replyOptions, setReplyOptions] = useState<Record<string, string> | null>(null)
  const [loadingReplies, setLoadingReplies] = useState(false)

  const fetchEmails = async () => {
    setLoading(true)
    try {
      const data = await getInbox(10)
      setEmails(data)
      if (data.length > 0) {
        speak(`You have ${data.length} emails. The latest is from ${data[0].from_addr}`)
      } else {
        speak('Your inbox is empty')
      }
    } catch {
      speak('Could not load inbox')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    fetchEmails()
  }, []) // eslint-disable-line react-hooks/exhaustive-deps

  const handleDelete = async (subject: string) => {
    try {
      const res = await deleteEmail(subject)
      speak(`Deleted ${res.count} email(s)`)
      if (selectedEmail?.subject === subject) setSelectedEmail(null)
      fetchEmails()
    } catch {
      speak('Could not delete email')
    }
  }

  const speakEmail = (email: EmailPreview) => {
    speak(`From: ${email.from_addr}. Subject: ${email.subject}. ${email.body_preview}`)
  }

  const handleSearch = async () => {
    if (!searchQuery.trim()) return
    setSearching(true)
    try {
      const results = await aiSearch(searchQuery)
      setSearchResults(results.results)
      speak(`Found ${results.total} results for "${searchQuery}"`)
    } catch {
      speak('Search failed')
    } finally {
      setSearching(false)
    }
  }

  const handleSummarize = async (email: EmailPreview) => {
    setSummarizing(true)
    setSummary(null)
    try {
      const result = await aiSummarize(email.body_preview)
      setSummary(result.summary)
      speak(`Summary: ${result.summary}`)
    } catch {
      speak('Could not summarize email')
    } finally {
      setSummarizing(false)
    }
  }

  const handleReplyOptions = async (email: EmailPreview) => {
    setLoadingReplies(true)
    setReplyOptions(null)
    try {
      const result = await aiReplyOptions(email.body_preview)
      setReplyOptions(result.options)
      speak('Reply options ready. Choose: professional, friendly, formal, or short.')
    } catch {
      speak('Could not generate reply options')
    } finally {
      setLoadingReplies(false)
    }
  }

  const displayedEmails = searchResults !== null ? searchResults : emails

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white">Inbox</h1>
          <p className="text-gray-400 mt-1 text-accessible-base">
            {displayedEmails.length} email{displayedEmails.length !== 1 ? 's' : ''}
          </p>
        </div>
        <button
          onClick={() => { fetchEmails(); setSearchResults(null); setSearchQuery('') }}
          disabled={loading}
          className="btn-secondary py-2 px-3"
          aria-label="Refresh inbox"
        >
          <RefreshCw className={`w-5 h-5 ${loading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      <div className="card">
        <div className="flex gap-2">
          <div className="relative flex-1">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-5 h-5 text-gray-500" aria-hidden="true" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSearch()}
              className="input-field pl-10"
              placeholder="Search emails... (e.g., 'invoices from Amazon')"
              aria-label="Search emails"
            />
          </div>
          <button
            onClick={handleSearch}
            disabled={searching || !searchQuery.trim()}
            className="btn-primary flex items-center gap-2"
          >
            {searching ? (
              <span className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
            ) : (
              <Sparkles className="w-5 h-5" />
            )}
            Search
          </button>
        </div>
      </div>

      {loading ? (
        <div className="space-y-4" role="status" aria-label="Loading emails">
          {[1, 2, 3].map((i) => (
            <div key={i} className="card animate-pulse">
              <div className="h-5 bg-gray-800 rounded w-1/3 mb-3" />
              <div className="h-4 bg-gray-800 rounded w-1/2 mb-2" />
              <div className="h-4 bg-gray-800 rounded w-2/3" />
            </div>
          ))}
        </div>
      ) : displayedEmails.length === 0 ? (
        <div className="card text-center py-12">
          <Mail className="w-12 h-12 text-gray-600 mx-auto mb-4" aria-hidden="true" />
          <p className="text-gray-400 text-accessible-base">
            {searchResults !== null ? 'No emails match your search' : 'Your inbox is empty'}
          </p>
        </div>
      ) : (
        <div className="space-y-3" role="list" aria-label="Email list">
          {displayedEmails.map((email) => (
            <div key={email.id} className="card hover:bg-gray-800/80 transition-all" role="listitem">
              <div className="flex items-start justify-between gap-4">
                <div className="flex-1 min-w-0">
                  <button
                    onClick={() => setSelectedEmail(selectedEmail?.id === email.id ? null : email)}
                    className="text-left w-full"
                    aria-expanded={selectedEmail?.id === email.id}
                    aria-label={`Email from ${email.from_addr}, subject: ${email.subject}`}
                  >
                    <div className="flex items-center gap-2 mb-1">
                      <h3 className="text-lg font-semibold text-white truncate">
                        {email.subject}
                      </h3>
                      <ChevronDown
                        className={`w-4 h-4 text-gray-500 transition-transform flex-shrink-0 ${
                          selectedEmail?.id === email.id ? 'rotate-180' : ''
                        }`}
                        aria-hidden="true"
                      />
                    </div>
                    <p className="text-gray-400 text-sm truncate">{email.from_addr}</p>
                    <p className="text-gray-500 text-sm mt-1 line-clamp-2">{email.body_preview}</p>
                    {email.date && (
                      <p className="text-gray-600 text-xs mt-2">{email.date}</p>
                    )}
                  </button>
                </div>
                <div className="flex items-center gap-2 flex-shrink-0">
                  <button
                    onClick={() => speakEmail(email)}
                    className="voice-btn p-2"
                    aria-label={`Read email from ${email.from_addr} aloud`}
                    title="Read aloud"
                  >
                    <Volume2 className="w-5 h-5" />
                  </button>
                  <button
                    onClick={() => handleDelete(email.subject)}
                    className="btn-danger py-2 px-3"
                    aria-label={`Delete email: ${email.subject}`}
                    title="Delete"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
              {selectedEmail?.id === email.id && (
                <div className="mt-4 pt-4 border-t border-gray-800 animate-fade-in space-y-4">
                  <p className="text-gray-300 whitespace-pre-wrap text-accessible-base">
                    {email.body_preview || '(No content)'}
                  </p>
                  <div className="flex flex-wrap gap-2">
                    <button
                      onClick={() => handleSummarize(email)}
                      disabled={summarizing}
                      className="btn-secondary flex items-center gap-2 text-sm py-2 px-3"
                    >
                      <Sparkles className="w-4 h-4" />
                      {summarizing ? 'Summarizing...' : 'Summarize'}
                    </button>
                    <button
                      onClick={() => handleReplyOptions(email)}
                      disabled={loadingReplies}
                      className="btn-secondary flex items-center gap-2 text-sm py-2 px-3"
                    >
                      <Reply className="w-4 h-4" />
                      {loadingReplies ? 'Generating...' : 'AI Reply'}
                    </button>
                  </div>
                  {summary && (
                    <div className="bg-gray-800 rounded-xl p-4">
                      <p className="text-sm text-gray-400 mb-1">AI Summary:</p>
                      <p className="text-gray-200">{summary}</p>
                    </div>
                  )}
                  {replyOptions && (
                    <div className="bg-gray-800 rounded-xl p-4 space-y-2">
                      <p className="text-sm text-gray-400 mb-2">AI Reply Options:</p>
                      {Object.entries(replyOptions).map(([tone, reply]) => (
                        <div key={tone} className="bg-gray-700 rounded-lg p-3">
                          <p className="text-xs text-vmail-400 font-medium capitalize mb-1">{tone}</p>
                          <p className="text-gray-200 text-sm">{reply}</p>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
