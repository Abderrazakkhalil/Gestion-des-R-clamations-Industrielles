'use client';

import React, { useState, useEffect, useCallback } from 'react';
import {
  Tag,
  Plus,
  Trash2,
  Edit3,
  Save,
  X,
  Link2,
  RefreshCw,
  Loader2,
  AlertTriangle,
  CheckCircle,
  Eye
} from 'lucide-react';

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface VisualObjectClass {
  id: number;
  name: string;
  display_name: string;
  description: string;
  color: string;
  icon: string;
  is_active: boolean;
  created_at: string;
  usage_count?: number;
}

interface ComplaintTypeMapping {
  complaint_type: string;
  allowed_classes: Array<{ id: number; name: string; display_name: string }>;
}

const COMPLAINT_TYPES = [
  'Fuite d\'eau',
  'Défaut électrique',
  'Bruit excessif',
  'Vibration anormale',
  'Problème de température',
  'Dommage mécanique',
  'Corrosion',
  'Usure prématurée',
  'Défaut de surface',
  'Autre',
];

const DEFAULT_COLORS = [
  '#3B82F6', '#10B981', '#F59E0B', '#EF4444', '#8B5CF6',
  '#EC4899', '#06B6D4', '#84CC16', '#F97316', '#6366F1',
];

export default function VisualClassesPage() {
  const [classes, setClasses] = useState<VisualObjectClass[]>([]);
  const [mappings, setMappings] = useState<ComplaintTypeMapping[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [activeTab, setActiveTab] = useState<'classes' | 'mappings'>('classes');

  // Edit states
  const [editingClass, setEditingClass] = useState<VisualObjectClass | null>(null);
  const [showCreateClass, setShowCreateClass] = useState(false);
  const [editingMapping, setEditingMapping] = useState<string | null>(null);

  // Form states
  const [formName, setFormName] = useState('');
  const [formDisplayName, setFormDisplayName] = useState('');
  const [formDescription, setFormDescription] = useState('');
  const [formColor, setFormColor] = useState('#3B82F6');
  const [formIcon, setFormIcon] = useState('🔧');

  // Fetch data
  const fetchData = useCallback(async () => {
    try {
      setIsLoading(true);

      const classesRes = await fetch(`${API_BASE_URL}/visual/object-classes`, {
        headers: { Authorization: `Bearer ${localStorage.getItem('auth_token')}` },
      });

      if (classesRes.ok) {
        const data = await classesRes.json();
        // API returns array directly, not { classes: [...] }
        setClasses(Array.isArray(data) ? data : (data.classes || []));
      }

      // Fetch mappings for all complaint types
      const mappingsData: ComplaintTypeMapping[] = [];
      for (const type of COMPLAINT_TYPES) {
        const res = await fetch(`${API_BASE_URL}/visual/mappings/${encodeURIComponent(type)}`, {
          headers: { Authorization: `Bearer ${localStorage.getItem('auth_token')}` },
        });
        if (res.ok) {
          const data = await res.json();
          mappingsData.push({
            complaint_type: type,
            // API returns allowed_visual_objects, not allowed_classes
            allowed_classes: data.allowed_visual_objects || data.allowed_classes || [],
          });
        }
      }
      setMappings(mappingsData);
    } catch (error) {
      console.error('Failed to fetch data:', error);
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  // Reset form
  const resetForm = () => {
    setFormName('');
    setFormDisplayName('');
    setFormDescription('');
    setFormColor('#3B82F6');
    setFormIcon('🔧');
    setEditingClass(null);
    setShowCreateClass(false);
  };

  // Open edit form
  const openEditForm = (cls: VisualObjectClass) => {
    setEditingClass(cls);
    setFormName(cls.name);
    setFormDisplayName(cls.display_name);
    setFormDescription(cls.description);
    setFormColor(cls.color);
    setFormIcon(cls.icon);
    setShowCreateClass(false);
  };

  // Create or update class
  const handleSaveClass = async () => {
    try {
      const payload = {
        name: formName.toLowerCase().replace(/\s+/g, '_'),
        display_name: formDisplayName || formName,
        description: formDescription,
        color: formColor,
        icon: formIcon,
      };

      let response;
      if (editingClass) {
        response = await fetch(`${API_BASE_URL}/visual/object-classes/${editingClass.id}`, {
          method: 'PUT',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
          },
          body: JSON.stringify(payload),
        });
      } else {
        response = await fetch(`${API_BASE_URL}/visual/object-classes`, {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
          },
          body: JSON.stringify(payload),
        });
      }

      if (response.ok) {
        resetForm();
        fetchData();
      }
    } catch (error) {
      console.error('Failed to save class:', error);
    }
  };

  // Delete class
  const handleDeleteClass = async (id: number) => {
    if (!confirm('Supprimer cette classe ? Cette action est irréversible.')) return;

    try {
      const response = await fetch(`${API_BASE_URL}/visual/object-classes/${id}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${localStorage.getItem('auth_token')}` },
      });

      if (response.ok) {
        fetchData();
      }
    } catch (error) {
      console.error('Failed to delete class:', error);
    }
  };

  // Toggle class in mapping
  const handleToggleClassInMapping = async (complaintType: string, classId: number) => {
    const mapping = mappings.find((m) => m.complaint_type === complaintType);
    if (!mapping) return;

    const currentIds = mapping.allowed_classes.map((c) => c.id);
    let newIds: number[];

    if (currentIds.includes(classId)) {
      newIds = currentIds.filter((id) => id !== classId);
    } else {
      newIds = [...currentIds, classId];
    }

    try {
      const response = await fetch(`${API_BASE_URL}/visual/mappings/${encodeURIComponent(complaintType)}`, {
        method: 'PUT',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${localStorage.getItem('auth_token')}`,
        },
        body: JSON.stringify({ class_ids: newIds }),
      });

      if (response.ok) {
        fetchData();
      }
    } catch (error) {
      console.error('Failed to update mapping:', error);
    }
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
                🏷️ Classes d&apos;Objets Visuels
              </h1>
              <p className="text-gray-600 mt-1">
                Gérez les classes d&apos;objets et leurs associations aux types de réclamations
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

      {/* Tabs */}
      <div className="bg-white border-b">
        <div className="max-w-7xl mx-auto px-4">
          <div className="flex gap-4">
            <button
              onClick={() => setActiveTab('classes')}
              className={`flex items-center gap-2 px-4 py-3 border-b-2 transition-colors ${
                activeTab === 'classes'
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-600 hover:text-gray-900'
              }`}
            >
              <Tag className="w-4 h-4" />
              Classes ({classes.length})
            </button>
            <button
              onClick={() => setActiveTab('mappings')}
              className={`flex items-center gap-2 px-4 py-3 border-b-2 transition-colors ${
                activeTab === 'mappings'
                  ? 'border-blue-500 text-blue-600'
                  : 'border-transparent text-gray-600 hover:text-gray-900'
              }`}
            >
              <Link2 className="w-4 h-4" />
              Associations
            </button>
          </div>
        </div>
      </div>

      {/* Content */}
      <main className="max-w-7xl mx-auto px-4 py-6">
        {/* Classes Tab */}
        {activeTab === 'classes' && (
          <div className="space-y-4">
            {/* Actions */}
            <div className="flex gap-3">
              <button
                onClick={() => {
                  resetForm();
                  setShowCreateClass(true);
                }}
                className="flex items-center gap-2 px-4 py-2 bg-blue-500 hover:bg-blue-600 text-white rounded-lg font-medium transition-colors"
              >
                <Plus className="w-4 h-4" />
                Nouvelle Classe
              </button>
            </div>

            {/* Classes Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {classes.map((cls) => (
                <div
                  key={cls.id}
                  className={`bg-white rounded-xl border shadow-sm p-4 ${
                    !cls.is_active ? 'opacity-50' : ''
                  }`}
                >
                  <div className="flex items-start justify-between mb-3">
                    <div className="flex items-center gap-3">
                      <div
                        className="w-10 h-10 rounded-lg flex items-center justify-center text-xl"
                        style={{ backgroundColor: cls.color + '20', color: cls.color }}
                      >
                        {cls.icon}
                      </div>
                      <div>
                        <h3 className="font-semibold text-gray-900">{cls.display_name}</h3>
                        <p className="text-sm text-gray-500 font-mono">{cls.name}</p>
                      </div>
                    </div>
                    <div className="flex gap-1">
                      <button
                        onClick={() => openEditForm(cls)}
                        className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
                      >
                        <Edit3 className="w-4 h-4 text-gray-400" />
                      </button>
                      <button
                        onClick={() => handleDeleteClass(cls.id)}
                        className="p-2 hover:bg-red-50 rounded-lg transition-colors"
                      >
                        <Trash2 className="w-4 h-4 text-red-400" />
                      </button>
                    </div>
                  </div>

                  {cls.description && (
                    <p className="text-sm text-gray-600 mb-3">{cls.description}</p>
                  )}

                  <div className="flex items-center gap-2 text-sm text-gray-500">
                    <div
                      className="w-4 h-4 rounded"
                      style={{ backgroundColor: cls.color }}
                    />
                    {cls.color}
                    {cls.usage_count !== undefined && (
                      <span className="ml-auto">
                        {cls.usage_count} annotations
                      </span>
                    )}
                  </div>
                </div>
              ))}

              {classes.length === 0 && (
                <div className="col-span-full bg-white rounded-xl border p-12 text-center">
                  <Tag className="w-12 h-12 mx-auto text-gray-300 mb-4" />
                  <h3 className="font-semibold text-gray-700 mb-2">Aucune classe</h3>
                  <p className="text-gray-500 text-sm">
                    Créez votre première classe d&apos;objet visuel
                  </p>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Mappings Tab */}
        {activeTab === 'mappings' && (
          <div className="space-y-4">
            <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-4 flex items-start gap-3">
              <AlertTriangle className="w-5 h-5 text-yellow-600 mt-0.5" />
              <div>
                <h4 className="font-medium text-yellow-800">Conseil</h4>
                <p className="text-sm text-yellow-700">
                  Associez les classes d&apos;objets visuels pertinentes à chaque type de réclamation.
                  Seules les classes associées seront proposées aux utilisateurs lors de l&apos;annotation.
                </p>
              </div>
            </div>

            {/* Mappings List */}
            <div className="space-y-4">
              {mappings.map((mapping) => (
                <div key={mapping.complaint_type} className="bg-white rounded-xl border shadow-sm p-4">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="font-semibold text-gray-900">{mapping.complaint_type}</h3>
                    <span className="text-sm text-gray-500">
                      {mapping.allowed_classes.length} classe(s)
                    </span>
                  </div>

                  <div className="flex flex-wrap gap-2">
                    {classes.map((cls) => {
                      const isSelected = mapping.allowed_classes.some((c) => c.id === cls.id);
                      return (
                        <button
                          key={cls.id}
                          onClick={() => handleToggleClassInMapping(mapping.complaint_type, cls.id)}
                          className={`flex items-center gap-2 px-3 py-1.5 rounded-full text-sm transition-all ${
                            isSelected
                              ? 'bg-blue-100 text-blue-700 ring-2 ring-blue-500'
                              : 'bg-gray-100 text-gray-600 hover:bg-gray-200'
                          }`}
                        >
                          <span>{cls.icon}</span>
                          {cls.display_name}
                          {isSelected && <CheckCircle className="w-4 h-4" />}
                        </button>
                      );
                    })}
                  </div>

                  {mapping.allowed_classes.length === 0 && (
                    <p className="text-sm text-gray-500 italic">
                      Aucune classe associée - cliquez sur les classes ci-dessus pour les associer
                    </p>
                  )}
                </div>
              ))}
            </div>
          </div>
        )}
      </main>

      {/* Create/Edit Class Modal */}
      {(showCreateClass || editingClass) && (
        <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
          <div className="bg-white rounded-2xl p-6 w-full max-w-md max-h-[90vh] overflow-y-auto">
            <div className="flex items-center justify-between mb-4">
              <h2 className="text-xl font-bold">
                {editingClass ? 'Modifier la Classe' : 'Nouvelle Classe'}
              </h2>
              <button
                onClick={resetForm}
                className="p-2 hover:bg-gray-100 rounded-lg transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-4">
              {/* Preview */}
              <div className="flex items-center gap-4 p-4 bg-gray-50 rounded-lg">
                <div
                  className="w-12 h-12 rounded-lg flex items-center justify-center text-2xl"
                  style={{ backgroundColor: formColor + '20', color: formColor }}
                >
                  {formIcon}
                </div>
                <div>
                  <div className="font-semibold">{formDisplayName || 'Nom d\'affichage'}</div>
                  <div className="text-sm text-gray-500 font-mono">
                    {formName.toLowerCase().replace(/\s+/g, '_') || 'nom_technique'}
                  </div>
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Nom technique (snake_case)
                </label>
                <input
                  type="text"
                  value={formName}
                  onChange={(e) => setFormName(e.target.value.toLowerCase().replace(/\s+/g, '_'))}
                  className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                  placeholder="fuite_tuyau"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">
                  Nom d&apos;affichage
                </label>
                <input
                  type="text"
                  value={formDisplayName}
                  onChange={(e) => setFormDisplayName(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                  placeholder="Fuite de tuyau"
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Description</label>
                <textarea
                  value={formDescription}
                  onChange={(e) => setFormDescription(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500"
                  rows={2}
                  placeholder="Description optionnelle..."
                />
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Icône (emoji)</label>
                <input
                  type="text"
                  value={formIcon}
                  onChange={(e) => setFormIcon(e.target.value)}
                  className="w-full px-3 py-2 border rounded-lg focus:ring-2 focus:ring-blue-500 text-center text-2xl"
                  placeholder="🔧"
                />
                <p className="text-xs text-gray-500 mt-1">
                  Utilisez un emoji comme icône (ex: 💧, 🔧, ⚡, 🔥)
                </p>
              </div>

              <div>
                <label className="block text-sm font-medium text-gray-700 mb-1">Couleur</label>
                <div className="flex gap-2 flex-wrap">
                  {DEFAULT_COLORS.map((color) => (
                    <button
                      key={color}
                      onClick={() => setFormColor(color)}
                      className={`w-8 h-8 rounded-lg transition-all ${
                        formColor === color ? 'ring-2 ring-offset-2 ring-blue-500' : ''
                      }`}
                      style={{ backgroundColor: color }}
                    />
                  ))}
                  <input
                    type="color"
                    value={formColor}
                    onChange={(e) => setFormColor(e.target.value)}
                    className="w-8 h-8 rounded-lg cursor-pointer"
                  />
                </div>
              </div>
            </div>

            <div className="flex gap-3 mt-6">
              <button
                onClick={resetForm}
                className="flex-1 px-4 py-2 border rounded-lg hover:bg-gray-50"
              >
                Annuler
              </button>
              <button
                onClick={handleSaveClass}
                disabled={!formName}
                className="flex-1 flex items-center justify-center gap-2 px-4 py-2 bg-blue-500 text-white rounded-lg hover:bg-blue-600 disabled:opacity-50"
              >
                <Save className="w-4 h-4" />
                {editingClass ? 'Mettre à jour' : 'Créer'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

