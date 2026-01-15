'use client';

import React, { useEffect, useState } from 'react';
import { useRequireRole, useAuth } from '@/contexts/AuthContext';
import { 
  getAdminDashboard, 
  getAllClaims, 
  getSLAStatistics,
  getOperatorWorkload,
  resetClaimsData,
  resetFullDatabase,
  DashboardStats, 
  Claim 
} from '@/lib/auth-api';
import { toast } from 'sonner';
import {
  BarChart3,
  FileText,
  Clock,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  TrendingUp,
  Users,
  LogOut,
  Loader2,
  RefreshCw,
  Shield,
  Target,
  Timer,
  AlertOctagon,
  Activity,
  PieChart,
  UserCheck,
  ListTodo,
  Trash2,
  Settings
} from 'lucide-react';

// Service colors
const SERVICE_COLORS: Record<string, { bg: string; text: string }> = {
  'Maintenance': { bg: 'bg-orange-500', text: 'text-orange-600' },
  'Qualité': { bg: 'bg-purple-500', text: 'text-purple-600' },
  'IT': { bg: 'bg-blue-500', text: 'text-blue-600' },
  'Logistique': { bg: 'bg-green-500', text: 'text-green-600' },
  'SAV': { bg: 'bg-yellow-500', text: 'text-yellow-600' },
  'HSE': { bg: 'bg-red-500', text: 'text-red-600' },
  'Classification': { bg: 'bg-gray-500', text: 'text-gray-600' },
};

const STATUS_CONFIG = {
  pending: { label: 'En attente', color: 'bg-yellow-100 text-yellow-800', icon: Clock },
  in_progress: { label: 'En cours', color: 'bg-blue-100 text-blue-800', icon: Loader2 },
  resolved: { label: 'Résolu', color: 'bg-green-100 text-green-800', icon: CheckCircle2 },
  rejected: { label: 'Rejeté', color: 'bg-red-100 text-red-800', icon: XCircle },
};

const CRITICALITY_CONFIG: Record<string, { bg: string; text: string; icon: string }> = {
  'Critical': { bg: 'bg-red-100', text: 'text-red-800', icon: '🔴' },
  'High': { bg: 'bg-orange-100', text: 'text-orange-800', icon: '🟠' },
  'Medium': { bg: 'bg-yellow-100', text: 'text-yellow-800', icon: '🟡' },
  'Low': { bg: 'bg-green-100', text: 'text-green-800', icon: '🟢' },
};

const RISK_CONFIG: Record<string, { bg: string; text: string; gradient: string }> = {
  'High': { bg: 'bg-red-100', text: 'text-red-700', gradient: 'from-red-500 to-rose-600' },
  'Medium': { bg: 'bg-yellow-100', text: 'text-yellow-700', gradient: 'from-yellow-500 to-orange-600' },
  'Low': { bg: 'bg-green-100', text: 'text-green-700', gradient: 'from-green-500 to-emerald-600' },
};

interface SLAStats {
  total_sla_decisions: number;
  by_criticality: Record<string, number>;
  by_risk: Record<string, number>;
  avg_sla_hours_by_category: Record<string, number>;
}

interface OperatorStats {
  operator_id: string;
  operator_name: string;
  total_claims: number;
  active_claims: number;
  resolved_claims: number;
  pending_tasks: number;
  completed_tasks: number;
}

