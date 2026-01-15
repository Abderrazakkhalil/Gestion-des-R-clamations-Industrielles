'use client';

import React, { useState, useEffect, useCallback } from 'react';
import {
  Database,
  Play,
  Pause,
  CheckCircle,
  XCircle,
  Clock,
  Loader2,
  Plus,
  Download,
  Upload,
  ChevronRight,
  Zap,
  BarChart3,
  RefreshCw,
  Settings,
  Star,
  AlertTriangle,
  Sparkles
} from 'lucide-react';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface Dataset {
  id: string;
  name: string;
  version: string;
  description?: string;
  status: string;
  image_count: number;
  class_count: number;
  classes?: Array<{ id: number; name: string }>;
  created_at: string;
  train_images?: number;
  val_images?: number;
}

interface TrainedModel {
  id: string;
  name: string;
  version: string;
  dataset_id: string;
  dataset_version: string;
  model_type: string;
  status: string;
  epochs: number;
  batch_size: number;
  image_size: number;
  metrics?: {
    mAP50?: number;
    'mAP50-95'?: number;
    precision?: number;
    recall?: number;
  };
  is_active: boolean;
  created_at: string;
}

interface TrainingJob {
  id: string;
  model_id: string;
  dataset_id: string;
  status: string;
  progress: number;
  current_epoch: number;
  total_epochs: number;
  error_message?: string;
}

