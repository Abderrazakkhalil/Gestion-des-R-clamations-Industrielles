'use client';

import React, { useState, useCallback, useRef } from 'react';
import { 
  Upload, 
  FileArchive, 
  CheckCircle2, 
  AlertCircle, 
  ChevronDown, 
  ChevronUp,
  Loader2,
  X,
  FileImage,
  FileText
} from 'lucide-react';
import { importDataset, ImportResult } from '@/lib/api-client';
import { toast } from 'sonner';

export default function BulkImporter() {
  const [isExpanded, setIsExpanded] = useState(false);
  const [selectedFiles, setSelectedFiles] = useState<File[]>([]);
  const [isImporting, setIsImporting] = useState(false);
  const [importResult, setImportResult] = useState<ImportResult | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleFileSelect = useCallback((files: FileList | null) => {
    if (!files) return;
    
    const fileArray = Array.from(files);
    
    // Filter for valid file types
    const validFiles = fileArray.filter(file => {
      const ext = file.name.toLowerCase();
      return ext.endsWith('.zip') || 
             ext.endsWith('.jpg') || 
             ext.endsWith('.jpeg') || 
             ext.endsWith('.png') ||
             ext.endsWith('.txt');
    });
    
    if (validFiles.length !== fileArray.length) {
      toast.warning('Certains fichiers ont été ignorés (formats acceptés: .zip, .jpg, .png, .txt)');
    }
    
    setSelectedFiles(validFiles);
    setImportResult(null);
  }, []);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
  }, []);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    handleFileSelect(e.dataTransfer.files);
  }, [handleFileSelect]);

  const handleImport = async () => {
    if (selectedFiles.length === 0) {
      toast.error('Veuillez sélectionner des fichiers à importer');
      return;
    }

    setIsImporting(true);
    setImportResult(null);

    try {
      const result = await importDataset(selectedFiles);
      setImportResult(result);
      
      if (result.errors === 0) {
        toast.success(`Import réussi ! ${result.imported} fichier(s) importé(s)`);
      } else {
        toast.warning(`Import terminé: ${result.imported} réussi(s), ${result.errors} erreur(s)`);
      }
      
      // Clear selection after successful import
      setSelectedFiles([]);
      if (fileInputRef.current) {
        fileInputRef.current.value = '';
      }
    } catch (error) {
      console.error('Import error:', error);
      toast.error('Erreur lors de l\'import. Vérifiez que le serveur est actif.');
    } finally {
      setIsImporting(false);
    }
  };

  const clearSelection = () => {
    setSelectedFiles([]);
    setImportResult(null);
    if (fileInputRef.current) {
      fileInputRef.current.value = '';
    }
  };

  const getFileIcon = (filename: string) => {
    const ext = filename.toLowerCase();
    if (ext.endsWith('.zip')) return <FileArchive className="w-4 h-4 text-purple-500" />;
    if (ext.endsWith('.txt')) return <FileText className="w-4 h-4 text-blue-500" />;
    return <FileImage className="w-4 h-4 text-green-500" />;
  };

  return (
    <div className="bg-white rounded-xl shadow-md overflow-hidden mt-6">
      {/* Accordion Header */}
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="w-full flex items-center justify-between px-4 py-3 bg-gray-50 hover:bg-gray-100 transition-colors"
      >
        <div className="flex items-center gap-2 text-gray-700">
          <FileArchive className="w-5 h-5" />
          <span className="font-semibold">Import de données en masse</span>
        </div>
        {isExpanded ? (
          <ChevronUp className="w-5 h-5 text-gray-400" />
        ) : (
          <ChevronDown className="w-5 h-5 text-gray-400" />
        )}
      </button>

      {/* Accordion Content */}
      {isExpanded && (
        <div className="p-4 space-y-4">
          <p className="text-sm text-gray-600">
            Importez un fichier <code className="bg-gray-100 px-1 rounded">.zip</code> contenant des paires image/annotation, 
            ou sélectionnez directement des fichiers <code className="bg-gray-100 px-1 rounded">.jpg</code> + <code className="bg-gray-100 px-1 rounded">.txt</code>.
          </p>

          {/* Dropzone */}
          <div
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            className={`
              border-2 border-dashed rounded-xl p-6 text-center transition-all cursor-pointer
              ${isDragging 
                ? 'border-blue-400 bg-blue-50' 
                : 'border-gray-300 hover:border-blue-400 hover:bg-blue-50/50'
              }
            `}
            onClick={() => fileInputRef.current?.click()}
          >
            <Upload className={`w-8 h-8 mx-auto mb-2 ${isDragging ? 'text-blue-500' : 'text-gray-400'}`} />
            <p className="text-sm text-gray-600">
              <span className="font-semibold text-blue-600">Cliquez pour sélectionner</span> ou glissez-déposez
            </p>
            <p className="text-xs text-gray-400 mt-1">
              .zip, .jpg, .jpeg, .png, .txt
            </p>
            <input
              ref={fileInputRef}
              type="file"
              multiple
              accept=".zip,.jpg,.jpeg,.png,.txt"
              onChange={(e) => handleFileSelect(e.target.files)}
              className="hidden"
            />
          </div>

          {/* Selected Files List */}
          {selectedFiles.length > 0 && (
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-sm font-medium text-gray-700">
                  {selectedFiles.length} fichier(s) sélectionné(s)
                </span>
                <button
                  onClick={clearSelection}
                  className="text-sm text-gray-400 hover:text-red-500 transition-colors"
                >
                  Effacer
                </button>
              </div>
              <div className="max-h-32 overflow-y-auto space-y-1 bg-gray-50 rounded-lg p-2">
                {selectedFiles.slice(0, 10).map((file, idx) => (
                  <div key={idx} className="flex items-center gap-2 text-sm text-gray-600">
                    {getFileIcon(file.name)}
                    <span className="truncate">{file.name}</span>
                    <span className="text-xs text-gray-400 ml-auto">
                      {(file.size / 1024).toFixed(1)} KB
                    </span>
                  </div>
                ))}
                {selectedFiles.length > 10 && (
                  <p className="text-xs text-gray-400 text-center py-1">
                    ... et {selectedFiles.length - 10} autre(s)
                  </p>
                )}
              </div>
            </div>
          )}

          {/* Import Button */}
          <button
            onClick={handleImport}
            disabled={selectedFiles.length === 0 || isImporting}
            className={`
              w-full py-3 px-4 rounded-xl font-semibold text-white transition-all flex items-center justify-center gap-2
              ${selectedFiles.length > 0 && !isImporting
                ? 'bg-purple-600 hover:bg-purple-700 shadow-lg'
                : 'bg-gray-300 cursor-not-allowed'
              }
            `}
          >
            {isImporting ? (
              <>
                <Loader2 className="w-5 h-5 animate-spin" />
                <span>Import en cours...</span>
              </>
            ) : (
              <>
                <Upload className="w-5 h-5" />
                <span>Importer les données</span>
              </>
            )}
          </button>

          {/* Import Result */}
          {importResult && (
            <div className={`rounded-lg p-4 ${importResult.errors === 0 ? 'bg-green-50' : 'bg-amber-50'}`}>
              <div className="flex items-start gap-3">
                {importResult.errors === 0 ? (
                  <CheckCircle2 className="w-5 h-5 text-green-600 flex-shrink-0 mt-0.5" />
                ) : (
                  <AlertCircle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
                )}
                <div>
                  <p className={`font-medium ${importResult.errors === 0 ? 'text-green-800' : 'text-amber-800'}`}>
                    Résultat de l'import
                  </p>
                  <ul className="text-sm mt-1 space-y-0.5">
                    <li className="text-green-700">✓ {importResult.imported} fichier(s) importé(s)</li>
                    {importResult.errors > 0 && (
                      <li className="text-red-600">✗ {importResult.errors} erreur(s)</li>
                    )}
                  </ul>
                  {importResult.error_details && importResult.error_details.length > 0 && (
                    <div className="mt-2 text-xs text-gray-600 bg-white/50 rounded p-2 max-h-20 overflow-y-auto">
                      {importResult.error_details.slice(0, 5).map((err, idx) => (
                        <p key={idx}>{err}</p>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
