'use client';

import React, { useState } from 'react';
import {
  FileText,
  FileSpreadsheet,
  File,
  Image as ImageIcon,
  Maximize2,
  X,
  Download,
  ExternalLink,
  FileImage,
  FileType
} from 'lucide-react';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

// Document type detection
export type DocumentFileType = 'image' | 'pdf' | 'word' | 'excel' | 'unknown';

interface DocumentPreviewProps {
  /** Path to the file (relative from /static/) */
  filePath: string;
  /** Optional: Type of upload (visual_proof or document) */
  uploadType?: 'visual_proof' | 'document';
  /** Size variant */
  size?: 'thumbnail' | 'medium' | 'large';
  /** Whether to show full preview modal on click */
  showModal?: boolean;
  /** Label to display */
  label?: string;
  /** Additional className */
  className?: string;
}

// Get file type from filename
export function getFileType(filePath: string): DocumentFileType {
  const ext = filePath.split('.').pop()?.toLowerCase() || '';
  
  if (['jpg', 'jpeg', 'png', 'webp', 'gif', 'bmp'].includes(ext)) {
    return 'image';
  }
  if (ext === 'pdf') {
    return 'pdf';
  }
  if (['doc', 'docx'].includes(ext)) {
    return 'word';
  }
  if (['xls', 'xlsx'].includes(ext)) {
    return 'excel';
  }
  return 'unknown';
}

// Get file icon component
export function getFileIcon(fileType: DocumentFileType) {
  switch (fileType) {
    case 'image':
      return ImageIcon;
    case 'pdf':
      return FileText;
    case 'word':
      return FileType;
    case 'excel':
      return FileSpreadsheet;
    default:
      return File;
  }
}

// Get file type label
export function getFileTypeLabel(fileType: DocumentFileType): string {
  switch (fileType) {
    case 'image':
      return 'Image';
    case 'pdf':
      return 'Document PDF';
    case 'word':
      return 'Document Word';
    case 'excel':
      return 'Document Excel';
    default:
      return 'Fichier';
  }
}

// Get colors for file type
export function getFileTypeColors(fileType: DocumentFileType): { bg: string; text: string; icon: string } {
  switch (fileType) {
    case 'image':
      return { bg: 'bg-blue-50', text: 'text-blue-700', icon: 'text-blue-500' };
    case 'pdf':
      return { bg: 'bg-red-50', text: 'text-red-700', icon: 'text-red-500' };
    case 'word':
      return { bg: 'bg-indigo-50', text: 'text-indigo-700', icon: 'text-indigo-500' };
    case 'excel':
      return { bg: 'bg-green-50', text: 'text-green-700', icon: 'text-green-500' };
    default:
      return { bg: 'bg-gray-50', text: 'text-gray-700', icon: 'text-gray-500' };
  }
}

