'use client';

import React, { useEffect, useState, useCallback } from 'react';
import { useRequireRole } from '@/contexts/AuthContext';
import {
  AlertTriangle,
  RefreshCw,
  Loader2,
  TrendingUp,
  Database,
  PlayCircle,
  CheckCircle2,
  RotateCcw,
  Zap,
  Calendar,
  User,
  ArrowRight,
  Clock,
  Shield,
  Activity
} from 'lucide-react';
import { toast } from 'sonner';
import Link from 'next/link';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface FeedbackStats {
  total_corrections: number;
  corrections_since_last_training: number;
  training_threshold: number;
  training_recommended: boolean;
  last_training_date: string | null;
}

interface ModelVersion {
  version_id: string;
  model_path: string;
  created_at: string;
  is_active: boolean;
  accuracy: number | null;
  f1_score: number | null;
  training_samples: number;
  notes: string | null;
}

interface PipelineRun {
  run_id: string;
  status: string;
  started_at: string;
  completed_at: string | null;
  error_message: string | null;
  samples_used: number;
  old_version: string | null;
  new_version: string | null;
  metrics: {
    accuracy?: number;
    f1?: number;
    training_time?: number;
  } | null;
}

interface FeedbackEntry {
  id: string;
  claim_id: string;
  predicted_label: string;
  corrected_label: string;
  operator_id: string;
  created_at: string;
  notes?: string;
}

interface RegistryInfo {
  active_model: ModelVersion | null;
  total_versions: number;
  versions_history: ModelVersion[];
}

interface PipelineInfo {
  is_training: boolean;
  current_run: PipelineRun | null;
  recent_runs: PipelineRun[];
}

