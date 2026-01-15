'use client';

import React, { useState, useEffect, useCallback } from 'react';
import {
  Database,
  Upload,
  FileImage,
  BarChart3,
  Play,
  Loader2,
  RefreshCw,
  Trash2,
  Eye,
  AlertTriangle,
  CheckCircle,
  XCircle,
  FolderOpen,
  FileText,
  TrendingUp,
  Target
} from 'lucide-react';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface AnnotationEntry {
  id: string;
  image_filename: string;
  image_path: string;
  label_filename: string;
  classes: string[];
  bounding_boxes_count: number;
  submission_id?: string;
  predicted_category?: string;
  description?: string;
  created_at?: string;
}

interface DatasetStats {
  total_rows: number;
  total_images: number;
  total_labels: number;
  total_bounding_boxes: number;
  classes_distribution: Record<string, number>;
  training_ready: boolean;
  rows_needed_for_training: number;
  progress_percentage: number;
}

interface TrainingStatus {
  total_rows: number;
  threshold: number;
  training_ready: boolean;
  rows_needed: number;
  progress_percentage: number;
  yolo_model_path: string;
}

export default function AdminDataManagementPage() {
  const [activeTab, setActiveTab] = useState<'overview' | 'annotations' | 'import'>('overview');
  const [stats, setStats] = useState<DatasetStats | null>(null);
  const [trainingStatus, setTrainingStatus] = useState<TrainingStatus | null>(null);
  const [annotations, setAnnotations] = useState<AnnotationEntry[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [currentPage, setCurrentPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);
  const [totalAnnotations, setTotalAnnotations] = useState(0);
  
  // Import states
  const [importFile, setImportFile] = useState<File | null>(null);
  const [isImporting, setIsImporting] = useState(false);
  const [importResult, setImportResult] = useState<{ imported: number; errors: number } | null>(null);
  
  // Training states
  const [isTraining, setIsTraining] = useState(false);
  const [trainingMessage, setTrainingMessage] = useState<string | null>(null);
  
  // Preview states
  const [previewImage, setPreviewImage] = useState<AnnotationEntry | null>(null);

  const getAuthHeaders = () => ({
    Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
  });

  // Fetch dataset stats
  const fetchStats = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/admin-data/stats`, {
        headers: getAuthHeaders(),
      });
      if (response.ok) {
        const data = await response.json();
        setStats(data);
      }
    } catch (error) {
      console.error('Failed to fetch stats:', error);
    }
  }, []);

  // Fetch training status
  const fetchTrainingStatus = useCallback(async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/admin-data/training-status`, {
        headers: getAuthHeaders(),
      });
      if (response.ok) {
        const data = await response.json();
        setTrainingStatus(data);
      }
    } catch (error) {
      console.error('Failed to fetch training status:', error);
    }
  }, []);

  // Fetch annotations
  const fetchAnnotations = useCallback(async (page: number = 1) => {
    try {
      setIsLoading(true);
      const response = await fetch(
        `${API_BASE_URL}/admin-data/annotations?page=${page}&page_size=20`,
        { headers: getAuthHeaders() }
      );
      if (response.ok) {
        const data = await response.json();
        setAnnotations(data.entries || []);
        setTotalPages(data.total_pages || 1);
        setTotalAnnotations(data.total || 0);
        setCurrentPage(page);
      }
    } catch (error) {
      console.error('Failed to fetch annotations:', error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Initial data fetch
  useEffect(() => {
    fetchStats();
    fetchTrainingStatus();
    fetchAnnotations(1);
  }, [fetchStats, fetchTrainingStatus, fetchAnnotations]);

  // Handle file import
  const handleImport = async () => {
    if (!importFile) return;
    
    setIsImporting(true);
    setImportResult(null);
    
    try {
      const formData = new FormData();
      formData.append('file', importFile);
      
      const response = await fetch(`${API_BASE_URL}/admin-data/import`, {
        method: 'POST',
        headers: getAuthHeaders(),
        body: formData,
      });
      
      if (response.ok) {
        const data = await response.json();
        setImportResult({ imported: data.imported, errors: data.errors });
        fetchStats();
        fetchTrainingStatus();
        fetchAnnotations(1);
      } else {
        const error = await response.json();
        alert(error.detail || 'Import failed');
      }
    } catch (error) {
      console.error('Import failed:', error);
      alert('Import failed');
    } finally {
      setIsImporting(false);
      setImportFile(null);
    }
  };

  // Handle training trigger
  const handleTriggerTraining = async () => {
    setIsTraining(true);
    setTrainingMessage(null);
    
    try {
      const response = await fetch(`${API_BASE_URL}/admin-data/trigger-training`, {
        method: 'POST',
        headers: {
          ...getAuthHeaders(),
          'Content-Type': 'application/json',
        },
      });
      
      const data = await response.json();
      setTrainingMessage(data.message);
      
      if (data.success) {
        fetchStats();
        fetchTrainingStatus();
      }
    } catch (error) {
      console.error('Training trigger failed:', error);
      setTrainingMessage('Failed to trigger training');
    } finally {
      setIsTraining(false);
    }
  };

  // Handle delete annotation
  const handleDeleteAnnotation = async (id: string) => {
    if (!confirm('Êtes-vous sûr de vouloir supprimer cette annotation ?')) return;
    
    try {
      const response = await fetch(`${API_BASE_URL}/admin-data/annotations/${id}`, {
        method: 'DELETE',
        headers: getAuthHeaders(),
      });
      
      if (response.ok) {
        fetchAnnotations(currentPage);
        fetchStats();
        fetchTrainingStatus();
      }
    } catch (error) {
      console.error('Delete failed:', error);
    }
  };

  // Refresh all data
  const handleRefresh = () => {
    fetchStats();
    fetchTrainingStatus();
    fetchAnnotations(currentPage);
  };

  const TRAINING_THRESHOLD = 1000;

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-gray-900 flex items-center gap-2">
                <Database className="w-7 h-7 text-blue-600" />
                Gestion des Données
              </h1>
              <p className="text-gray-600 mt-1">
                Gérez les données d&apos;annotation et lancez l&apos;entraînement YOLO
              </p>
            </div>
            <button
              onClick={handleRefresh}
              className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
              title="Actualiser"
            >
              <RefreshCw className="w-5 h-5 text-gray-600" />
            </button>
          </div>
        </div>
      </header>

      {/* Stats Cards */}
      {stats && (
        <div className="max-w-7xl mx-auto px-4 py-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
            <div className="bg-white rounded-xl border shadow-sm p-4">
              <div className="flex items-center gap-3">
                <div className="p-3 bg-blue-100 rounded-lg">
                  <FileImage className="w-6 h-6 text-blue-600" />
                </div>
                <div>
                  <p className="text-sm text-gray-500">Total Lignes</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.total_rows}</p>
                </div>
              </div>
            </div>
            
            <div className="bg-white rounded-xl border shadow-sm p-4">
              <div className="flex items-center gap-3">
                <div className="p-3 bg-green-100 rounded-lg">
                  <Target className="w-6 h-6 text-green-600" />
                </div>
                <div>
                  <p className="text-sm text-gray-500">Bounding Boxes</p>
                  <p className="text-2xl font-bold text-gray-900">{stats.total_bounding_boxes}</p>
                </div>
              </div>
            </div>
            
            <div className="bg-white rounded-xl border shadow-sm p-4">
              <div className="flex items-center gap-3">
                <div className="p-3 bg-purple-100 rounded-lg">
                  <BarChart3 className="w-6 h-6 text-purple-600" />
                </div>
                <div>
                  <p className="text-sm text-gray-500">Classes</p>
                  <p className="text-2xl font-bold text-gray-900">
                    {Object.keys(stats.classes_distribution).length}
                  </p>
                </div>
              </div>
            </div>
            
            <div className="bg-white rounded-xl border shadow-sm p-4">
              <div className="flex items-center gap-3">
                <div className={`p-3 rounded-lg ${stats.training_ready ? 'bg-green-100' : 'bg-yellow-100'}`}>
                  {stats.training_ready ? (
                    <CheckCircle className="w-6 h-6 text-green-600" />
                  ) : (
                    <AlertTriangle className="w-6 h-6 text-yellow-600" />
                  )}
                </div>
                <div>
                  <p className="text-sm text-gray-500">Statut</p>
                  <p className={`text-lg font-bold ${stats.training_ready ? 'text-green-600' : 'text-yellow-600'}`}>
                    {stats.training_ready ? 'Prêt' : 'En attente'}
                  </p>
                </div>
              </div>
            </div>
          </div>

          {/* Training Progress */}
          <div className="bg-white rounded-xl border shadow-sm p-6 mb-6">
            <div className="flex items-center justify-between mb-4">
              <div>
                <h2 className="text-lg font-semibold text-gray-900 flex items-center gap-2">
                  <TrendingUp className="w-5 h-5 text-blue-600" />
                  Progression vers l&apos;entraînement
                </h2>
                <p className="text-sm text-gray-500 mt-1">
                  {stats.total_rows} / {TRAINING_THRESHOLD} lignes ({stats.progress_percentage}%)
                </p>
              </div>
              
              {stats.training_ready ? (
                <button
                  onClick={handleTriggerTraining}
                  disabled={isTraining}
                  className="flex items-center gap-2 px-6 py-3 bg-green-500 hover:bg-green-600 text-white rounded-lg font-medium transition-colors disabled:opacity-50"
                >
                  {isTraining ? (
                    <Loader2 className="w-5 h-5 animate-spin" />
                  ) : (
                    <Play className="w-5 h-5" />
                  )}
                  Lancer l&apos;entraînement
                </button>
              ) : (
                <div className="text-right">
                  <p className="text-sm text-gray-500">Annotations manquantes</p>
                  <p className="text-xl font-bold text-yellow-600">
                    {stats.rows_needed_for_training}
                  </p>
                </div>
              )}
            </div>
            
            <div className="w-full bg-gray-200 rounded-full h-4">
              <div
                className={`h-4 rounded-full transition-all duration-500 ${
                  stats.training_ready ? 'bg-green-500' : 'bg-blue-500'
                }`}
                style={{ width: `${Math.min(100, stats.progress_percentage)}%` }}
              />
            </div>
            
            {trainingMessage && (
              <div className={`mt-4 p-3 rounded-lg ${
                trainingMessage.includes('Failed') || trainingMessage.includes('not ready')
                  ? 'bg-red-50 text-red-700'
                  : 'bg-green-50 text-green-700'
              }`}>
                {trainingMessage}
              </div>
            )}
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="bg-white border-b">
        <div className="max-w-7xl mx-auto px-4">
          <div className="flex gap-4">
            {[
              { id: 'overview', label: 'Données Annotées', icon: FolderOpen },
              { id: 'import', label: 'Import Local', icon: Upload },
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as any)}
                className={`flex items-center gap-2 px-4 py-3 border-b-2 transition-colors ${
                  activeTab === tab.id
                    ? 'border-blue-500 text-blue-600'
                    : 'border-transparent text-gray-600 hover:text-gray-900'
                }`}
              >
                <tab.icon className="w-4 h-4" />
                {tab.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Content */}
      <main className="max-w-7xl mx-auto px-4 py-6">
        {/* Annotations Tab */}
        {activeTab === 'overview' && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-lg font-semibold text-gray-900">
                Données depuis data/annotations
              </h2>
              <p className="text-sm text-gray-500">
                Total: {totalAnnotations} annotations
              </p>
            </div>

            {isLoading ? (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
              </div>
            ) : annotations.length === 0 ? (
              <div className="bg-white rounded-xl border p-12 text-center">
                <FolderOpen className="w-12 h-12 mx-auto text-gray-300 mb-4" />
                <h3 className="font-semibold text-gray-700 mb-2">Aucune annotation</h3>
                <p className="text-gray-500 text-sm">
                  Importez des données ou attendez les annotations des réclamateurs
                </p>
              </div>
            ) : (
              <>
                <div className="bg-white rounded-xl border overflow-hidden">
                  <table className="w-full">
                    <thead className="bg-gray-50 border-b">
                      <tr>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                          Image
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                          ID
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                          Classes
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                          Boxes
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                          Catégorie
                        </th>
                        <th className="px-4 py-3 text-left text-xs font-medium text-gray-500 uppercase">
                          Date
                        </th>
                        <th className="px-4 py-3 text-right text-xs font-medium text-gray-500 uppercase">
                          Actions
                        </th>
                      </tr>
                    </thead>
                    <tbody className="divide-y">
                      {annotations.map((annotation) => (
                        <tr key={annotation.id} className="hover:bg-gray-50">
                          <td className="px-4 py-3">
                            <img
                              src={`${API_BASE_URL}${annotation.image_path}`}
                              alt={annotation.id}
                              className="w-12 h-12 object-cover rounded cursor-pointer"
                              onClick={() => setPreviewImage(annotation)}
                            />
                          </td>
                          <td className="px-4 py-3">
                            <span className="font-mono text-sm text-gray-900">
                              {annotation.id}
                            </span>
                          </td>
                          <td className="px-4 py-3">
                            <div className="flex flex-wrap gap-1">
                              {annotation.classes.slice(0, 3).map((cls) => (
                                <span
                                  key={cls}
                                  className="px-2 py-0.5 bg-blue-100 text-blue-700 rounded text-xs"
                                >
                                  {cls}
                                </span>
                              ))}
                              {annotation.classes.length > 3 && (
                                <span className="px-2 py-0.5 bg-gray-100 text-gray-500 rounded text-xs">
                                  +{annotation.classes.length - 3}
                                </span>
                              )}
                            </div>
                          </td>
                          <td className="px-4 py-3 text-sm text-gray-600">
                            {annotation.bounding_boxes_count}
                          </td>
                          <td className="px-4 py-3">
                            {annotation.predicted_category && (
                              <span className="px-2 py-1 bg-purple-100 text-purple-700 rounded text-xs">
                                {annotation.predicted_category}
                              </span>
                            )}
                          </td>
                          <td className="px-4 py-3 text-sm text-gray-500">
                            {annotation.created_at
                              ? new Date(annotation.created_at).toLocaleDateString('fr-FR')
                              : '-'}
                          </td>
                          <td className="px-4 py-3 text-right">
                            <div className="flex items-center justify-end gap-2">
                              <button
                                onClick={() => setPreviewImage(annotation)}
                                className="p-1 hover:bg-gray-100 rounded"
                                title="Voir"
                              >
                                <Eye className="w-4 h-4 text-gray-600" />
                              </button>
                              <button
                                onClick={() => handleDeleteAnnotation(annotation.id)}
                                className="p-1 hover:bg-red-50 rounded"
                                title="Supprimer"
                              >
                                <Trash2 className="w-4 h-4 text-red-500" />
                              </button>
                            </div>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                {/* Pagination */}
                {totalPages > 1 && (
                  <div className="flex items-center justify-center gap-2">
                    <button
                      onClick={() => fetchAnnotations(currentPage - 1)}
                      disabled={currentPage === 1}
                      className="px-3 py-2 border rounded-lg disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-50"
                    >
                      Précédent
                    </button>
                    <span className="text-sm text-gray-600">
                      Page {currentPage} / {totalPages}
                    </span>
                    <button
                      onClick={() => fetchAnnotations(currentPage + 1)}
                      disabled={currentPage === totalPages}
                      className="px-3 py-2 border rounded-lg disabled:opacity-50 disabled:cursor-not-allowed hover:bg-gray-50"
                    >
                      Suivant
                    </button>
                  </div>
                )}
              </>
            )}
          </div>
        )}

        {/* Import Tab */}
        {activeTab === 'import' && (
          <div className="space-y-6">
            <div className="bg-white rounded-xl border shadow-sm p-6">
              <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
                <Upload className="w-5 h-5 text-blue-600" />
                Importer un Dataset Local
              </h2>
              
              <div className="space-y-4">
                <div className="border-2 border-dashed border-gray-300 rounded-xl p-8 text-center">
                  <input
                    type="file"
                    accept=".zip,.csv,.json"
                    onChange={(e) => setImportFile(e.target.files?.[0] || null)}
                    className="hidden"
                    id="file-upload"
                  />
                  <label
                    htmlFor="file-upload"
                    className="cursor-pointer"
                  >
                    <Upload className="w-12 h-12 mx-auto text-gray-400 mb-4" />
                    <p className="text-gray-600 mb-2">
                      {importFile ? importFile.name : 'Cliquez pour sélectionner un fichier'}
                    </p>
                    <p className="text-sm text-gray-400">
                      Formats supportés: ZIP, CSV, JSON
                    </p>
                  </label>
                </div>

                <div className="bg-gray-50 rounded-lg p-4">
                  <h3 className="font-medium text-gray-700 mb-2">Formats acceptés :</h3>
                  <ul className="text-sm text-gray-600 space-y-1">
                    <li className="flex items-center gap-2">
                      <FileText className="w-4 h-4 text-blue-500" />
                      <strong>ZIP :</strong> Contient images/ et labels/ (format YOLO)
                    </li>
                    <li className="flex items-center gap-2">
                      <FileText className="w-4 h-4 text-green-500" />
                      <strong>CSV :</strong> Colonnes id, yolo_format
                    </li>
                    <li className="flex items-center gap-2">
                      <FileText className="w-4 h-4 text-purple-500" />
                      <strong>JSON :</strong> Array d&apos;objets avec labels
                    </li>
                  </ul>
                </div>

                <button
                  onClick={handleImport}
                  disabled={!importFile || isImporting}
                  className="w-full flex items-center justify-center gap-2 px-4 py-3 bg-blue-500 hover:bg-blue-600 text-white rounded-lg font-medium transition-colors disabled:opacity-50"
                >
                  {isImporting ? (
                    <>
                      <Loader2 className="w-5 h-5 animate-spin" />
                      Import en cours...
                    </>
                  ) : (
                    <>
                      <Upload className="w-5 h-5" />
                      Importer
                    </>
                  )}
                </button>

                {importResult && (
                  <div className={`p-4 rounded-lg ${
                    importResult.errors > 0 ? 'bg-yellow-50' : 'bg-green-50'
                  }`}>
                    <div className="flex items-center gap-2">
                      {importResult.errors > 0 ? (
                        <AlertTriangle className="w-5 h-5 text-yellow-600" />
                      ) : (
                        <CheckCircle className="w-5 h-5 text-green-600" />
                      )}
                      <span className="font-medium">
                        {importResult.imported} importé(s)
                        {importResult.errors > 0 && `, ${importResult.errors} erreur(s)`}
                      </span>
                    </div>
                  </div>
                )}
              </div>
            </div>

            {/* Class Distribution */}
            {stats && Object.keys(stats.classes_distribution).length > 0 && (
              <div className="bg-white rounded-xl border shadow-sm p-6">
                <h2 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
                  <BarChart3 className="w-5 h-5 text-purple-600" />
                  Distribution des Classes
                </h2>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                  {Object.entries(stats.classes_distribution).map(([classId, count]) => (
                    <div key={classId} className="bg-gray-50 rounded-lg p-3 text-center">
                      <p className="text-xl font-bold text-gray-900">{count}</p>
                      <p className="text-sm text-gray-500">Classe {classId}</p>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </main>

      {/* Image Preview Modal */}
      {previewImage && (
        <div
          className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-4"
          onClick={() => setPreviewImage(null)}
        >
          <div
            className="bg-white rounded-2xl max-w-4xl w-full max-h-[90vh] overflow-hidden"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="p-4 border-b flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-gray-900">{previewImage.id}</h3>
                <p className="text-sm text-gray-500">{previewImage.bounding_boxes_count} bounding boxes</p>
              </div>
              <button
                onClick={() => setPreviewImage(null)}
                className="p-2 hover:bg-gray-100 rounded-lg"
              >
                <XCircle className="w-5 h-5 text-gray-500" />
              </button>
            </div>
            <div className="p-4 flex justify-center">
              <img
                src={`${API_BASE_URL}${previewImage.image_path}`}
                alt={previewImage.id}
                className="max-w-full max-h-[60vh] object-contain"
              />
            </div>
            {previewImage.description && (
              <div className="p-4 border-t bg-gray-50">
                <p className="text-sm text-gray-600">{previewImage.description}</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
