'use client';

import { useState, useEffect } from 'react';
import { Download, Eye, X, RefreshCw, Tag } from 'lucide-react';
import Link from 'next/link';
import { getRecentClaims, RecentClaim } from '@/lib/api-client';

// Category color mapping
const CATEGORY_COLORS: Record<string, string> = {
  'Maintenance': 'bg-orange-100 text-orange-700',
  'Qualité': 'bg-purple-100 text-purple-700',
  'IT': 'bg-blue-100 text-blue-700',
  'Logistique': 'bg-green-100 text-green-700',
  'SAV': 'bg-yellow-100 text-yellow-700',
  'HSE': 'bg-red-100 text-red-700',
  'Classification': 'bg-gray-100 text-gray-700',
};

export default function SubmissionsPage() {
  const [submissions, setSubmissions] = useState<RecentClaim[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  // Charger les soumissions depuis FastAPI
  const fetchSubmissions = async () => {
    setLoading(true);
    setError(null);
    try {
      // Fetch more claims for the full list page (100 instead of 5)
      const data = await getRecentClaims(100);
      setSubmissions(data);
    } catch (err: unknown) {
      const apiError = err as { detail?: string; status?: number };
      console.error('Erreur lors du chargement:', apiError.detail || err);
      setError(apiError.detail || 'Impossible de charger les réclamations. Vérifiez que le serveur API est actif.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchSubmissions();
  }, []);

  /**
   * Télécharge les données au format YOLO (.txt)
   */
  const downloadYoloFormat = () => {
    // For YOLO format, we'd need to read the actual label files
    // For now, export basic info
    const lines = submissions.map(s => `# ${s.submission_id}: ${s.predicted_category || 'Unknown'}`).join('\n');
    const blob = new Blob([lines], { type: 'text/plain' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `annotations-${new Date().toISOString().split('T')[0]}.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  /**
   * Télécharge les données complètes en JSON
   */
  const downloadJsonFormat = () => {
    const json = JSON.stringify(submissions, null, 2);
    const blob = new Blob([json], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `submissions-${new Date().toISOString().split('T')[0]}.json`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  /**
   * Détail d'une soumission
   */
  const selected = submissions.find(s => s.submission_id === selectedId);

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 py-8 px-4">
      <div className="max-w-6xl mx-auto">
        {/* En-tête */}
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-3xl font-bold text-gray-900 mb-2">
              Réclamations collectées
            </h1>
            <p className="text-gray-600">
              {submissions.length} soumission{submissions.length !== 1 ? 's' : ''}
            </p>
          </div>
          <div className="flex gap-3">
            <button
              onClick={fetchSubmissions}
              disabled={loading}
              className="flex items-center gap-2 bg-gray-100 hover:bg-gray-200 text-gray-700 px-4 py-2 rounded-lg font-medium transition-colors disabled:opacity-50"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
              Rafraîchir
            </button>
            <Link
              href="/"
              className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg font-medium transition-colors"
            >
              Nouvelle réclamation
            </Link>
          </div>
        </div>

        {/* Error message */}
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-700 rounded-xl p-4 mb-6">
            {error}
          </div>
        )}

        {/* Actions */}
        {submissions.length > 0 && (
          <div className="bg-white rounded-xl shadow-lg p-4 mb-6 flex gap-3 flex-wrap">
            <button
              onClick={downloadYoloFormat}
              className="flex items-center gap-2 bg-blue-100 hover:bg-blue-200 text-blue-700 px-4 py-2 rounded-lg font-medium transition-colors"
            >
              <Download className="w-4 h-4" />
              Télécharger YOLO (.txt)
            </button>
            <button
              onClick={downloadJsonFormat}
              className="flex items-center gap-2 bg-green-100 hover:bg-green-200 text-green-700 px-4 py-2 rounded-lg font-medium transition-colors"
            >
              <Download className="w-4 h-4" />
              Télécharger JSON
            </button>
          </div>
        )}

        {/* Contenu principal */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Liste des soumissions */}
          <div className="lg:col-span-2">
            {loading ? (
              <div className="bg-white rounded-xl shadow-lg p-8 text-center">
                <div className="inline-block w-8 h-8 border-4 border-blue-300 border-t-blue-600 rounded-full animate-spin mb-4" />
                <p className="text-gray-600">Chargement des soumissions...</p>
              </div>
            ) : submissions.length === 0 ? (
              <div className="bg-white rounded-xl shadow-lg p-8 text-center">
                <p className="text-gray-500 mb-4">Aucune soumission pour le moment</p>
                <Link
                  href="/"
                  className="inline-block bg-blue-600 hover:bg-blue-700 text-white px-6 py-2 rounded-lg font-medium transition-colors"
                >
                  Démarrer
                </Link>
              </div>
            ) : (
              <div className="space-y-3">
                {submissions.map(submission => (
                  <button
                    key={submission.submission_id}
                    onClick={() => setSelectedId(submission.submission_id)}
                    className={`w-full text-left p-4 rounded-lg border-2 transition-all ${
                      selectedId === submission.submission_id
                        ? 'border-blue-600 bg-blue-50'
                        : 'border-gray-200 bg-white hover:border-blue-300'
                    }`}
                  >
                    <div className="flex items-start justify-between">
                      <div className="flex-1">
                        <p className="font-semibold text-gray-900 truncate">
                          {submission.description.substring(0, 50)}
                          {submission.description.length > 50 ? '...' : ''}
                        </p>
                        <div className="flex items-center gap-2 mt-2">
                          {submission.predicted_category && (
                            <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium ${CATEGORY_COLORS[submission.predicted_category] || 'bg-gray-100 text-gray-600'}`}>
                              <Tag className="w-3 h-3" />
                              {submission.predicted_category}
                            </span>
                          )}
                          <span className="text-sm text-gray-500">
                            {new Date(submission.timestamp).toLocaleString('fr-FR')}
                          </span>
                        </div>
                        <p className="text-xs text-gray-400 mt-1">
                          ID: {submission.submission_id.substring(0, 12)}...
                        </p>
                      </div>
                      <Eye className="w-4 h-4 text-gray-400 flex-shrink-0 ml-2" />
                    </div>
                  </button>
                ))}
              </div>
            )}
          </div>

          {/* Détail de la soumission sélectionnée */}
          {selected ? (
            <div className="bg-white rounded-xl shadow-lg p-6 sticky top-4 h-fit">
              <div className="flex items-center justify-between mb-4">
                <h2 className="font-bold text-lg text-gray-900">Détails</h2>
                <button
                  onClick={() => setSelectedId(null)}
                  className="p-1 text-gray-400 hover:text-gray-600 transition-colors"
                >
                  <X className="w-5 h-5" />
                </button>
              </div>

              <div className="space-y-4 text-sm">
                {/* Description */}
                <div>
                  <label className="font-semibold text-gray-700 block mb-1">
                    Description
                  </label>
                  <p className="text-gray-600 bg-gray-50 rounded-lg p-3">
                    {selected.description}
                  </p>
                </div>

                {/* Category */}
                <div>
                  <label className="font-semibold text-gray-700 block mb-1">
                    Catégorie prédite
                  </label>
                  <div className="bg-gray-50 rounded-lg p-3">
                    {selected.predicted_category ? (
                      <span className={`inline-flex items-center gap-1 px-3 py-1 rounded-full text-sm font-medium ${CATEGORY_COLORS[selected.predicted_category] || 'bg-gray-100 text-gray-600'}`}>
                        <Tag className="w-4 h-4" />
                        {selected.predicted_category}
                      </span>
                    ) : (
                      <span className="text-gray-400">Non classifié</span>
                    )}
                  </div>
                </div>

                {/* Paths */}
                <div>
                  <label className="font-semibold text-gray-700 block mb-1">
                    Fichiers stockés
                  </label>
                  <div className="bg-gray-50 rounded-lg p-3 space-y-2 text-xs font-mono">
                    <div>
                      <span className="text-gray-500">Image: </span>
                      <span className="text-gray-700 break-all">{selected.image_path}</span>
                    </div>
                    <div>
                      <span className="text-gray-500">Label: </span>
                      <span className="text-gray-700 break-all">{selected.label_path}</span>
                    </div>
                  </div>
                </div>

                {/* Submission ID */}
                <div>
                  <label className="font-semibold text-gray-700 block mb-1">
                    ID de soumission
                  </label>
                  <div className="bg-gray-900 text-gray-100 rounded-lg p-3 font-mono text-xs break-all">
                    {selected.submission_id}
                  </div>
                </div>

                {/* Timestamp */}
                <div className="text-xs text-gray-400 pt-2 border-t border-gray-200">
                  Soumis le {new Date(selected.timestamp).toLocaleString('fr-FR')}
                </div>
              </div>
            </div>
          ) : (
            <div className="hidden lg:block bg-white rounded-xl shadow-lg p-6 text-center text-gray-500">
              <p>Sélectionnez une soumission pour voir les détails</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
