'use client';

import { useState, useEffect } from 'react';
import { Download, Eye, X } from 'lucide-react';
import Link from 'next/link';

interface Submission {
  id: string;
  timestamp: string;
  description: string;
  imageName: string;
  imageSize: number;
  imageMimeType: string;
  yolo_annotation: {
    class_id: number;
    x_center: number;
    y_center: number;
    width: number;
    height: number;
  };
  yolo_string: string;
}

export default function SubmissionsPage() {
  const [submissions, setSubmissions] = useState<Submission[]>([]);
  const [loading, setLoading] = useState(true);
  const [selectedId, setSelectedId] = useState<string | null>(null);

  // Charger les soumissions
  useEffect(() => {
    async function fetchSubmissions() {
      try {
        const response = await fetch('/api/submit-claim');
        const data = await response.json();
        setSubmissions(data.submissions || []);
      } catch (error) {
        console.error('Erreur lors du chargement:', error);
      } finally {
        setLoading(false);
      }
    }

    fetchSubmissions();
  }, []);

  /**
   * Télécharge les données au format YOLO (.txt)
   */
  const downloadYoloFormat = () => {
    const lines = submissions.map(s => s.yolo_string).join('\n');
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
  const selected = submissions.find(s => s.id === selectedId);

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
          <Link
            href="/"
            className="bg-blue-600 hover:bg-blue-700 text-white px-4 py-2 rounded-lg font-medium transition-colors"
          >
            Nouvelle réclamation
          </Link>
        </div>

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
                    key={submission.id}
                    onClick={() => setSelectedId(submission.id)}
                    className={`w-full text-left p-4 rounded-lg border-2 transition-all ${
                      selectedId === submission.id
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
                        <p className="text-sm text-gray-500 mt-1">
                          {new Date(submission.timestamp).toLocaleString('fr-FR')}
                        </p>
                        <p className="text-xs text-gray-400 mt-1">
                          ID: {submission.id.substring(0, 12)}...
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

                {/* Image */}
                <div>
                  <label className="font-semibold text-gray-700 block mb-1">
                    Image
                  </label>
                  <div className="bg-gray-50 rounded-lg p-3 text-gray-600">
                    <p className="truncate">{selected.imageName}</p>
                    <p className="text-xs text-gray-400 mt-1">
                      {(selected.imageSize / 1024 / 1024).toFixed(2)} MB
                    </p>
                  </div>
                </div>

                {/* Coordonnées YOLO */}
                <div>
                  <label className="font-semibold text-gray-700 block mb-1">
                    Annotation YOLO
                  </label>
                  <div className="bg-gray-50 rounded-lg p-3 space-y-2 text-xs font-mono">
                    <div className="flex justify-between">
                      <span className="text-gray-500">Classe:</span>
                      <span className="font-semibold text-gray-900">
                        {selected.yolo_annotation.class_id}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">X centre:</span>
                      <span className="font-semibold text-gray-900">
                        {selected.yolo_annotation.x_center.toFixed(4)}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Y centre:</span>
                      <span className="font-semibold text-gray-900">
                        {selected.yolo_annotation.y_center.toFixed(4)}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Largeur:</span>
                      <span className="font-semibold text-gray-900">
                        {selected.yolo_annotation.width.toFixed(4)}
                      </span>
                    </div>
                    <div className="flex justify-between">
                      <span className="text-gray-500">Hauteur:</span>
                      <span className="font-semibold text-gray-900">
                        {selected.yolo_annotation.height.toFixed(4)}
                      </span>
                    </div>
                  </div>
                </div>

                {/* Format texte YOLO */}
                <div>
                  <label className="font-semibold text-gray-700 block mb-1">
                    Format .txt
                  </label>
                  <div className="bg-gray-900 text-gray-100 rounded-lg p-3 font-mono text-xs break-all">
                    {selected.yolo_string}
                  </div>
                </div>

                {/* Timestamp */}
                <div className="text-xs text-gray-400 pt-2 border-t border-gray-200">
                  {new Date(selected.timestamp).toLocaleString('fr-FR')}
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
