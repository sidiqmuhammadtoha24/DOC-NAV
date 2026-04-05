import { useState, useEffect, useRef, useCallback } from 'react'
import SearchBar from './components/SearchBar'
import TreeView from './components/TreeView'
import ChatPanel from './components/ChatPanel'
import './App.css'

const API_URL = 'http://localhost:8000/api'

function App() {
  const [treeData, setTreeData] = useState(null)
  const [searchResults, setSearchResults] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [syncing, setSyncing] = useState(false)

  // Zoom & Pan state
  const [zoom, setZoom] = useState(0.85)
  const [isPanning, setIsPanning] = useState(false)
  const [panStart, setPanStart] = useState({ x: 0, y: 0 })
  const [scrollStart, setScrollStart] = useState({ x: 0, y: 0 })
  const containerRef = useRef(null)

  useEffect(() => {
    fetchTree()
  }, [])

  const fetchTree = async () => {
    setLoading(true)
    setError(null)
    try {
      const response = await fetch(`${API_URL}/tree`)
      if (!response.ok) throw new Error('Failed to fetch tree')
      const data = await response.json()
      setTreeData(data)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  const handleSearch = async (query) => {
    if (!query.trim()) {
      setSearchResults(null)
      return
    }
    try {
      const response = await fetch(`${API_URL}/documents/search?q=${encodeURIComponent(query)}`)
      if (!response.ok) throw new Error('Search failed')
      const data = await response.json()
      setSearchResults(data)
    } catch (err) {
      console.error('Search error:', err)
    }
  }

  const handleClearSearch = () => setSearchResults(null)

  const handleSync = async (source) => {
    setSyncing(true)
    try {
      const response = await fetch(`${API_URL}/sync/${source}`, { method: 'POST' })
      if (!response.ok) throw new Error(`Failed to sync ${source}`)
      const result = await response.json()
      alert(`Synced ${result.documents_found} documents (${result.documents_added} added, ${result.documents_updated} updated)`)
      fetchTree()
    } catch (err) {
      alert(`Sync error: ${err.message}`)
    } finally {
      setSyncing(false)
    }
  }

  const handleFileClick = (node) => {
    if (node.type !== 'file' && !node.source) return
    if (node.source === 'gdrive' && node.url) {
      window.open(node.url, '_blank')
    } else if (node.source === 'local' && node.path) {
      navigator.clipboard.writeText(node.path)
        .then(() => alert(`Path copied to clipboard:\n${node.path}`))
        .catch(() => alert(`File path:\n${node.path}`))
    }
  }

  // Zoom controls
  const zoomIn = () => setZoom(z => Math.min(z + 0.15, 2))
  const zoomOut = () => setZoom(z => Math.max(z - 0.15, 0.2))
  const zoomReset = () => setZoom(0.85)
  const zoomFit = () => setZoom(0.45)

  // Mouse wheel zoom
  const handleWheel = useCallback((e) => {
    if (e.ctrlKey || e.metaKey) {
      e.preventDefault()
      const delta = e.deltaY > 0 ? -0.08 : 0.08
      setZoom(z => Math.min(Math.max(z + delta, 0.15), 2.5))
    }
  }, [])

  // Middle-click or space+drag pan
  const handleMouseDown = (e) => {
    if (e.button === 1 || (e.button === 0 && e.altKey)) {
      e.preventDefault()
      setIsPanning(true)
      setPanStart({ x: e.clientX, y: e.clientY })
      const c = containerRef.current
      setScrollStart({ x: c.scrollLeft, y: c.scrollTop })
    }
  }

  const handleMouseMove = (e) => {
    if (!isPanning) return
    const c = containerRef.current
    c.scrollLeft = scrollStart.x - (e.clientX - panStart.x)
    c.scrollTop = scrollStart.y - (e.clientY - panStart.y)
  }

  const handleMouseUp = () => setIsPanning(false)

  return (
    <div className="app">
      <header className="app-header">
        <h1>GRC DocNav</h1>
        <p>Document Navigator for GRC Compliance</p>
      </header>

      <div className="app-toolbar">
        <SearchBar onSearch={handleSearch} onClear={handleClearSearch} />
        <div className="sync-buttons">
          <button onClick={() => handleSync('gdrive')} disabled={syncing} className="sync-btn">
            {syncing ? 'Syncing...' : 'Sync GDrive'}
          </button>
          <button onClick={fetchTree} className="refresh-btn">Refresh</button>
        </div>

        {/* Zoom controls */}
        <div className="zoom-controls">
          <button onClick={zoomOut} className="zoom-btn" title="Zoom Out">−</button>
          <button onClick={zoomReset} className="zoom-btn zoom-label" title="Reset Zoom">
            {Math.round(zoom * 100)}%
          </button>
          <button onClick={zoomIn} className="zoom-btn" title="Zoom In">+</button>
          <button onClick={zoomFit} className="zoom-btn" title="Fit All">Fit</button>
        </div>
      </div>

      <main
        className={`app-main ${isPanning ? 'panning' : ''}`}
        ref={containerRef}
        onWheel={handleWheel}
        onMouseDown={handleMouseDown}
        onMouseMove={handleMouseMove}
        onMouseUp={handleMouseUp}
        onMouseLeave={handleMouseUp}
      >
        {loading && <div className="loading">Loading...</div>}

        {error && (
          <div className="error">
            Error: {error}
            <button onClick={fetchTree}>Retry</button>
          </div>
        )}

        {searchResults && (
          <div className="search-results">
            <div className="search-results-header">
              <h3>Search Results ({searchResults.length})</h3>
              <button onClick={handleClearSearch}>Clear</button>
            </div>
            {searchResults.length === 0 ? (
              <p className="no-results">No documents found</p>
            ) : (
              <ul className="results-list">
                {searchResults.map((doc) => (
                  <li
                    key={doc.id}
                    className="result-item"
                    onClick={() => handleFileClick({
                      type: 'file',
                      source: doc.source,
                      url: doc.url,
                      path: doc.source === 'local' ? doc.url.replace('file://', '') : null
                    })}
                  >
                    <span className={`source-badge ${doc.source}`}>
                      {doc.source === 'gdrive' ? 'GDrive' : 'Local'}
                    </span>
                    <span className="doc-name">{doc.name}</span>
                    <span className="doc-path">{doc.folder_path}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}

        {!loading && !error && treeData && !searchResults && (
          <div className="zoom-wrapper" style={{ transform: `scale(${zoom})`, transformOrigin: 'top left' }}>
            <TreeView data={treeData} onFileClick={handleFileClick} />
          </div>
        )}
      </main>

      <footer className="app-footer">
        <p>GRC DocNav — Ctrl/Cmd + Scroll to zoom, Alt + Drag to pan</p>
      </footer>

      <ChatPanel />
    </div>
  )
}

export default App