export default function FeedbackMonitoringPage() {
  const { hasAccess, isLoading: authLoading } = useRequireRole('admin');
  
  const [stats, setStats] = useState<FeedbackStats | null>(null);
  const [recentFeedback, setRecentFeedback] = useState<FeedbackEntry[]>([]);
  const [registryInfo, setRegistryInfo] = useState<RegistryInfo | null>(null);
  const [pipelineInfo, setPipelineInfo] = useState<PipelineInfo | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [isTraining, setIsTraining] = useState(false);
  const [isSwapping, setIsSwapping] = useState(false);
  const [selectedVersion, setSelectedVersion] = useState<string>('');

  const fetchData = useCallback(async () => {
    try {
      setIsLoading(true);
      
      const [statsRes, feedbackRes, registryRes, pipelineRes] = await Promise.all([
        fetch(`${API_BASE_URL}/feedback/stats`),
        fetch(`${API_BASE_URL}/feedback/recent?limit=10`),
        fetch(`${API_BASE_URL}/feedback/models/registry`),
        fetch(`${API_BASE_URL}/feedback/pipeline/status`),
      ]);

      if (statsRes.ok) {
        setStats(await statsRes.json());
      }
      if (feedbackRes.ok) {
        setRecentFeedback(await feedbackRes.json());
      }
      if (registryRes.ok) {
        setRegistryInfo(await registryRes.json());
      }
      if (pipelineRes.ok) {
        setPipelineInfo(await pipelineRes.json());
      }
    } catch (error) {
      console.error('Failed to fetch feedback data:', error);
      toast.error('Erreur lors du chargement des données');
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    if (hasAccess) {
      fetchData();
      
      // Auto-refresh every 30 seconds
      const interval = setInterval(fetchData, 30000);
      return () => clearInterval(interval);
    }
  }, [hasAccess, fetchData]);

  const handleTriggerTraining = async () => {
    if (!confirm('Êtes-vous sûr de vouloir lancer le réentraînement du modèle ?')) {
      return;
    }

    setIsTraining(true);
    try {
      const response = await fetch(`${API_BASE_URL}/feedback/trigger-training`, {
        method: 'POST',
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Erreur lors du déclenchement');
      }

      const result = await response.json();
      toast.success(`Entraînement lancé (Run ID: ${result.run_id})`);
      
      // Refresh data
      setTimeout(fetchData, 2000);
    } catch (error) {
      console.error('Training trigger error:', error);
      toast.error(error instanceof Error ? error.message : 'Erreur lors du déclenchement');
    } finally {
      setIsTraining(false);
    }
  };

  const handleSwapModel = async (versionId: string) => {
    if (!confirm(`Êtes-vous sûr de vouloir activer la version ${versionId} ?`)) {
      return;
    }

    setIsSwapping(true);
    try {
      const response = await fetch(`${API_BASE_URL}/feedback/models/swap`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ version_id: versionId }),
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Erreur lors du changement');
      }

      toast.success('Modèle activé avec succès');
      fetchData();
    } catch (error) {
      console.error('Model swap error:', error);
      toast.error(error instanceof Error ? error.message : 'Erreur lors du changement');
    } finally {
      setIsSwapping(false);
    }
  };

  const handleRollback = async () => {
    if (!confirm('Êtes-vous sûr de vouloir revenir à la version précédente ?')) {
      return;
    }

    try {
      const response = await fetch(`${API_BASE_URL}/feedback/models/rollback`, {
        method: 'POST',
      });

      if (!response.ok) {
        const error = await response.json();
        throw new Error(error.detail || 'Erreur lors du rollback');
      }

      toast.success('Rollback effectué avec succès');
      fetchData();
    } catch (error) {
      console.error('Rollback error:', error);
      toast.error(error instanceof Error ? error.message : 'Erreur lors du rollback');
    }
  };

  if (authLoading || !hasAccess) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 via-white to-blue-50">
      {/* Header */}
      <header className="bg-white/80 backdrop-blur-lg border-b border-gray-100 sticky top-0 z-40">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-4">
              <Link href="/admin/dashboard" className="text-gray-500 hover:text-gray-700">
                ← Retour
              </Link>
              <div className="flex items-center gap-3">
                <div className="p-2 bg-gradient-to-br from-orange-500 to-red-600 rounded-xl shadow-lg">
                  <Activity className="w-6 h-6 text-white" />
                </div>
                <div>
                  <h1 className="text-xl font-bold text-gray-900">Feedback Loop</h1>
                  <p className="text-sm text-gray-500">Amélioration continue du modèle IA</p>
                </div>
              </div>
            </div>
            <button
              onClick={fetchData}
              disabled={isLoading}
              className="flex items-center gap-2 px-4 py-2 bg-gray-100 hover:bg-gray-200 rounded-lg transition-colors"
            >
              <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
              Actualiser
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8">
        {/* Stats Cards */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
          <div className="bg-white rounded-2xl border border-gray-100 p-6 shadow-sm">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-3 bg-orange-100 rounded-xl">
                <AlertTriangle className="w-6 h-6 text-orange-600" />
              </div>
              <span className="text-gray-600 font-medium">Corrections totales</span>
            </div>
            <p className="text-3xl font-bold text-gray-900">{stats?.total_corrections || 0}</p>
          </div>

          <div className="bg-white rounded-2xl border border-gray-100 p-6 shadow-sm">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-3 bg-blue-100 rounded-xl">
                <Database className="w-6 h-6 text-blue-600" />
              </div>
              <span className="text-gray-600 font-medium">Depuis dernier entraînement</span>
            </div>
            <p className="text-3xl font-bold text-gray-900">
              {stats?.corrections_since_last_training || 0}
              <span className="text-lg text-gray-400 font-normal"> / {stats?.training_threshold || 50}</span>
            </p>
            {/* Progress bar */}
            <div className="mt-3 h-2 bg-gray-100 rounded-full overflow-hidden">
              <div 
                className={`h-full rounded-full transition-all ${
                  stats?.training_recommended ? 'bg-green-500' : 'bg-blue-500'
                }`}
                style={{ 
                  width: `${Math.min(100, ((stats?.corrections_since_last_training || 0) / (stats?.training_threshold || 50)) * 100)}%` 
                }}
              />
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-gray-100 p-6 shadow-sm">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-3 bg-green-100 rounded-xl">
                <Shield className="w-6 h-6 text-green-600" />
              </div>
              <span className="text-gray-600 font-medium">Modèle actif</span>
            </div>
            <p className="text-lg font-bold text-gray-900 truncate">
              {registryInfo?.active_model?.version_id || 'Aucun'}
            </p>
            {registryInfo?.active_model?.accuracy && (
              <p className="text-sm text-gray-500 mt-1">
                Précision: {(registryInfo.active_model.accuracy * 100).toFixed(1)}%
              </p>
            )}
          </div>

          <div className="bg-white rounded-2xl border border-gray-100 p-6 shadow-sm">
            <div className="flex items-center gap-3 mb-4">
              <div className="p-3 bg-purple-100 rounded-xl">
                <TrendingUp className="w-6 h-6 text-purple-600" />
              </div>
              <span className="text-gray-600 font-medium">Versions</span>
            </div>
            <p className="text-3xl font-bold text-gray-900">{registryInfo?.total_versions || 0}</p>
          </div>
        </div>

        {/* Training Recommendation Banner */}
        {stats?.training_recommended && (
          <div className="bg-gradient-to-r from-green-500 to-emerald-600 rounded-2xl p-6 text-white shadow-lg">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-4">
                <div className="p-3 bg-white/20 rounded-xl">
                  <Zap className="w-6 h-6" />
                </div>
                <div>
                  <h3 className="text-lg font-semibold">Réentraînement recommandé</h3>
                  <p className="text-white/80">
                    {stats.corrections_since_last_training} corrections accumulées. 
                    Il est temps d'améliorer le modèle !
                  </p>
                </div>
              </div>
              <button
                onClick={handleTriggerTraining}
                disabled={isTraining || pipelineInfo?.is_training}
                className="flex items-center gap-2 px-6 py-3 bg-white text-green-700 font-semibold rounded-xl hover:bg-white/90 transition-colors disabled:opacity-50"
              >
                {isTraining || pipelineInfo?.is_training ? (
                  <>
                    <Loader2 className="w-5 h-5 animate-spin" />
                    En cours...
                  </>
                ) : (
                  <>
                    <PlayCircle className="w-5 h-5" />
                    Lancer le réentraînement
                  </>
                )}
              </button>
            </div>
          </div>
        )}

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Recent Feedback */}
          <div className="bg-white rounded-2xl border border-gray-100 shadow-sm overflow-hidden">
            <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
              <h2 className="font-semibold text-gray-900">Corrections récentes</h2>
              <span className="text-sm text-gray-500">{recentFeedback.length} entrées</span>
            </div>
            <div className="divide-y divide-gray-50 max-h-96 overflow-y-auto">
              {recentFeedback.length === 0 ? (
                <div className="p-8 text-center text-gray-500">
                  Aucune correction enregistrée
                </div>
              ) : (
                recentFeedback.map((entry) => (
                  <div key={entry.id} className="p-4 hover:bg-gray-50 transition-colors">
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-2">
                        <span className="px-2 py-1 text-xs font-medium bg-red-100 text-red-700 rounded-full line-through">
                          {entry.predicted_label}
                        </span>
                        <ArrowRight className="w-4 h-4 text-gray-400" />
                        <span className="px-2 py-1 text-xs font-medium bg-green-100 text-green-700 rounded-full">
                          {entry.corrected_label}
                        </span>
                      </div>
                      <div className="flex items-center gap-2 text-xs text-gray-500">
                        <User className="w-3 h-3" />
                        {entry.operator_id}
                      </div>
                    </div>
                    <div className="flex items-center gap-2 text-xs text-gray-400">
                      <Calendar className="w-3 h-3" />
                      {new Date(entry.created_at).toLocaleString('fr-FR')}
                    </div>
                    {entry.notes && (
                      <p className="mt-2 text-sm text-gray-600 italic">"{entry.notes}"</p>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>

          {/* Model Registry */}
          <div className="bg-white rounded-2xl border border-gray-100 shadow-sm overflow-hidden">
            <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
              <h2 className="font-semibold text-gray-900">Registre des modèles</h2>
              <button
                onClick={handleRollback}
                disabled={!registryInfo?.active_model}
                className="flex items-center gap-1 px-3 py-1.5 text-sm text-orange-700 hover:bg-orange-50 rounded-lg transition-colors disabled:opacity-50"
              >
                <RotateCcw className="w-3.5 h-3.5" />
                Rollback
              </button>
            </div>
            <div className="divide-y divide-gray-50 max-h-96 overflow-y-auto">
              {(!registryInfo?.versions_history || registryInfo.versions_history.length === 0) ? (
                <div className="p-8 text-center text-gray-500">
                  Aucune version enregistrée
                </div>
              ) : (
                registryInfo.versions_history.map((version) => (
                  <div 
                    key={version.version_id} 
                    className={`p-4 transition-colors ${version.is_active ? 'bg-green-50' : 'hover:bg-gray-50'}`}
                  >
                    <div className="flex items-center justify-between mb-2">
                      <div className="flex items-center gap-2">
                        <span className="font-mono text-sm font-medium text-gray-900">
                          {version.version_id}
                        </span>
                        {version.is_active && (
                          <span className="px-2 py-0.5 text-xs font-medium bg-green-100 text-green-700 rounded-full flex items-center gap-1">
                            <CheckCircle2 className="w-3 h-3" />
                            Actif
                          </span>
                        )}
                      </div>
                      {!version.is_active && (
                        <button
                          onClick={() => handleSwapModel(version.version_id)}
                          disabled={isSwapping}
                          className="text-xs text-blue-600 hover:text-blue-800 font-medium"
                        >
                          Activer
                        </button>
                      )}
                    </div>
                    <div className="flex items-center gap-4 text-xs text-gray-500">
                      <span className="flex items-center gap-1">
                        <Clock className="w-3 h-3" />
                        {new Date(version.created_at).toLocaleDateString('fr-FR')}
                      </span>
                      {version.accuracy && (
                        <span>Précision: {(version.accuracy * 100).toFixed(1)}%</span>
                      )}
                      {version.f1_score && (
                        <span>F1: {(version.f1_score * 100).toFixed(1)}%</span>
                      )}
                      <span>{version.training_samples} échantillons</span>
                    </div>
                    {version.notes && (
                      <p className="mt-1 text-xs text-gray-400">{version.notes}</p>
                    )}
                  </div>
                ))
              )}
            </div>
          </div>
        </div>

        {/* Pipeline Status */}
        {pipelineInfo && (
          <div className="bg-white rounded-2xl border border-gray-100 shadow-sm overflow-hidden">
            <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
              <h2 className="font-semibold text-gray-900">Pipeline d'entraînement</h2>
              {pipelineInfo.is_training && (
                <span className="flex items-center gap-2 px-3 py-1.5 bg-blue-100 text-blue-700 rounded-full text-sm font-medium">
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Entraînement en cours
                </span>
              )}
            </div>
            
            {pipelineInfo.current_run && (
              <div className="p-6 bg-blue-50 border-b border-blue-100">
                <h3 className="font-medium text-blue-900 mb-3">Run actuel</h3>
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                  <div>
                    <span className="text-blue-600">ID:</span>
                    <p className="font-mono text-blue-900">{pipelineInfo.current_run.run_id}</p>
                  </div>
                  <div>
                    <span className="text-blue-600">Status:</span>
                    <p className="font-medium text-blue-900">{pipelineInfo.current_run.status}</p>
                  </div>
                  <div>
                    <span className="text-blue-600">Échantillons:</span>
                    <p className="font-medium text-blue-900">{pipelineInfo.current_run.samples_used}</p>
                  </div>
                  <div>
                    <span className="text-blue-600">Démarré:</span>
                    <p className="text-blue-900">
                      {new Date(pipelineInfo.current_run.started_at).toLocaleTimeString('fr-FR')}
                    </p>
                  </div>
                </div>
              </div>
            )}

            <div className="p-6">
              <h3 className="font-medium text-gray-900 mb-4">Historique des runs</h3>
              {(!pipelineInfo.recent_runs || pipelineInfo.recent_runs.length === 0) ? (
                <p className="text-gray-500 text-sm">Aucun entraînement effectué</p>
              ) : (
                <div className="space-y-3">
                  {pipelineInfo.recent_runs.map((run) => (
                    <div key={run.run_id} className="flex items-center justify-between p-3 bg-gray-50 rounded-xl">
                      <div className="flex items-center gap-4">
                        <span className={`w-2 h-2 rounded-full ${
                          run.status === 'completed' ? 'bg-green-500' :
                          run.status === 'failed' ? 'bg-red-500' :
                          'bg-blue-500'
                        }`} />
                        <span className="font-mono text-sm text-gray-700">{run.run_id}</span>
                        <span className={`text-sm ${
                          run.status === 'completed' ? 'text-green-600' :
                          run.status === 'failed' ? 'text-red-600' :
                          'text-blue-600'
                        }`}>
                          {run.status}
                        </span>
                      </div>
                      <div className="flex items-center gap-4 text-sm text-gray-500">
                        {run.metrics?.accuracy && (
                          <span>Précision: {(run.metrics.accuracy * 100).toFixed(1)}%</span>
                        )}
                        <span>{run.samples_used} échantillons</span>
                        <span>{new Date(run.started_at).toLocaleDateString('fr-FR')}</span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
