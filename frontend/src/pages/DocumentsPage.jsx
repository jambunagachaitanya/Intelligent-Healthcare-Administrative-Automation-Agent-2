import React, { useEffect, useState, useCallback } from 'react';
import { apiRequest, getStoredToken } from '../api/client';
import { useAuth } from '../context/AuthContext';
import { Icon } from '../components/Icons';

const CATEGORIES = [
  'Administrative Memo',
  'Insurance Policy',
  'Intake Form',
  'Billing Statement',
  'Clinic SOP',
  'Other',
];

export default function DocumentsPage() {
  const { user } = useAuth();
  const isAdmin = user?.role === 'admin';

  const [documents, setDocuments] = useState([]);
  const [patients, setPatients] = useState([]);
  const [search, setSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const [showUpload, setShowUpload] = useState(false);
  const [previewDoc, setPreviewDoc] = useState(null);

  const [title, setTitle] = useState('');
  const [category, setCategory] = useState(CATEGORIES[0]);
  const [patientId, setPatientId] = useState('');
  const [file, setFile] = useState(null);

  const loadDocuments = useCallback(async () => {
    setError('');
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set('search', search.trim());
      if (categoryFilter.trim()) params.set('category', categoryFilter.trim());
      const [docs, pts] = await Promise.all([
        apiRequest(`/api/documents?${params.toString()}`),
        apiRequest('/api/patients'),
      ]);
      setDocuments(docs);
      setPatients(pts);
    } catch (err) {
      setError(err.message);
    }
  }, [search, categoryFilter]);

  useEffect(() => {
    loadDocuments();
  }, [loadDocuments]);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) {
      setError('Please choose a document file to upload.');
      return;
    }
    setError('');
    setBusy(true);
    try {
      const formData = new FormData();
      formData.append('file', file);
      formData.append('title', title);
      formData.append('category', category);
      formData.append('patient_id', patientId);

      await apiRequest('/api/documents', {
        method: 'POST',
        body: formData,
      });
      setShowUpload(false);
      setTitle('');
      setCategory(CATEGORIES[0]);
      setPatientId('');
      setFile(null);
      loadDocuments();
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  };

  const handleDownload = async (doc) => {
    setError('');
    try {
      const token = getStoredToken();
      const res = await fetch(`/api/documents/${doc.document_id}/download`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (!res.ok) throw new Error(`Download failed (HTTP ${res.status})`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = doc.original_filename;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err.message);
    }
  };

  const handleDelete = async (docId) => {
    if (!window.confirm(`Delete document ${docId}?`)) return;
    setError('');
    try {
      await apiRequest(`/api/documents/${docId}`, { method: 'DELETE' });
      loadDocuments();
    } catch (err) {
      setError(err.message);
    }
  };

  const formatBytes = (bytes) => {
    if (bytes < 1024) return `${bytes} B`;
    if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
    return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
  };

  return (
    <div className="space-y-5">
      {/* Header & Upload CTA */}
      <div className="bg-white rounded-2xl border border-sky-100 p-4 sm:p-5 shadow-sm flex flex-wrap items-center justify-between gap-4">
        <div>
          <h3 className="font-semibold text-slate-900">Administrative Document Vault</h3>
          <p className="text-xs text-slate-500">
            Securely upload clinic SOPs, intake forms, and insurance files (.txt, .csv, .json, .md, .pdf, .png, .jpg; max 5 MB) with automatic text extraction.
          </p>
        </div>
        <button
          onClick={() => {
            setError('');
            setShowUpload(true);
          }}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold shadow-sm"
        >
          <Icon name="plus" className="w-4 h-4" /> Upload Document
        </button>
      </div>

      {/* Search & Category Filters */}
      <div className="bg-white rounded-2xl border border-sky-100 p-4 shadow-sm flex flex-wrap items-center justify-between gap-3">
        <div className="relative flex-1 min-w-[220px] max-w-md">
          <span className="absolute left-3 top-2.5 text-slate-400">
            <Icon name="search" className="w-4 h-4" />
          </span>
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search documents by title, ID, patient, or extracted text..."
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-200 text-sm focus:ring-2 focus:ring-sky-500 focus:outline-none"
          />
        </div>
        <div className="flex flex-wrap gap-1.5">
          <button
            onClick={() => setCategoryFilter('')}
            className={`px-3 py-1.5 rounded-xl text-xs font-semibold border ${
              categoryFilter === ''
                ? 'bg-sky-600 text-white border-sky-600'
                : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-sky-50'
            }`}
          >
            All Categories
          </button>
          {CATEGORIES.map((cat) => (
            <button
              key={cat}
              onClick={() => setCategoryFilter(cat)}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold border ${
                categoryFilter === cat
                  ? 'bg-sky-600 text-white border-sky-600'
                  : 'bg-slate-50 text-slate-600 border-slate-200 hover:bg-sky-50'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {error && <div className="p-3 rounded-xl bg-rose-50 text-rose-700 text-sm">{error}</div>}

      {/* Table */}
      <div className="bg-white rounded-2xl border border-sky-100 shadow-sm overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="bg-sky-50/70 border-b border-sky-100 text-left text-xs uppercase text-slate-600">
              <tr>
                <th className="py-3 px-4">Doc ID</th>
                <th className="py-3 px-4">Title & File</th>
                <th className="py-3 px-4">Category</th>
                <th className="py-3 px-4">Patient Link</th>
                <th className="py-3 px-4">Size & Uploader</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {documents.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-8 text-center text-slate-400">
                    No matching documents found.
                  </td>
                </tr>
              ) : (
                documents.map((doc) => (
                  <tr key={doc.document_id} className="hover:bg-sky-50/40">
                    <td className="py-3 px-4 font-mono font-semibold text-sky-700">{doc.document_id}</td>
                    <td className="py-3 px-4">
                      <div className="font-medium text-slate-900">{doc.title}</div>
                      <div className="text-xs text-slate-400">{doc.original_filename}</div>
                    </td>
                    <td className="py-3 px-4">
                      <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-sky-50 text-sky-700 border border-sky-200">
                        {doc.category}
                      </span>
                    </td>
                    <td className="py-3 px-4">
                      {doc.patient_id ? (
                        <div>
                          <div className="text-slate-800 font-medium">{doc.patient_name}</div>
                          <div className="text-xs font-mono text-slate-400">{doc.patient_id}</div>
                        </div>
                      ) : (
                        <span className="text-xs text-slate-400">Clinic-wide</span>
                      )}
                    </td>
                    <td className="py-3 px-4 text-xs text-slate-600">
                      <div>{formatBytes(doc.file_size)}</div>
                      <div className="text-slate-400">by {doc.uploaded_by}</div>
                    </td>
                    <td className="py-3 px-4 text-right">
                      <div className="inline-flex gap-1.5">
                        <button
                          onClick={() => setPreviewDoc(doc)}
                          className="px-2.5 py-1 rounded-lg bg-sky-50 text-sky-700 hover:bg-sky-100 text-xs font-semibold"
                        >
                          View Text
                        </button>
                        <button
                          onClick={() => handleDownload(doc)}
                          className="px-2.5 py-1 rounded-lg bg-slate-100 text-slate-700 hover:bg-slate-200 text-xs font-semibold"
                        >
                          Download
                        </button>
                        {isAdmin && (
                          <button
                            onClick={() => handleDelete(doc.document_id)}
                            className="px-2.5 py-1 rounded-lg bg-rose-50 text-rose-700 hover:bg-rose-100 text-xs font-semibold"
                          >
                            Delete
                          </button>
                        )}
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Upload Modal */}
      {showUpload && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-md w-full p-6 shadow-xl border border-sky-100">
            <h3 className="text-lg font-bold text-slate-900 mb-4">Upload Administrative Document</h3>
            <form onSubmit={handleUpload} className="space-y-3.5">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Document Title</label>
                <input
                  required
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g., Outpatient Intake Checklist"
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">Category</label>
                <select
                  value={category}
                  onChange={(e) => setCategory(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white"
                >
                  {CATEGORIES.map((c) => (
                    <option key={c} value={c}>
                      {c}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">
                  Link to Patient (Optional)
                </label>
                <select
                  value={patientId}
                  onChange={(e) => setPatientId(e.target.value)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 text-sm bg-white"
                >
                  <option value="">— Clinic-wide / No specific patient —</option>
                  {patients.map((p) => (
                    <option key={p.patient_id} value={p.patient_id}>
                      {p.patient_id} — {p.full_name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">File</label>
                <input
                  type="file"
                  required
                  accept=".txt,.csv,.json,.md,.pdf,.png,.jpg,.jpeg"
                  onChange={(e) => setFile(e.target.files?.[0] || null)}
                  className="w-full text-xs text-slate-600 file:mr-3 file:py-2 file:px-3 file:rounded-xl file:border-0 file:bg-sky-50 file:text-sky-700 file:font-semibold hover:file:bg-sky-100"
                />
              </div>
              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={() => setShowUpload(false)}
                  className="px-4 py-2 rounded-xl border border-slate-200 text-sm font-medium text-slate-600"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={busy}
                  className="px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white text-sm font-semibold disabled:opacity-60"
                >
                  {busy ? 'Uploading...' : 'Upload & Extract'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Extracted Text Preview Modal */}
      {previewDoc && (
        <div className="fixed inset-0 z-50 bg-slate-900/40 flex items-center justify-center p-4">
          <div className="bg-white rounded-2xl max-w-2xl w-full p-6 shadow-xl border border-sky-100 space-y-4">
            <div className="flex items-start justify-between gap-4">
              <div>
                <span className="text-xs font-mono font-semibold text-sky-700">{previewDoc.document_id}</span>
                <h3 className="text-lg font-bold text-slate-900">{previewDoc.title}</h3>
                <p className="text-xs text-slate-500">
                  {previewDoc.category} · {previewDoc.original_filename}
                </p>
              </div>
              <button
                onClick={() => setPreviewDoc(null)}
                className="px-3 py-1 rounded-lg bg-slate-100 hover:bg-slate-200 text-xs font-semibold text-slate-700"
              >
                Close
              </button>
            </div>
            <div className="bg-slate-50 border border-slate-200 rounded-xl p-4 max-h-96 overflow-y-auto">
              <pre className="text-xs text-slate-800 whitespace-pre-wrap font-mono leading-relaxed">
                {previewDoc.extracted_text || '[No text extracted]'}
              </pre>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