export function DocumentPreview({
  filePath,
  uploadType,
  size = 'medium',
  showModal = true,
  label,
  className = ''
}: DocumentPreviewProps) {
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [imageError, setImageError] = useState(false);

  const fileType = getFileType(filePath);
  const FileIcon = getFileIcon(fileType);
  const colors = getFileTypeColors(fileType);
  const fullUrl = `${API_BASE_URL}/static/${filePath}`;
  const fileName = filePath.split('/').pop() || 'file';

  // Size configurations
  const sizeConfig = {
    thumbnail: { container: 'w-16 h-16', icon: 'w-6 h-6', text: 'text-[10px]' },
    medium: { container: 'w-32 h-32', icon: 'w-10 h-10', text: 'text-xs' },
    large: { container: 'w-full max-h-[400px]', icon: 'w-16 h-16', text: 'text-sm' }
  };

  const config = sizeConfig[size];

  const handleClick = () => {
    if (showModal) {
      setIsModalOpen(true);
    }
  };

  const handleDownload = () => {
    window.open(fullUrl, '_blank');
  };

  // Render image preview
  if (fileType === 'image' && !imageError) {
    return (
      <>
        <div
          className={`relative rounded-lg overflow-hidden bg-gray-100 cursor-pointer hover:ring-2 hover:ring-blue-500 transition-all ${config.container} ${className}`}
          onClick={handleClick}
        >
          <img
            src={fullUrl}
            alt={label || fileName}
            className="w-full h-full object-cover"
            onError={() => setImageError(true)}
          />
          {uploadType && (
            <div className={`absolute bottom-0 left-0 right-0 px-2 py-1 ${uploadType === 'visual_proof' ? 'bg-blue-500/80' : 'bg-purple-500/80'} text-white text-[10px] text-center`}>
              {uploadType === 'visual_proof' ? '📷 Photo' : '📄 Document'}
            </div>
          )}
          {showModal && (
            <div className="absolute top-1 right-1 p-1 bg-black/30 rounded-full opacity-0 group-hover:opacity-100 transition-opacity">
              <Maximize2 className="w-3 h-3 text-white" />
            </div>
          )}
        </div>

        {/* Full Image Modal */}
        {isModalOpen && (
          <div
            className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm"
            onClick={() => setIsModalOpen(false)}
          >
            <div
              className="relative max-w-5xl w-full max-h-[90vh] bg-white rounded-2xl overflow-hidden"
              onClick={(e) => e.stopPropagation()}
            >
              <div className="absolute top-4 right-4 flex gap-2 z-10">
                <button
                  onClick={handleDownload}
                  className="p-2 bg-white/90 hover:bg-white rounded-full shadow-lg transition-colors"
                  title="Télécharger"
                >
                  <Download className="w-5 h-5 text-gray-700" />
                </button>
                <button
                  onClick={() => setIsModalOpen(false)}
                  className="p-2 bg-white/90 hover:bg-white rounded-full shadow-lg transition-colors"
                >
                  <X className="w-5 h-5 text-gray-700" />
                </button>
              </div>
              <img
                src={fullUrl}
                alt={label || fileName}
                className="w-full max-h-[90vh] object-contain"
              />
              <div className="absolute bottom-0 left-0 right-0 p-4 bg-gradient-to-t from-black/50 to-transparent">
                <p className="text-white text-sm font-medium">{fileName}</p>
                {uploadType && (
                  <span className={`inline-block mt-1 px-2 py-0.5 rounded text-xs font-medium ${uploadType === 'visual_proof' ? 'bg-blue-500 text-white' : 'bg-purple-500 text-white'}`}>
                    {uploadType === 'visual_proof' ? '📷 Preuve visuelle' : '📄 Document / Rapport'}
                  </span>
                )}
              </div>
            </div>
          </div>
        )}
      </>
    );
  }

  // Render document placeholder (PDF, Word, Excel)
  return (
    <>
      <div
        className={`relative rounded-lg flex flex-col items-center justify-center cursor-pointer hover:ring-2 hover:ring-blue-500 transition-all ${colors.bg} ${config.container} ${className}`}
        onClick={handleClick}
      >
        <FileIcon className={`${config.icon} ${colors.icon} mb-2`} />
        <p className={`${config.text} ${colors.text} font-medium text-center px-2 line-clamp-2`}>
          {getFileTypeLabel(fileType)}
        </p>
        {size !== 'thumbnail' && (
          <p className={`${config.text} text-gray-500 mt-1 text-center px-2 line-clamp-1`}>
            {fileName}
          </p>
        )}
        {uploadType === 'document' && (
          <div className="absolute top-1 right-1 p-1 bg-purple-500 rounded-full">
            <FileImage className="w-3 h-3 text-white" />
          </div>
        )}
      </div>

      {/* Document Preview Modal */}
      {isModalOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/70 backdrop-blur-sm"
          onClick={() => setIsModalOpen(false)}
        >
          <div
            className="relative max-w-4xl w-full max-h-[90vh] bg-white rounded-2xl overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Header */}
            <div className="flex items-center justify-between p-4 border-b">
              <div className="flex items-center gap-3">
                <div className={`p-3 rounded-lg ${colors.bg}`}>
                  <FileIcon className={`w-6 h-6 ${colors.icon}`} />
                </div>
                <div>
                  <h3 className="font-semibold text-gray-900">{getFileTypeLabel(fileType)}</h3>
                  <p className="text-sm text-gray-500">{fileName}</p>
                </div>
              </div>
              <div className="flex gap-2">
                <a
                  href={fullUrl}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-2 px-4 py-2 bg-blue-600 hover:bg-blue-700 text-white rounded-lg transition-colors"
                >
                  <ExternalLink className="w-4 h-4" />
                  Ouvrir
                </a>
                <button
                  onClick={handleDownload}
                  className="inline-flex items-center gap-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 text-gray-700 rounded-lg transition-colors"
                >
                  <Download className="w-4 h-4" />
                  Télécharger
                </button>
                <button
                  onClick={() => setIsModalOpen(false)}
                  className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
                >
                  <X className="w-5 h-5 text-gray-500" />
                </button>
              </div>
            </div>

            {/* Content */}
            <div className="p-6">
              {fileType === 'pdf' ? (
                <div className="w-full h-[70vh]">
                  <iframe
                    src={fullUrl}
                    className="w-full h-full rounded-lg border"
                    title={fileName}
                  />
                </div>
              ) : (
                <div className={`flex flex-col items-center justify-center py-16 rounded-lg ${colors.bg}`}>
                  <FileIcon className={`w-24 h-24 ${colors.icon} mb-4`} />
                  <p className={`text-lg font-semibold ${colors.text} mb-2`}>
                    {getFileTypeLabel(fileType)}
                  </p>
                  <p className="text-gray-500 mb-6">{fileName}</p>
                  <p className="text-sm text-gray-400">
                    Ce type de fichier ne peut pas être prévisualisé directement.
                  </p>
                  <p className="text-sm text-gray-400 mb-4">
                    Cliquez sur &quot;Ouvrir&quot; ou &quot;Télécharger&quot; pour voir le contenu.
                  </p>
                </div>
              )}
            </div>

            {/* Footer */}
            {uploadType && (
              <div className="px-6 py-3 bg-gray-50 border-t">
                <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-xs font-medium ${uploadType === 'visual_proof' ? 'bg-blue-100 text-blue-700' : 'bg-purple-100 text-purple-700'}`}>
                  {uploadType === 'visual_proof' ? (
                    <>📷 Preuve visuelle</>
                  ) : (
                    <>📄 Document / Rapport (texte extrait par OCR)</>
                  )}
                </span>
              </div>
            )}
          </div>
        </div>
      )}
    </>
  );
}

export default DocumentPreview;
