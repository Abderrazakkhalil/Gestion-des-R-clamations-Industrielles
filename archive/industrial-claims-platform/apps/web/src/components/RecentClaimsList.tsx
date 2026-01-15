'use client';

import React, { useState, useEffect, useCallback } from 'react';
import { History, RefreshCw, Clock, Tag, AlertCircle } from 'lucide-react';
import { getRecentClaims, RecentClaim } from '@/lib/api-client';

interface RecentClaimsListProps {
  refreshTrigger?: number;
}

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

export default function RecentClaimsList({ refreshTrigger = 0 }: RecentClaimsListProps) {
  const [claims, setClaims] = useState<RecentClaim[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchClaims = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    
    try {
      const data = await getRecentClaims(5);
      setClaims(data);
    } catch (err) {
      console.error('Failed to fetch recent claims:', err);
      setError('Unable to load recent claims');
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Fetch on mount and when refreshTrigger changes
  useEffect(() => {
    fetchClaims();
  }, [fetchClaims, refreshTrigger]);

  const formatTimestamp = (timestamp: string) => {
    try {
      const date = new Date(timestamp);
      return date.toLocaleString('fr-FR', {
        day: '2-digit',
        month: '2-digit',
        hour: '2-digit',
        minute: '2-digit',
      });
    } catch {
      return timestamp;
    }
  };

  const truncateDescription = (desc: string, maxLength: number = 60) => {
    if (desc.length <= maxLength) return desc;
    return desc.substring(0, maxLength) + '...';
  };

  if (error) {
    return (
      <div className="bg-white rounded-xl shadow-md p-4 mt-6">
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2 text-gray-700">
            <History className="w-5 h-5" />
            <h3 className="font-semibold">Réclamations récentes</h3>
          </div>
          <button
            onClick={fetchClaims}
            className="p-1.5 text-gray-400 hover:text-blue-500 hover:bg-blue-50 rounded transition-colors"
            title="Rafraîchir"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
        <div className="flex items-center gap-2 text-amber-600 text-sm py-4">
          <AlertCircle className="w-4 h-4" />
          <span>{error}</span>
        </div>
      </div>
    );
  }

  return (
    <div className="bg-white rounded-xl shadow-md p-4 mt-6">
      <div className="flex items-center justify-between mb-3">
        <div className="flex items-center gap-2 text-gray-700">
          <History className="w-5 h-5" />
          <h3 className="font-semibold">Réclamations récentes</h3>
        </div>
        <button
          onClick={fetchClaims}
          disabled={isLoading}
          className="p-1.5 text-gray-400 hover:text-blue-500 hover:bg-blue-50 rounded transition-colors disabled:opacity-50"
          title="Rafraîchir"
        >
          <RefreshCw className={`w-4 h-4 ${isLoading ? 'animate-spin' : ''}`} />
        </button>
      </div>

      {isLoading && claims.length === 0 ? (
        <div className="text-center py-6 text-gray-400">
          <div className="w-6 h-6 border-2 border-gray-300 border-t-blue-500 rounded-full animate-spin mx-auto mb-2" />
          <span className="text-sm">Chargement...</span>
        </div>
      ) : claims.length === 0 ? (
        <div className="text-center py-6 text-gray-400">
          <p className="text-sm">Aucune réclamation enregistrée</p>
        </div>
      ) : (
        <ul className="space-y-2">
          {claims.map((claim) => (
            <li
              key={claim.submission_id}
              className="flex items-start gap-3 p-3 rounded-lg bg-gray-50 hover:bg-gray-100 transition-colors"
            >
              <div className="flex-1 min-w-0">
                <p className="text-sm text-gray-800 truncate">
                  {truncateDescription(claim.description)}
                </p>
                <div className="flex items-center gap-3 mt-1.5">
                  {claim.predicted_category && (
                    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium ${CATEGORY_COLORS[claim.predicted_category] || 'bg-gray-100 text-gray-600'}`}>
                      <Tag className="w-3 h-3" />
                      {claim.predicted_category}
                    </span>
                  )}
                  <span className="inline-flex items-center gap-1 text-xs text-gray-400">
                    <Clock className="w-3 h-3" />
                    {formatTimestamp(claim.timestamp)}
                  </span>
                </div>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
