import { useState } from 'react'
import {
  Folder,
  FolderOpen,
  File,
  FileText,
  FileSpreadsheet,
  FileImage,
  FileArchive,
  Cloud,
  HardDrive,
  ChevronRight,
} from 'lucide-react'

function getFileIcon(extension) {
  const ext = extension?.toLowerCase()
  const iconMap = {
    '.pdf': FileText, '.doc': FileText, '.docx': FileText, '.gdoc': FileText,
    '.txt': FileText, '.md': FileText,
    '.xls': FileSpreadsheet, '.xlsx': FileSpreadsheet, '.gsheet': FileSpreadsheet, '.csv': FileSpreadsheet,
    '.png': FileImage, '.jpg': FileImage, '.jpeg': FileImage, '.gif': FileImage,
    '.zip': FileArchive, '.rar': FileArchive,
  }
  return iconMap[ext] || File
}

function getExtColor(extension) {
  const ext = extension?.toLowerCase()
  const colorMap = {
    '.pdf': '#ef4444', '.doc': '#3b82f6', '.docx': '#3b82f6',
    '.xls': '#22c55e', '.xlsx': '#22c55e', '.csv': '#22c55e',
    '.png': '#a855f7', '.jpg': '#a855f7', '.mm': '#f59e0b',
    '.md': '#64748b', '.txt': '#64748b',
  }
  return colorMap[ext] || '#60a5fa'
}

// Colors for different depth levels
const LEVEL_COLORS = [
  '#6366f1', // indigo - root
  '#8b5cf6', // violet
  '#3b82f6', // blue
  '#0ea5e9', // sky
  '#14b8a6', // teal
  '#22c55e', // green
  '#f59e0b', // amber
  '#f97316', // orange
]

function FileNode({ file, onClick }) {
  const FileIcon = getFileIcon(file.extension)
  const color = getExtColor(file.extension)
  const ext = file.extension?.replace('.', '').toUpperCase() || ''

  return (
    <div className="mm-file" onClick={() => onClick(file)}>
      <span className="mm-file-icon" style={{ color }}>
        <FileIcon size={16} />
      </span>
      <span className="mm-file-name">{file.name}</span>
      {file.source && (
        <span className={`mm-file-source ${file.source}`}>
          {file.source === 'gdrive' ? <Cloud size={10} /> : <HardDrive size={10} />}
        </span>
      )}
    </div>
  )
}

function MindMapNode({ node, onFileClick, level = 0, defaultOpen = true }) {
  const [expanded, setExpanded] = useState(defaultOpen && level < 2)

  const hasChildren = node.children && node.children.length > 0
  const gdriveFiles = node.gdrive_files || []
  const hasFiles = gdriveFiles.length > 0
  const hasContent = hasChildren || hasFiles

  const color = LEVEL_COLORS[level % LEVEL_COLORS.length]
  const totalItems = (node.children || []).length + gdriveFiles.length

  return (
    <div className="mm-branch">
      {/* Node itself */}
      <div
        className={`mm-node ${expanded && hasContent ? 'expanded' : ''} ${level === 0 ? 'root' : ''}`}
        style={{ '--node-color': color }}
        onClick={() => hasContent && setExpanded(!expanded)}
      >
        <div className="mm-node-icon">
          {expanded && hasContent ? <FolderOpen size={22} /> : <Folder size={22} />}
        </div>
        <div className="mm-node-info">
          <span className="mm-node-name">{node.name}</span>
          <span className="mm-node-count">
            {totalItems > 0 && `${totalItems} item${totalItems > 1 ? 's' : ''}`}
          </span>
        </div>
        {hasContent && (
          <div className={`mm-node-arrow ${expanded ? 'open' : ''}`}>
            <ChevronRight size={18} />
          </div>
        )}
      </div>

      {/* Children branch */}
      {expanded && hasContent && (
        <div className="mm-children">
          {/* Sub folders */}
          {(node.children || []).map((child, i) => (
            <MindMapNode
              key={`f-${i}`}
              node={child}
              onFileClick={onFileClick}
              level={level + 1}
              defaultOpen={level < 1}
            />
          ))}

          {/* Files as leaf nodes */}
          {hasFiles && (
            <div className="mm-files-branch">
              <div className="mm-files-group">
                {gdriveFiles.map((f, i) => (
                  <FileNode key={`g-${i}`} file={{...f, source: 'gdrive'}} onClick={onFileClick} />
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

function TreeView({ data, onFileClick }) {
  if (!data) return null

  return (
    <div className="mindmap-container">
      <div className="mindmap-scroll">
        <MindMapNode node={data} onFileClick={onFileClick} level={0} defaultOpen={true} />
      </div>
    </div>
  )
}

export default TreeView