export default function DatasetTrainingPage() {
  const [activeTab, setActiveTab] = useState<'datasets' | 'models' | 'training'>('datasets');
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [models, setModels] = useState<TrainedModel[]>([]);
  const [trainingStatus, setTrainingStatus] = useState<{
    is_training: boolean;
    current_job: TrainingJob | null;
    pending_jobs: TrainingJob[];
  } | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [activeModelId, setActiveModelId] = useState<string | null>(null);

  // Modal states
  const [showCreateDataset, setShowCreateDataset] = useState(false);
  const [showCreateModel, setShowCreateModel] = useState(false);
  const [showImportDataset, setShowImportDataset] = useState(false);

  // Form states
  const [newDatasetName, setNewDatasetName] = useState('');
  const [newDatasetDescription, setNewDatasetDescription] = useState('');
  const [newModelName, setNewModelName] = useState('');
  const [newModelDatasetId, setNewModelDatasetId] = useState('');
  const [newModelType, setNewModelType] = useState('yolov8n');
  const [newModelEpochs, setNewModelEpochs] = useState(100);

  // Import states
  const [importFile, setImportFile] = useState<File | null>(null);
  const [importFormat, setImportFormat] = useState<'yolo' | 'coco'>('yolo');
  const [importDatasetName, setImportDatasetName] = useState('');
  const [isImporting, setIsImporting] = useState(false);

  // Fetch data
  const fetchData = useCallback(async () => {
    try {
      setIsLoading(true);

      const [datasetsRes, modelsRes, statusRes] = await Promise.all([
        fetch(`${API_BASE_URL}/datasets`, {
          headers: { Authorization: `Bearer ${localStorage.getItem('auth_token')}` },
        }),
        fetch(`${API_BASE_URL}/datasets/models`, {
          headers: { Authorization: `Bearer ${localStorage.getItem('auth_token')}` },
        }),
        fetch(`${API_BASE_URL}/datasets/training/status`, {
          headers: { Authorization: `Bearer ${localStorage.getItem('auth_token')}` },
        }),
      ]);

      if (datasetsRes.ok) {
        const data = await datasetsRes.json();
        setDatasets(data.datasets || []);
      }

      if (modelsRes.ok) {
        const data = await modelsRes.json();
        setModels(data.models || []);
        setActiveModelId(data.active_model_id);
      }

      if (statusRes.ok) {
        const data = await statusRes.json();
        setTrainingStatus(data);
      }
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Polling for training status
  useEffect(() => {
    if (trainingStatus?.is_training) {
      const interval = setInterval(fetchData, 5000);
      return () => clearInterval(interval);
    }
  }, [trainingStatus?.is_training, fetchData]);

  // Create dataset
  const handleCreateDataset = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/datasets`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
        },
        body: JSON.stringify({
          name: newDatasetName,
          description: newDatasetDescription,
        }),
      });

      if (response.ok) {
        setShowCreateDataset(false);
        setNewDatasetName('');
        setNewDatasetDescription('');
        fetchData();
      }
    } catch (error) {
      console.error('Failed to create dataset:', error);
    }
  };

  // Auto-build dataset
  const handleAutoBuild = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/datasets/auto-build`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
        },
        body: JSON.stringify({
          name: 'auto_dataset',
          val_split: 0.2,
        }),
      });

      if (response.ok) {
        fetchData();
        alert('Dataset created and built successfully!');
      }
    } catch (error) {
      console.error('Failed to auto-build:', error);
    }
  };

  // Build dataset
  const handleBuildDataset = async (datasetId: string) => {
    try {
      const response = await fetch(`${API_BASE_URL}/datasets/${datasetId}/build`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
        },
        body: JSON.stringify({
          val_split: 0.2,
          shuffle: true,
        }),
      });

      if (response.ok) {
        fetchData();
        alert('Dataset built successfully!');
      }
    } catch (error) {
      console.error('Failed to build dataset:', error);
    }
  };

  // Create model
  const handleCreateModel = async () => {
    try {
      const response = await fetch(`${API_BASE_URL}/datasets/models`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
        },
        body: JSON.stringify({
          name: newModelName,
          dataset_id: newModelDatasetId,
          model_type: newModelType,
          epochs: newModelEpochs,
        }),
      });

      if (response.ok) {
        setShowCreateModel(false);
        setNewModelName('');
        setNewModelDatasetId('');
        fetchData();
      }
    } catch (error) {
      console.error('Failed to create model:', error);
    }
  };

  // Start training
  const handleStartTraining = async (modelId: string) => {
    try {
      const response = await fetch(`${API_BASE_URL}/datasets/models/${modelId}/train`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
        },
      });

      if (response.ok) {
        fetchData();
      } else {
        const data = await response.json();
        alert(data.detail || 'Failed to start training');
      }
    } catch (error) {
      console.error('Failed to start training:', error);
    }
  };

  // Set active model
  const handleSetActive = async (modelId: string) => {
    try {
      const response = await fetch(`${API_BASE_URL}/datasets/models/${modelId}/set-active`, {
        method: 'POST',
        headers: {
          Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
        },
      });

      if (response.ok) {
        fetchData();
      }
    } catch (error) {
      console.error('Failed to set active model:', error);
    }
  };

  // Status badge component
  const StatusBadge = ({ status }: { status: string }) => {
    const colors: Record<string, string> = {
      draft: 'bg-gray-100 text-gray-600',
      ready: 'bg-green-100 text-green-600',
      training: 'bg-blue-100 text-blue-600',
      trained: 'bg-purple-100 text-purple-600',
      queued: 'bg-yellow-100 text-yellow-600',
      running: 'bg-blue-100 text-blue-600',
      completed: 'bg-green-100 text-green-600',
      failed: 'bg-red-100 text-red-600',
    };

    return (
      <span className={`px-2 py-1 rounded-full text-xs font-medium ${colors[status] || 'bg-gray-100 text-gray-600'}`}>
        {status}
      </span>
    );
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <header className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 py-4">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-2xl font-bold text-gray-900">
                📊 Datasets & Entraînement YOLO
              </h1>
              <p className="text-gray-600 mt-1">
                Gérez vos datasets visuels et entraînez des modèles YOLOv8
              </p>
            </div>
            <button
              onClick={fetchData}
              className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
            >
              <RefreshCw className="w-5 h-5 text-gray-600" />
            </button>
          </div>
        </div>
      </header>

      {/* Training Status Bar */}
      {trainingStatus?.is_training && trainingStatus.current_job && (
        <div className="bg-blue-50 border-b border-blue-100">
          <div className="max-w-7xl mx-auto px-4 py-3">
            <div className="flex items-center gap-4">
              <Loader2 className="w-5 h-5 animate-spin text-blue-500" />
              <span className="font-medium text-blue-700">Entraînement en cours</span>
              <div className="flex-1">
                <div className="bg-blue-200 rounded-full h-2">
                  <div
                    className="bg-blue-500 rounded-full h-2 transition-all"
                    style={{ width: `${trainingStatus.current_job.progress}%` }}
                  />
                </div>
              </div>
              <span className="text-blue-600 text-sm">
                Epoch {trainingStatus.current_job.current_epoch}/{trainingStatus.current_job.total_epochs} 
                ({Math.round(trainingStatus.current_job.progress)}%)
              </span>
            </div>
          </div>
        </div>
      )}

      {/* Tabs */}
      <div className="bg-white border-b">
        <div className="max-w-7xl mx-auto px-4">
          <div className="flex gap-4">
            {[
              { id: 'datasets', label: 'Datasets', icon: Database },
              { id: 'models', label: 'Modèles', icon: Zap },
              { id: 'training', label: 'Entraînement', icon: Play },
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
        {/* Datasets Tab */}
        {activeTab === 'datasets' && (
          <div className="space-y-4">
            {/* Actions */}
            <div className="flex gap-3">
              <button
                onClick={() => setShowCreateDataset(true)}
                className="flex items-center gap-2 px-4 py-2 bg-blue-500 hover:bg-blue-600 text-white rounded-lg font-medium transition-colors"
              >
                <Plus className="w-4 h-4" />
                Nouveau Dataset
              </button>
              <button
                onClick={handleAutoBuild}
                className="flex items-center gap-2 px-4 py-2 bg-green-500 hover:bg-green-600 text-white rounded-lg font-medium transition-colors"
              >
                <Sparkles className="w-4 h-4" />
                Auto-générer depuis approuvés
              </button>
              <button
                onClick={() => setShowImportDataset(true)}
                className="flex items-center gap-2 px-4 py-2 border border-gray-300 hover:bg-gray-50 rounded-lg font-medium transition-colors"
              >
                <Upload className="w-4 h-4" />
                Importer
              </button>
            </div>

            {/* Datasets Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {datasets.map((dataset) => (
                <div key={dataset.id} className="bg-white rounded-xl border shadow-sm p-4">
                  <div className="flex items-start justify-between mb-3">
                    <div>
                      <h3 className="font-semibold text-gray-900">{dataset.name}</h3>
                      <p className="text-sm text-gray-500">{dataset.version}</p>
                    </div>
                    <StatusBadge status={dataset.status} />
                  </div>

                  {dataset.description && (
                    <p className="text-sm text-gray-600 mb-3">{dataset.description}</p>
                  )}

                  <div className="grid grid-cols-2 gap-2 text-sm mb-4">
                    <div className="bg-gray-50 rounded-lg p-2 text-center">
                      <div className="font-semibold text-gray-900">{dataset.image_count}</div>
                      <div className="text-gray-500 text-xs">Images</div>
                    </div>
                    <div className="bg-gray-50 rounded-lg p-2 text-center">
                      <div className="font-semibold text-gray-900">{dataset.class_count}</div>
                      <div className="text-gray-500 text-xs">Classes</div>
                    </div>
                  </div>

                  {dataset.classes && dataset.classes.length > 0 && (
                    <div className="flex flex-wrap gap-1 mb-3">
                      {dataset.classes.slice(0, 5).map((cls) => (
                        <span key={cls.id} className="px-2 py-0.5 bg-blue-50 text-blue-600 rounded text-xs">
                          {cls.name}
                        </span>
                      ))}
                      {dataset.classes.length > 5 && (
                        <span className="px-2 py-0.5 bg-gray-100 text-gray-500 rounded text-xs">
                          +{dataset.classes.length - 5}
                        </span>
                      )}
                    </div>
                  )}

                  <div className="flex gap-2">
                    {dataset.status === 'draft' && (
                      <button
                        onClick={() => handleBuildDataset(dataset.id)}
                        className="flex-1 flex items-center justify-center gap-1 px-3 py-2 bg-blue-500 hover:bg-blue-600 text-white rounded-lg text-sm font-medium transition-colors"
                      >
                        <Settings className="w-4 h-4" />
                        Construire
                      </button>
                    )}
                    {(dataset.status === 'ready' || dataset.status === 'trained') && (
                      <button
                        onClick={() => {
                          setNewModelDatasetId(dataset.id);
                          setShowCreateModel(true);
                        }}
                        className="flex-1 flex items-center justify-center gap-1 px-3 py-2 bg-green-500 hover:bg-green-600 text-white rounded-lg text-sm font-medium transition-colors"
                      >
                        <Zap className="w-4 h-4" />
                        Entraîner
                      </button>
                    )}
                  </div>
                </div>
              ))}

              {datasets.length === 0 && (
                <div className="col-span-full bg-white rounded-xl border p-12 text-center">
                  <Database className="w-12 h-12 mx-auto text-gray-300 mb-4" />
                  <h3 className="font-semibold text-gray-700 mb-2">Aucun dataset</h3>
                  <p className="text-gray-500 text-sm">
                    Créez votre premier dataset pour commencer
                  </p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Models Tab */}
        {activeTab === 'models' && (
          <div className="space-y-4">
            <div className="flex gap-3">
              <button
                onClick={() => setShowCreateModel(true)}
                className="flex items-center gap-2 px-4 py-2 bg-blue-500 hover:bg-blue-600 text-white rounded-lg font-medium transition-colors"
              >
                <Plus className="w-4 h-4" />
                Nouveau Modèle
              </button>
            </div>

            {/* Models Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              {models.map((model) => (
                <div
                  key={model.id}
                  className={`bg-white rounded-xl border shadow-sm p-4 ${
                    model.is_active ? 'ring-2 ring-green-500' : ''
                  }`}
                >
                  <div className="flex items-start justify-between mb-3">
                    <div className="flex items-center gap-2">
                      {model.is_active && <Star className="w-5 h-5 text-green-500 fill-green-500" />}
                      <div>
                        <h3 className="font-semibold text-gray-900">{model.name}</h3>
                        <p className="text-sm text-gray-500">{model.version} • {model.model_type}</p>
                      </div>
                    </div>
                    <StatusBadge status={model.status} />
                  </div>

                  <div className="text-sm text-gray-600 mb-3">
                    Dataset: {model.dataset_version}
                  </div>

                  {model.metrics && (
                    <div className="grid grid-cols-4 gap-2 text-sm mb-4">
                      <div className="bg-gray-50 rounded-lg p-2 text-center">
                        <div className="font-semibold text-gray-900">
                          {model.metrics.mAP50 ? (model.metrics.mAP50 * 100).toFixed(1) : '-'}%
                        </div>
                        <div className="text-gray-500 text-xs">mAP50</div>
                      </div>
                      <div className="bg-gray-50 rounded-lg p-2 text-center">
                        <div className="font-semibold text-gray-900">
                          {model.metrics['mAP50-95'] ? (model.metrics['mAP50-95'] * 100).toFixed(1) : '-'}%
                        </div>
                        <div className="text-gray-500 text-xs">mAP50-95</div>
                      </div>
                      <div className="bg-gray-50 rounded-lg p-2 text-center">
                        <div className="font-semibold text-gray-900">
                          {model.metrics.precision ? (model.metrics.precision * 100).toFixed(1) : '-'}%
                        </div>
                        <div className="text-gray-500 text-xs">Précision</div>
                      </div>
                      <div className="bg-gray-50 rounded-lg p-2 text-center">
                        <div className="font-semibold text-gray-900">
                          {model.metrics.recall ? (model.metrics.recall * 100).toFixed(1) : '-'}%
                        </div>
                        <div className="text-gray-500 text-xs">Recall</div>
                      </div>
                    </div>
                  )}

                  <div className="flex gap-2">
                    {model.status === 'queued' && (
                      <button
                        onClick={() => handleStartTraining(model.id)}
                        className="flex-1 flex items-center justify-center gap-1 px-3 py-2 bg-blue-500 hover:bg-blue-600 text-white rounded-lg text-sm font-medium transition-colors"
                      >
                        <Play className="w-4 h-4" />
                        Démarrer
                      </button>
                    )}
                    {model.status === 'completed' && !model.is_active && (
                      <button
                        onClick={() => handleSetActive(model.id)}
                        className="flex-1 flex items-center justify-center gap-1 px-3 py-2 bg-green-500 hover:bg-green-600 text-white rounded-lg text-sm font-medium transition-colors"
                      >
                        <Star className="w-4 h-4" />
                        Activer
                      </button>
                    )}
                    {model.is_active && (
                      <span className="flex-1 flex items-center justify-center gap-1 px-3 py-2 bg-green-100 text-green-700 rounded-lg text-sm font-medium">
                        <CheckCircle className="w-4 h-4" />
                        Modèle actif
                      </span>
                    )}
                  </div>
                </div>
              ))}

              {models.length === 0 && (
                <div className="col-span-full bg-white rounded-xl border p-12 text-center">
                  <Zap className="w-12 h-12 mx-auto text-gray-300 mb-4" />
                  <h3 className="font-semibold text-gray-700 mb-2">Aucun modèle</h3>
                  <p className="text-gray-500 text-sm">
                    Créez un modèle et lancez l&apos;entraînement
                  </p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Training Tab */}
        {activeTab === 'training' && (
          <div className="space-y-4">
            {/* Current Training */}
            {trainingStatus?.is_training && trainingStatus.current_job ? (
              <div className="bg-white rounded-xl border shadow-sm p-6">
                <h3 className="font-semibold text-gray-900 mb-4 flex items-center gap-2">
                  <Loader2 className="w-5 h-5 animate-spin text-blue-500" />
                  Entraînement en cours
                </h3>
                <div className="space-y-4">
                  <div className="flex justify-between text-sm">
                    <span>Progress</span>
                    <span>{Math.round(trainingStatus.current_job.progress)}%</span>
                  </div>
                  <div className="bg-gray-200 rounded-full h-3">
                    <div
                      className="bg-blue-500 rounded-full h-3 transition-all"
                      style={{ width: `${trainingStatus.current_job.progress}%` }}
                    />
                  </div>
                  <div className="grid grid-cols-3 gap-4 text-center">
                    <div>
                      <div className="font-semibold text-gray-900">
                        {trainingStatus.current_job.current_epoch}
                      </div>
                      <div className="text-gray-500 text-sm">Epoch actuel</div>
                    </div>
                    <div>
                      <div className="font-semibold text-gray-900">
                        {trainingStatus.current_job.total_epochs}
                      </div>
                      <div className="text-gray-500 text-sm">Total epochs</div>
                    </div>
                    <div>
                      <div className="font-semibold text-gray-900">
                        {trainingStatus.current_job.status}
                      </div>
                      <div className="text-gray-500 text-sm">Status</div>
                    </div>
                  </div>
                </div>
              </div>
            ) : (
              <div className="bg-white rounded-xl border p-12 text-center">
                <Clock className="w-12 h-12 mx-auto text-gray-300 mb-4" />
                <h3 className="font-semibold text-gray-700 mb-2">Aucun entraînement en cours</h3>
                <p className="text-gray-500 text-sm">
                  Sélectionnez un modèle et lancez l&apos;entraînement
                </p>
              </div>
            )}

            {/* Pending Jobs */}
            {trainingStatus?.pending_jobs && trainingStatus.pending_jobs.length > 0 && (
              <div className="bg-white rounded-xl border shadow-sm p-6">
                <h3 className="font-semibold text-gray-900 mb-4">Jobs en attente</h3>
                <div className="space-y-2">
                  {trainingStatus.pending_jobs.map((job) => (
                    <div key={job.id} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                      <span className="font-medium">{job.id}</span>
                      <StatusBadge status={job.status} />
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </main>

      {/* Create Dataset Modal */}
      {showCreateDataset && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-2xl p-6 w-full max-w-md">
            <h2 className="text-xl font-bold mb-4">Nouveau Dataset</h2>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Nom</label>
                <input
                  type="text"
                  value={newDatasetName}
                  onChange={(e) => setNewDatasetName(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                  placeholder="mon_dataset"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
                <textarea
                  value={newDatasetDescription}
                  onChange={(e) => setNewDatasetDescription(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                  rows={3}
                  placeholder="Description optionnelle..."
                />
              </div>
            </div>
            <div className="flex gap-3 mt-6">
              <button
                onClick={() => setShowCreateDataset(false)}
                className="flex-1 px-4 py-2 border rounded-lg hover:bg-gray-50"
              >
                Annuler
              </button>
              <button
                onClick={handleCreateDataset}
                className="flex-1 px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600"
              >
                Créer
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Import Dataset Modal */}
      {showImportDataset && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-2xl p-6 w-full max-w-md">
            <h2 className="text-xl font-bold mb-4">Importer un Dataset</h2>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Nom du dataset</label>
                <input
                  type="text"
                  value={importDatasetName}
                  onChange={(e) => setImportDatasetName(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                  placeholder="mon_dataset_importe"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Format</label>
                <select
                  value={importFormat}
                  onChange={(e) => setImportFormat(e.target.value as 'yolo' | 'coco')}
                  className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                >
                  <option value="yolo">YOLO (dossiers images/ + labels/)</option>
                  <option value="coco">COCO JSON</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Fichier ZIP</label>
                <input
                  type="file"
                  accept=".zip"
                  onChange={(e) => setImportFile(e.target.files?.[0] || null)}
                  className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                />
                <p className="text-xs text-gray-500 mt-1">
                  Le ZIP doit contenir: images/ et labels/ (YOLO) ou annotations.json (COCO)
                </p>
              </div>
            </div>
            <div className="flex gap-3 mt-6">
              <button
                onClick={() => {
                  setShowImportDataset(false);
                  setImportFile(null);
                  setImportDatasetName('');
                }}
                className="flex-1 px-4 py-2 border rounded-lg hover:bg-gray-50"
              >
                Annuler
              </button>
              <button
                onClick={async () => {
                  if (!importFile || !importDatasetName) return;
                  setIsImporting(true);
                  try {
                    const formData = new FormData();
                    formData.append('dataset_file', importFile);
                    formData.append('import_config', JSON.stringify({
                      source_format: importFormat,
                      target_dataset_name: importDatasetName,
                    }));
                    const response = await fetch(`${API_BASE_URL}/datasets/import`, {
                      method: 'POST',
                      headers: {
                        Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
                      },
                      body: formData,
                    });
                    if (response.ok) {
                      setShowImportDataset(false);
                      setImportFile(null);
                      setImportDatasetName('');
                      fetchData();
                      alert('Dataset importé avec succès!');
                    } else {
                      const data = await response.json();
                      alert(data.detail || 'Erreur lors de l\'import');
                    }
                  } catch (error) {
                    console.error('Import failed:', error);
                    alert('Erreur lors de l\'import');
                  } finally {
                    setIsImporting(false);
                  }
                }}
                disabled={!importFile || !importDatasetName || isImporting}
                className="flex-1 px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:opacity-50 flex items-center justify-center gap-2"
              >
                {isImporting && <Loader2 className="w-4 h-4 animate-spin" />}
                {isImporting ? 'Import en cours...' : 'Importer'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* Create Model Modal */}
      {showCreateModel && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-2xl p-6 w-full max-w-md">
            <h2 className="text-xl font-bold mb-4">Nouveau Modèle</h2>
            <div className="space-y-4">
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Nom</label>
                <input
                  type="text"
                  value={newModelName}
                  onChange={(e) => setNewModelName(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                  placeholder="mon_modele"
                />
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Dataset</label>
                <select
                  value={newModelDatasetId}
                  onChange={(e) => setNewModelDatasetId(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                >
                  <option value="">Sélectionner...</option>
                  {datasets
                    .filter((d) => d.status === 'ready' || d.status === 'trained')
                    .map((d) => (
                      <option key={d.id} value={d.id}>
                        {d.name} ({d.version})
                      </option>
                    ))}
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Type de modèle</label>
                <select
                  value={newModelType}
                  onChange={(e) => setNewModelType(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                >
                  <option value="yolov8n">YOLOv8n (Nano - rapide)</option>
                  <option value="yolov8s">YOLOv8s (Small)</option>
                  <option value="yolov8m">YOLOv8m (Medium)</option>
                  <option value="yolov8l">YOLOv8l (Large)</option>
                  <option value="yolov8x">YOLOv8x (XLarge - précis)</option>
                </select>
              </div>
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Epochs: {newModelEpochs}
                </label>
                <input
                  type="range"
                  min={10}
                  max={300}
                  value={newModelEpochs}
                  onChange={(e) => setNewModelEpochs(parseInt(e.target.value))}
                  className="w-full"
                />
              </div>
            </div>
            <div className="flex gap-3 mt-6">
              <button
                onClick={() => setShowCreateModel(false)}
                className="flex-1 px-4 py-2 border rounded-lg hover:bg-gray-50"
              >
                Annuler
              </button>
              <button
                onClick={handleCreateModel}
                disabled={!newModelName || !newModelDatasetId}
                className="flex-1 px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:opacity-50"
              >
                Créer
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

