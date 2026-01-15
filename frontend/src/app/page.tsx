'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '@/contexts/AuthContext';
import { Loader2, Building2, LogIn, Shield, Users, Wrench } from 'lucide-react';
import Link from 'next/link';

export default function Home() {
  const { user, isLoading, isAuthenticated } = useAuth();
  const router = useRouter();

  // Redirect authenticated users to their dashboard
  useEffect(() => {
    if (!isLoading && isAuthenticated && user) {
      switch (user.role) {
        case 'admin':
          router.push('/admin/dashboard');
          break;
        case 'operator':
          router.push('/operator/claims');
          break;
        case 'claimant':
          router.push('/claims/new');
          break;
      }
    }
  }, [isLoading, isAuthenticated, user, router]);

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-slate-900 via-blue-900 to-slate-800 flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-white" />
      </div>
    );
  }

  // Landing page for non-authenticated users
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-blue-900 to-slate-800">
      {/* Hero Section */}
      <div className="max-w-6xl mx-auto px-4 py-20">
        <div className="text-center mb-16">
          <div className="inline-flex items-center justify-center w-20 h-20 bg-blue-600 rounded-3xl mb-6">
            <Building2 className="w-10 h-10 text-white" />
          </div>
          <h1 className="text-5xl font-bold text-white mb-4">
            Industrial Claims Platform
          </h1>
          <p className="text-xl text-slate-300 max-w-2xl mx-auto">
            Système intelligent de gestion des réclamations industrielles avec classification automatique par IA
          </p>
        </div>

        {/* Features */}
        <div className="grid md:grid-cols-3 gap-8 mb-16">
          <div className="bg-white/10 backdrop-blur rounded-2xl p-6 text-center">
            <div className="w-14 h-14 bg-purple-500/20 rounded-2xl flex items-center justify-center mx-auto mb-4">
              <Shield className="w-7 h-7 text-purple-400" />
            </div>
            <h3 className="text-lg font-semibold text-white mb-2">Administrateur</h3>
            <p className="text-slate-400 text-sm">
              Dashboard complet avec statistiques, KPIs et vue d&apos;ensemble du système
            </p>
          </div>
          
          <div className="bg-white/10 backdrop-blur rounded-2xl p-6 text-center">
            <div className="w-14 h-14 bg-green-500/20 rounded-2xl flex items-center justify-center mx-auto mb-4">
              <Users className="w-7 h-7 text-green-400" />
            </div>
            <h3 className="text-lg font-semibold text-white mb-2">Réclamateur</h3>
            <p className="text-slate-400 text-sm">
              Soumission de réclamations avec classification IA automatique
            </p>
          </div>
          
          <div className="bg-white/10 backdrop-blur rounded-2xl p-6 text-center">
            <div className="w-14 h-14 bg-orange-500/20 rounded-2xl flex items-center justify-center mx-auto mb-4">
              <Wrench className="w-7 h-7 text-orange-400" />
            </div>
            <h3 className="text-lg font-semibold text-white mb-2">Opérateurs</h3>
            <p className="text-slate-400 text-sm">
              7 opérateurs spécialisés par service pour traiter les réclamations
            </p>
          </div>
        </div>

        {/* CTA */}
        <div className="text-center">
          <Link
            href="/login"
            className="inline-flex items-center gap-3 px-8 py-4 bg-blue-600 hover:bg-blue-700 text-white font-semibold text-lg rounded-xl transition-colors shadow-lg shadow-blue-600/30"
          >
            <LogIn className="w-5 h-5" />
            Se connecter
          </Link>
        </div>

        {/* Services */}
        <div className="mt-20">
          <h2 className="text-2xl font-bold text-white text-center mb-8">
            7 Services de traitement
          </h2>
          <div className="flex flex-wrap justify-center gap-3">
            {['Maintenance', 'Qualité', 'IT', 'Logistique', 'SAV', 'HSE', 'Classification'].map((service) => (
              <span
                key={service}
                className="px-4 py-2 bg-white/10 backdrop-blur rounded-full text-white text-sm font-medium"
              >
                {service}
              </span>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