export default function AdminDashboard() {
  const { hasAccess, isLoading: authLoading } = useRequireRole('admin');
  const { user, logout } = useAuth();
  
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [claims, setClaims] = useState<Claim[]>([]);
  const [slaStats, setSlaStats] = useState<SLAStats | null>(null);
  const [operatorStats, setOperatorStats] = useState<OperatorStats[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'overview' | 'sla' | 'operators' | 'claims' | 'settings'>('overview');
  const [isResetting, setIsResetting] = useState(false);

  const fetchData = async () => {
    setIsLoading(true);
    setError(null);
    try {
      const [dashboardData, claimsData, slaData, workloadData] = await Promise.all([
        getAdminDashboard(),
        getAllClaims(),
        getSLAStatistics().catch(() => null),
        getOperatorWorkload().catch(() => ({ operators: [] }))
      ]);
      setStats(dashboardData);
      setClaims(claimsData.claims);
      setSlaStats(slaData);
      setOperatorStats(workloadData.operators || []);
    } catch (err: any) {
      console.error('Failed to fetch dashboard:', err);
      setError(err.response?.data?.detail || 'Erreur lors du chargement');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    if (hasAccess) {
      fetchData();
    }
  }, [hasAccess]);

  // Calculate percentages for charts
  const totalClaims = stats?.total_claims || 0;
  const getPercentage = (value: number) => totalClaims > 0 ? ((value / totalClaims) * 100).toFixed(1) : '0';

  if (authLoading || !hasAccess) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50">
      {/* Header */}
      <header className="bg-white/80 backdrop-blur-lg shadow-sm border-b sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className="p-2 bg-gradient-to-br from-blue-600 to-indigo-600 rounded-xl">
              <Shield className="w-6 h-6 text-white" />
            </div>
            <div>
              <h1 className="text-2xl font-bold bg-gradient-to-r from-gray-900 to-gray-600 bg-clip-text text-transparent">
                Dashboard Administrateur
              </h1>
              <p className="text-sm text-gray-500">Vue d&apos;ensemble du système de réclamations</p>
            </div>
          </div>
          <div className="flex items-center gap-4">
            <button
              onClick={fetchData}
              disabled={isLoading}
              className="p-2 text-gray-500 hover:text-gray-700 hover:bg-gray-100 rounded-lg transition-colors"
              title="Actualiser"
            >
              <RefreshCw className={`w-5 h-5 ${isLoading ? 'animate-spin' : ''}`} />
            </button>
            <div className="text-right">
              <p className="text-sm font-medium text-gray-900">{user?.full_name}</p>
              <p className="text-xs text-gray-500">Administrateur</p>
            </div>
            <button
              onClick={logout}
              className="p-2 text-gray-500 hover:text-red-600 hover:bg-red-50 rounded-lg transition-colors"
              title="Déconnexion"
            >
              <LogOut className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Tabs */}
        <div className="max-w-7xl mx-auto px-4 pb-2">
          <nav className="flex gap-1">
            {[
              { id: 'overview', label: 'Vue d\'ensemble', icon: Activity },
              { id: 'sla', label: 'Analyse SLA', icon: Target },
              { id: 'operators', label: 'Opérateurs', icon: Users },
              { id: 'claims', label: 'Réclamations', icon: FileText },
              { id: 'settings', label: 'Paramètres', icon: Settings },
            ].map(tab => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id as 'overview' | 'sla' | 'operators' | 'claims' | 'settings')}
                className={`flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium transition-all ${
                  activeTab === tab.id
                    ? 'bg-blue-600 text-white shadow-md'
                    : 'text-gray-600 hover:bg-gray-100'
                }`}
              >
                <tab.icon className="w-4 h-4" />
                {tab.label}
              </button>
            ))}
          </nav>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 py-8">
        {error && (
          <div className="mb-6 p-4 bg-red-50 border border-red-200 rounded-xl text-red-700 flex items-center gap-2">
            <AlertTriangle className="w-5 h-5" />
            {error}
          </div>
        )}

        {isLoading ? (
          <div className="flex items-center justify-center py-20">
            <Loader2 className="w-8 h-8 animate-spin text-blue-600" />
          </div>
        ) : stats ? (
          <>
            {/* OVERVIEW TAB */}
            {activeTab === 'overview' && (
            <>
            {/* KPI Cards */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 mb-8">
              {/* Total Claims */}
              <div className="bg-white rounded-2xl shadow-sm p-6 border border-gray-100">
                <div className="flex items-center justify-between mb-4">
                  <div className="p-3 bg-blue-100 rounded-xl">
                    <FileText className="w-6 h-6 text-blue-600" />
                  </div>
                  <span className="text-3xl font-bold text-gray-900">{stats.total_claims}</span>
                </div>
                <h3 className="text-sm font-medium text-gray-500">Total Réclamations</h3>
              </div>

              {/* Pending */}
              <div className="bg-white rounded-2xl shadow-sm p-6 border border-gray-100">
                <div className="flex items-center justify-between mb-4">
                  <div className="p-3 bg-yellow-100 rounded-xl">
                    <Clock className="w-6 h-6 text-yellow-600" />
                  </div>
                  <span className="text-3xl font-bold text-yellow-600">{stats.status_breakdown.pending}</span>
                </div>
                <h3 className="text-sm font-medium text-gray-500">En attente</h3>
              </div>

              {/* In Progress */}
              <div className="bg-white rounded-2xl shadow-sm p-6 border border-gray-100">
                <div className="flex items-center justify-between mb-4">
                  <div className="p-3 bg-blue-100 rounded-xl">
                    <Loader2 className="w-6 h-6 text-blue-600" />
                  </div>
                  <span className="text-3xl font-bold text-blue-600">{stats.status_breakdown.in_progress}</span>
                </div>
                <h3 className="text-sm font-medium text-gray-500">En cours</h3>
              </div>

              {/* Resolved */}
              <div className="bg-white rounded-2xl shadow-sm p-6 border border-gray-100">
                <div className="flex items-center justify-between mb-4">
                  <div className="p-3 bg-green-100 rounded-xl">
                    <CheckCircle2 className="w-6 h-6 text-green-600" />
                  </div>
                  <span className="text-3xl font-bold text-green-600">{stats.status_breakdown.resolved}</span>
                </div>
                <h3 className="text-sm font-medium text-gray-500">Résolues</h3>
              </div>
            </div>

            {/* Performance Metrics */}
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-8">
              {/* Resolution Rate */}
              <div className="bg-gradient-to-br from-green-500 to-emerald-600 rounded-2xl shadow-lg p-6 text-white relative overflow-hidden">
                <div className="absolute top-0 right-0 w-32 h-32 bg-white/10 rounded-full -mr-16 -mt-16" />
                <div className="flex items-center gap-3 mb-4">
                  <TrendingUp className="w-8 h-8" />
                  <h3 className="text-lg font-semibold">Taux de résolution</h3>
                </div>
                <p className="text-5xl font-bold mb-2">
                  {stats.performance_metrics.resolution_rate_percent}%
                </p>
                <p className="text-green-100 text-sm">
                  {stats.performance_metrics.total_resolved} réclamations résolues
                </p>
                <div className="mt-4 h-2 bg-white/30 rounded-full overflow-hidden">
                  <div 
                    className="h-full bg-white rounded-full transition-all duration-1000"
                    style={{ width: `${stats.performance_metrics.resolution_rate_percent}%` }}
                  />
                </div>
              </div>

              {/* Avg Resolution Time */}
              <div className="bg-gradient-to-br from-blue-500 to-indigo-600 rounded-2xl shadow-lg p-6 text-white relative overflow-hidden">
                <div className="absolute top-0 right-0 w-32 h-32 bg-white/10 rounded-full -mr-16 -mt-16" />
                <div className="flex items-center gap-3 mb-4">
                  <Timer className="w-8 h-8" />
                  <h3 className="text-lg font-semibold">Temps moyen</h3>
                </div>
                <p className="text-5xl font-bold mb-2">
                  {stats.performance_metrics.avg_resolution_time_hours}h
                </p>
                <p className="text-blue-100 text-sm">
                  Temps moyen de résolution
                </p>
              </div>

              {/* Claims by Service */}
              <div className="bg-white rounded-2xl shadow-sm p-6 border border-gray-100">
                <div className="flex items-center gap-3 mb-4">
                  <PieChart className="w-6 h-6 text-gray-600" />
                  <h3 className="text-lg font-semibold text-gray-900">Par service</h3>
                </div>
                <div className="space-y-3">
                  {Object.entries(stats.claims_by_service).map(([service, count]) => {
                    const percentage = totalClaims > 0 ? (count / totalClaims) * 100 : 0;
                    const colors = SERVICE_COLORS[service] || { bg: 'bg-gray-500', text: 'text-gray-600' };
                    return (
                      <div key={service}>
                        <div className="flex items-center justify-between mb-1">
                          <span className="text-sm text-gray-600">{service}</span>
                          <span className={`text-sm font-semibold ${colors.text}`}>{count}</span>
                        </div>
                        <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                          <div 
                            className={`h-full ${colors.bg} rounded-full transition-all duration-500`}
                            style={{ width: `${percentage}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>
            </div>
            </>
            )}

            {/* SLA TAB */}
            {activeTab === 'sla' && slaStats && (
              <div className="space-y-8">
                {/* SLA Overview Cards */}
                <div className="grid grid-cols-1 md:grid-cols-5 gap-4">
                  <div className="bg-white rounded-2xl shadow-sm p-6 border border-gray-100">
                    <div className="flex items-center gap-2 mb-2">
                      <Target className="w-5 h-5 text-blue-600" />
                      <span className="text-sm text-gray-500">Total SLA</span>
                    </div>
                    <p className="text-3xl font-bold text-gray-900">{slaStats.total_sla_decisions}</p>
                  </div>
                  
                  {['Critical', 'High', 'Medium', 'Low'].map(level => {
                    const config = CRITICALITY_CONFIG[level];
                    const count = slaStats.by_criticality[level] || 0;
                    return (
                      <div key={level} className={`${config.bg} rounded-2xl p-6 border`}>
                        <div className="flex items-center gap-2 mb-2">
                          <span className="text-lg">{config.icon}</span>
                          <span className={`text-sm ${config.text}`}>{level}</span>
                        </div>
                        <p className={`text-3xl font-bold ${config.text}`}>{count}</p>
                      </div>
                    );
                  })}
                </div>

                {/* SLA Risk Distribution */}
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                  <div className="bg-white rounded-2xl shadow-sm p-6 border border-gray-100">
                    <h3 className="text-lg font-semibold text-gray-900 mb-6 flex items-center gap-2">
                      <AlertOctagon className="w-5 h-5 text-orange-500" />
                      Risque de dépassement SLA
                    </h3>
                    <div className="space-y-4">
                      {['High', 'Medium', 'Low'].map(risk => {
                        const config = RISK_CONFIG[risk];
                        const count = slaStats.by_risk[risk] || 0;
                        const total = Object.values(slaStats.by_risk).reduce((a, b) => a + b, 0);
                        const percentage = total > 0 ? (count / total) * 100 : 0;
                        return (
                          <div key={risk} className="space-y-2">
                            <div className="flex items-center justify-between">
                              <span className={`text-sm font-medium ${config.text}`}>
                                Risque {risk === 'High' ? 'Élevé' : risk === 'Medium' ? 'Moyen' : 'Faible'}
                              </span>
                              <span className={`text-sm font-bold ${config.text}`}>{count}</span>
                            </div>
                            <div className="h-3 bg-gray-100 rounded-full overflow-hidden">
                              <div 
                                className={`h-full bg-gradient-to-r ${config.gradient} rounded-full transition-all duration-500`}
                                style={{ width: `${percentage}%` }}
                              />
                            </div>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  {/* Avg SLA by Category */}
                  <div className="bg-white rounded-2xl shadow-sm p-6 border border-gray-100">
                    <h3 className="text-lg font-semibold text-gray-900 mb-6 flex items-center gap-2">
                      <Timer className="w-5 h-5 text-blue-500" />
                      Délai SLA moyen par catégorie
                    </h3>
                    <div className="space-y-3">
                      {Object.entries(slaStats.avg_sla_hours_by_category)
                        .sort((a, b) => a[1] - b[1])
                        .map(([category, hours]) => {
                          const colors = SERVICE_COLORS[category] || { bg: 'bg-gray-500', text: 'text-gray-600' };
                          const maxHours = Math.max(...Object.values(slaStats.avg_sla_hours_by_category));
                          const percentage = maxHours > 0 ? (hours / maxHours) * 100 : 0;
                          return (
                            <div key={category}>
                              <div className="flex items-center justify-between mb-1">
                                <span className="text-sm text-gray-600">{category}</span>
                                <span className={`text-sm font-bold ${colors.text}`}>{hours}h</span>
                              </div>
                              <div className="h-2 bg-gray-100 rounded-full overflow-hidden">
                                <div 
                                  className={`h-full ${colors.bg} rounded-full transition-all duration-500`}
                                  style={{ width: `${percentage}%` }}
                                />
                              </div>
                            </div>
                          );
                        })}
                    </div>
                  </div>
                </div>
              </div>
            )}

            {/* OPERATORS TAB */}
            {activeTab === 'operators' && (
              <div className="bg-white rounded-2xl shadow-sm p-6 border border-gray-100">
                <h3 className="text-lg font-semibold text-gray-900 mb-6 flex items-center gap-2">
                  <Users className="w-5 h-5 text-blue-500" />
                  Charge de travail des opérateurs
                </h3>
                
                {operatorStats.length === 0 ? (
                  <div className="text-center py-12 text-gray-500">
                    <UserCheck className="w-12 h-12 mx-auto mb-4 text-gray-300" />
                    <p>Aucun opérateur avec des réclamations assignées</p>
                  </div>
                ) : (
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {operatorStats.map(op => {
                      const taskProgress = op.pending_tasks + op.completed_tasks > 0
                        ? (op.completed_tasks / (op.pending_tasks + op.completed_tasks)) * 100
                        : 0;
                      return (
                        <div key={op.operator_id} className="bg-gray-50 rounded-xl p-5 border border-gray-100">
                          <div className="flex items-center gap-3 mb-4">
                            <div className="w-12 h-12 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-full flex items-center justify-center text-white font-bold text-lg">
                              {op.operator_name.charAt(0).toUpperCase()}
                            </div>
                            <div>
                              <p className="font-semibold text-gray-900">{op.operator_name}</p>
                              <p className="text-xs text-gray-500">{op.total_claims} réclamations totales</p>
                            </div>
                          </div>
                          
                          <div className="grid grid-cols-2 gap-3 mb-4">
                            <div className="bg-blue-50 rounded-lg p-3">
                              <p className="text-2xl font-bold text-blue-600">{op.active_claims}</p>
                              <p className="text-xs text-blue-600">Actives</p>
                            </div>
                            <div className="bg-green-50 rounded-lg p-3">
                              <p className="text-2xl font-bold text-green-600">{op.resolved_claims}</p>
                              <p className="text-xs text-green-600">Résolues</p>
                            </div>
                          </div>
                          
                          <div className="space-y-2">
                            <div className="flex items-center justify-between text-sm">
                              <span className="text-gray-500 flex items-center gap-1">
                                <ListTodo className="w-4 h-4" />
                                Progression
                              </span>
                              <span className="font-medium text-gray-900">{taskProgress.toFixed(0)}%</span>
                            </div>
                            <div className="h-2 bg-gray-200 rounded-full overflow-hidden">
                              <div 
                                className="h-full bg-gradient-to-r from-blue-500 to-green-500 rounded-full transition-all duration-500"
                                style={{ width: `${taskProgress}%` }}
                              />
                            </div>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            )}

            {/* CLAIMS TAB */}
            {activeTab === 'claims' && (
            <div className="bg-white rounded-2xl shadow-sm border border-gray-100 overflow-hidden">
              <div className="px-6 py-4 border-b border-gray-100 flex items-center justify-between">
                <h3 className="text-lg font-semibold text-gray-900">Toutes les réclamations</h3>
                <span className="text-sm text-gray-500">{claims.length} réclamations</span>
              </div>
              
              {claims.length === 0 ? (
                <div className="p-12 text-center text-gray-500">
                  <FileText className="w-12 h-12 mx-auto mb-4 text-gray-300" />
                  <p>Aucune réclamation pour le moment</p>
                </div>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full">
                    <thead className="bg-gray-50">
                      <tr>
                        <th className="px-6 py-3 text-left text-xs font-semibold text-gray-500 uppercase">ID</th>
                        <th className="px-6 py-3 text-left text-xs font-semibold text-gray-500 uppercase">Description</th>
                        <th className="px-6 py-3 text-left text-xs font-semibold text-gray-500 uppercase">Catégorie</th>
                        <th className="px-6 py-3 text-left text-xs font-semibold text-gray-500 uppercase">Statut</th>
                        <th className="px-6 py-3 text-left text-xs font-semibold text-gray-500 uppercase">SLA</th>
                        <th className="px-6 py-3 text-left text-xs font-semibold text-gray-500 uppercase">Date</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-gray-100">
                      {claims.map((claim) => {
                        const statusConfig = STATUS_CONFIG[claim.status as keyof typeof STATUS_CONFIG];
                        const slaConfig = claim.sla ? CRITICALITY_CONFIG[claim.sla.criticality] : null;
                        return (
                          <tr key={claim.id} className="hover:bg-gray-50">
                            <td className="px-6 py-4 text-sm font-mono text-gray-600">{claim.id.slice(0, 8)}...</td>
                            <td className="px-6 py-4 text-sm text-gray-900 max-w-xs truncate">
                              {claim.description}
                            </td>
                            <td className="px-6 py-4">
                              <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium text-white ${SERVICE_COLORS[claim.predicted_category]?.bg || 'bg-gray-500'}`}>
                                {claim.predicted_category}
                              </span>
                            </td>
                            <td className="px-6 py-4">
                              <span className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-xs font-medium ${statusConfig?.color || 'bg-gray-100 text-gray-800'}`}>
                                {statusConfig?.label || claim.status}
                              </span>
                            </td>
                            <td className="px-6 py-4">
                              {claim.sla ? (
                                <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded text-xs font-medium ${slaConfig?.bg} ${slaConfig?.text}`}>
                                  {slaConfig?.icon} {claim.sla.criticality}
                                </span>
                              ) : (
                                <span className="text-xs text-gray-400">-</span>
                              )}
                            </td>
                            <td className="px-6 py-4 text-sm text-gray-500">
                              {new Date(claim.created_at).toLocaleDateString('fr-FR')}
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              )}
            </div>
            )}

            {/* Settings Tab */}
            {activeTab === 'settings' && (
              <div className="space-y-6">
                {/* Data Management */}
                <div className="bg-white rounded-2xl shadow-sm border border-gray-200 overflow-hidden">
                  <div className="px-6 py-4 bg-gradient-to-r from-blue-50 to-indigo-50 border-b border-gray-200">
                    <div className="flex items-center gap-3">
                      <div className="p-2 bg-gradient-to-br from-blue-500 to-indigo-500 rounded-xl">
                        <Target className="w-5 h-5 text-white" />
                      </div>
                      <div>
                        <h3 className="text-lg font-bold text-gray-800">Gestion des Données</h3>
                        <p className="text-sm text-gray-600">Import, annotations et entraînement des modèles</p>
                      </div>
                    </div>
                  </div>
                  
                  <div className="p-6">
                    <a
                      href="/admin/data-management"
                      className="flex items-start gap-4 p-4 bg-blue-50 hover:bg-blue-100 rounded-xl transition-colors group"
                    >
                      <div className="p-2 bg-blue-500 rounded-lg group-hover:scale-110 transition-transform">
                        <FileText className="w-5 h-5 text-white" />
                      </div>
                      <div>
                        <h4 className="font-semibold text-blue-800">Accéder à la Gestion des Données</h4>
                        <p className="text-sm text-blue-600 mt-1">
                          Visualiser les annotations, importer des datasets et lancer l&apos;entraînement YOLO
                        </p>
                      </div>
                    </a>
                  </div>
                </div>

                {/* Feedback Loop */}
                <div className="bg-white rounded-2xl shadow-sm border border-gray-200 overflow-hidden">
                  <div className="px-6 py-4 bg-gradient-to-r from-orange-50 to-red-50 border-b border-gray-200">
                    <div className="flex items-center gap-3">
                      <div className="p-2 bg-gradient-to-br from-orange-500 to-red-500 rounded-xl">
                        <Activity className="w-5 h-5 text-white" />
                      </div>
                      <div>
                        <h3 className="text-lg font-bold text-gray-800">Feedback Loop</h3>
                        <p className="text-sm text-gray-600">Amélioration continue du modèle IA</p>
                      </div>
                    </div>
                  </div>
                  
                  <div className="p-6">
                    <a
                      href="/admin/feedback"
                      className="flex items-start gap-4 p-4 bg-orange-50 hover:bg-orange-100 rounded-xl transition-colors group"
                    >
                      <div className="p-2 bg-orange-500 rounded-lg group-hover:scale-110 transition-transform">
                        <TrendingUp className="w-5 h-5 text-white" />
                      </div>
                      <div>
                        <h4 className="font-semibold text-orange-800">Accéder au Feedback Loop</h4>
                        <p className="text-sm text-orange-600 mt-1">
                          Voir les corrections opérateurs, déclencher le réentraînement et gérer les versions du modèle
                        </p>
                      </div>
                    </a>
                  </div>
                </div>

                {/* Danger Zone */}
                <div className="bg-white rounded-2xl shadow-sm border-2 border-red-200 overflow-hidden">
                  <div className="px-6 py-4 bg-red-50 border-b border-red-200">
                    <div className="flex items-center gap-3">
                      <AlertTriangle className="w-6 h-6 text-red-500" />
                      <div>
                        <h3 className="text-lg font-bold text-red-800">Zone Dangereuse</h3>
                        <p className="text-sm text-red-600">Ces actions sont irréversibles</p>
                      </div>
                    </div>
                  </div>
                  
                  <div className="p-6 space-y-6">
                    {/* Reset Claims Only */}
                    <div className="flex items-start justify-between gap-6 p-4 bg-gray-50 rounded-xl">
                      <div>
                        <h4 className="font-semibold text-gray-900 flex items-center gap-2">
                          <Trash2 className="w-4 h-4 text-orange-500" />
                          Réinitialiser les réclamations
                        </h4>
                        <p className="text-sm text-gray-600 mt-1">
                          Supprime toutes les réclamations, décisions SLA et progressions des tâches.
                          <br />
                          <strong className="text-orange-600">Les utilisateurs seront conservés.</strong>
                        </p>
                      </div>
                      <button
                        onClick={async () => {
                          if (!confirm('⚠️ Êtes-vous sûr de vouloir supprimer TOUTES les réclamations?\n\nCette action est irréversible!')) return;
                          setIsResetting(true);
                          try {
                            const result = await resetClaimsData();
                            toast.success(`Base de données réinitialisée: ${result.claims_deleted} réclamations supprimées`);
                            fetchData();
                          } catch (err: any) {
                            toast.error(err.response?.data?.detail || 'Erreur lors de la réinitialisation');
                          } finally {
                            setIsResetting(false);
                          }
                        }}
                        disabled={isResetting}
                        className="px-4 py-2 bg-orange-500 hover:bg-orange-600 text-white font-medium rounded-lg transition-colors disabled:opacity-50 flex items-center gap-2 shrink-0"
                      >
                        {isResetting ? (
                          <Loader2 className="w-4 h-4 animate-spin" />
                        ) : (
                          <Trash2 className="w-4 h-4" />
                        )}
                        Réinitialiser
                      </button>
                    </div>

                    {/* Full Reset */}
                    <div className="flex items-start justify-between gap-6 p-4 bg-red-50 rounded-xl border border-red-200">
                      <div>
                        <h4 className="font-semibold text-red-800 flex items-center gap-2">
                          <AlertOctagon className="w-4 h-4 text-red-600" />
                          Réinitialisation complète
                        </h4>
                        <p className="text-sm text-red-700 mt-1">
                          Supprime TOUTES les données: réclamations, SLA, tâches ET utilisateurs.
                          <br />
                          <strong>Les utilisateurs par défaut seront recréés automatiquement.</strong>
                        </p>
                      </div>
                      <button
                        onClick={async () => {
                          if (!confirm('🚨 ATTENTION: Réinitialisation COMPLÈTE de la base de données!\n\nTOUTES les données seront supprimées:\n- Réclamations\n- Décisions SLA\n- Progression des tâches\n- Utilisateurs (seront recréés par défaut)\n\nÊtes-vous absolument sûr?')) return;
                          if (!confirm('⚠️ DERNIÈRE CONFIRMATION: Cette action est IRRÉVERSIBLE!\n\nContinuer?')) return;
                          setIsResetting(true);
                          try {
                            const result = await resetFullDatabase();
                            toast.success(`Réinitialisation complète: ${result.claims_deleted} réclamations, ${result.users_deleted} utilisateurs supprimés. Utilisateurs par défaut recréés.`);
                            fetchData();
                          } catch (err: any) {
                            toast.error(err.response?.data?.detail || 'Erreur lors de la réinitialisation');
                          } finally {
                            setIsResetting(false);
                          }
                        }}
                        disabled={isResetting}
                        className="px-4 py-2 bg-red-600 hover:bg-red-700 text-white font-medium rounded-lg transition-colors disabled:opacity-50 flex items-center gap-2 shrink-0"
                      >
                        {isResetting ? (
                          <Loader2 className="w-4 h-4 animate-spin" />
                        ) : (
                          <AlertOctagon className="w-4 h-4" />
                        )}
                        Réinitialiser tout
                      </button>
                    </div>
                  </div>
                </div>

                {/* Database Info */}
                <div className="bg-white rounded-2xl shadow-sm p-6">
                  <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center gap-2">
                    <Shield className="w-5 h-5 text-blue-500" />
                    Informations système
                  </h3>
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                    <div className="p-4 bg-blue-50 rounded-xl">
                      <p className="text-2xl font-bold text-blue-600">{stats?.total_claims || 0}</p>
                      <p className="text-sm text-blue-700">Réclamations</p>
                    </div>
                    <div className="p-4 bg-green-50 rounded-xl">
                      <p className="text-2xl font-bold text-green-600">{operatorStats.length}</p>
                      <p className="text-sm text-green-700">Opérateurs</p>
                    </div>
                    <div className="p-4 bg-purple-50 rounded-xl">
                      <p className="text-2xl font-bold text-purple-600">{slaStats?.total_sla_decisions || 0}</p>
                      <p className="text-sm text-purple-700">Décisions SLA</p>
                    </div>
                    <div className="p-4 bg-orange-50 rounded-xl">
                      <p className="text-2xl font-bold text-orange-600">7</p>
                      <p className="text-sm text-orange-700">Services</p>
                    </div>
                  </div>
                </div>
              </div>
            )}
          </>
        ) : null}
      </main>
    </div>
  );
}
