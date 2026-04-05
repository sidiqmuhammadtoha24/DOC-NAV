import { useState, useEffect } from 'react'
import { Search, X } from 'lucide-react'

function SearchBar({ onSearch, onClear }) {
  const [query, setQuery] = useState('')

  // Debounce search
  useEffect(() => {
    const timer = setTimeout(() => {
      onSearch(query)
    }, 300)

    return () => clearTimeout(timer)
  }, [query, onSearch])

  const handleClear = () => {
    setQuery('')
    onClear()
  }

  return (
    <div className="search-bar">
      <Search className="search-icon" size={20} />
      <input
        type="text"
        placeholder="Search documents..."
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        className="search-input"
      />
      {query && (
        <button onClick={handleClear} className="clear-btn">
          <X size={18} />
        </button>
      )}
    </div>
  )
}

export default SearchBar
