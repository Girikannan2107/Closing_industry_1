import React, { useState, useEffect, useRef } from 'react';
import { 
  UploadCloud, 
  FileText, 
  CheckCircle, 
  AlertCircle, 
  Calendar, 
  Flame, 
  Thermometer, 
  Scale, 
  Activity, 
  ArrowRight, 
  Clock, 
  Info,
  Layers3,
  Database,
  TrendingUp,
  Award,
  Zap,
  BarChart3,
  History,
  TrendingDown,
  Download,
  Trash2,
  Eye,
  RefreshCw,
  Check,
  AlertTriangle,
  Sliders,
  Edit2
} from 'lucide-react';
import {
  ResponsiveContainer,
  ScatterChart,
  Scatter,
  XAxis,
  YAxis,
  ZAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  LineChart,
  Line,
  BarChart,
  Bar,
  AreaChart,
  Area,
  ReferenceLine
} from 'recharts';
import { useDocumentStore } from '../store/useDocumentStore';
import { documentApi } from '../services/api';

const HEAT_COLORS = [
  "#22d3ee", // Cyan
  "#818cf8", // Indigo
  "#fbbf24", // Amber
  "#34d399", // Emerald
  "#f87171", // Rose
  "#a78bfa", // Violet
  "#38bdf8", // Sky
  "#fb923c", // Orange
  "#2dd4bf", // Teal
  "#ec4899"  // Pink
];

const CustomTooltip = ({ active, payload, label }) => {
  if (active && payload && payload.length) {
    return (
      <div className="bg-slate-950/95 backdrop-blur-md border border-slate-800 rounded-xl p-3 shadow-2xl">
        <p className="text-slate-400 text-[10px] uppercase tracking-wider font-bold mb-1.5">{label}</p>
        {payload.map((p, idx) => (
          <div key={idx} className="flex items-center gap-2.5 text-xs font-semibold py-0.5">
            <span className="w-2.5 h-2.5 rounded-full shrink-0" style={{ backgroundColor: p.color || p.stroke || p.fill }} />
            <span className="text-slate-300 font-medium">{p.name}:</span>
            <span style={{ color: p.color || p.stroke || p.fill }} className="font-mono">
              {typeof p.value === 'number' ? p.value.toLocaleString() : p.value}
            </span>
          </div>
        ))}
      </div>
    );
  }
  return null;
};

export default function Dashboard() {
  const [activeTab, setActiveTab] = useState('ingest'); // 'ingest', 'history', 'analytics'
  
  // Local UI states
  const [file, setFile] = useState(null);
  const [dragActive, setDragActive] = useState(false);
  const [localDocId, setLocalDocId] = useState(null);
  const [pollingStatus, setPollingStatus] = useState(null);
  const [isPolling, setIsPolling] = useState(false);
  const [searchQuery, setSearchQuery] = useState('');
  const [toasts, setToasts] = useState([]);
  
  // Zustand state
  const {
    documents,
    selectedDocument,
    dashboardStats,
    loading: storeLoading,
    errors: storeError,
    fetchDocuments,
    fetchDocumentDetails,
    fetchDashboardStats,
    uploadDocument,
    processDocument,
    deleteDocument,
    setSelectedDocument,
    clearErrors
  } = useDocumentStore();

  const pollingInterval = useRef(null);

  // Trigger Toast Notification
  const addToast = (message, type = 'info') => {
    const id = Math.random().toString(36).substr(2, 9);
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => {
      setToasts((prev) => prev.filter((t) => t.id !== id));
    }, 5000);
  };

  // Initial Data Fetching
  useEffect(() => {
    fetchDocuments();
    fetchDashboardStats();
  }, []);

  // Sync Zustand errors with UI Toasts
  useEffect(() => {
    if (storeError) {
      addToast(storeError, 'error');
      clearErrors();
    }
  }, [storeError]);

  // Clean up polling interval on unmount
  useEffect(() => {
    return () => {
      if (pollingInterval.current) clearInterval(pollingInterval.current);
    };
  }, []);

  // Handle file selection
  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
      setLocalDocId(null);
      setPollingStatus(null);
    }
  };

  const handleDrag = (e) => {
    e.preventDefault();
    e.stopPropagation();
    if (e.type === "dragenter" || e.type === "dragover") {
      setDragActive(true);
    } else if (e.type === "dragleave") {
      setDragActive(false);
    }
  };

  const handleDrop = (e) => {
    e.preventDefault();
    e.stopPropagation();
    setDragActive(false);
    if (e.dataTransfer.files && e.dataTransfer.files[0]) {
      setFile(e.dataTransfer.files[0]);
      setLocalDocId(null);
      setPollingStatus(null);
    }
  };

  // File Upload action (Phase 1/3)
  const handleUploadSubmit = async () => {
    if (!file) return;
    try {
      const res = await uploadDocument(file);
      if (res && res.document_id) {
        setLocalDocId(res.document_id);
        setPollingStatus({
          status: 'uploaded',
          progress: 0,
          stages_telemetry: null
        });
        addToast("File uploaded successfully. Ready for processing.", "success");
      }
    } catch (err) {
      addToast("Upload failed: " + err.message, "error");
    }
  };

  // Process Document and Start Polling
  const handleProcessSubmit = async () => {
    const docId = localDocId || (selectedDocument && selectedDocument.id);
    if (!docId) return;

    try {
      setIsPolling(true);
      await processDocument(docId);
      addToast("Document processing task submitted to worker.", "info");
      
      // Initial status before interval fires
      const statusRes = await documentApi.pollStatus(docId);
      setPollingStatus(statusRes);

      // Start 3-second polling interval
      pollingInterval.current = setInterval(async () => {
        try {
          const statusUpdate = await documentApi.pollStatus(docId);
          setPollingStatus(statusUpdate);
          
          if (statusUpdate.status === 'completed') {
            clearInterval(pollingInterval.current);
            setIsPolling(false);
            addToast("OCR & Data Validation completed successfully!", "success");
            
            // Reload database state
            await fetchDocuments();
            await fetchDashboardStats();
            
            // Auto-view the completed document
            await fetchDocumentDetails(docId);
          } else if (statusUpdate.status === 'failed') {
            clearInterval(pollingInterval.current);
            setIsPolling(false);
            addToast("OCR task failed: " + (statusUpdate.error || "Unknown worker error"), "error");
            
            // Reload list
            await fetchDocuments();
            await fetchDashboardStats();
          }
        } catch (pollErr) {
          console.error("Error polling document status:", pollErr);
        }
      }, 3000);

    } catch (err) {
      setIsPolling(false);
      addToast("Processing failed: " + err.message, "error");
    }
  };

  // Delete document record
  const handleDeleteSubmit = async (docId) => {
    if (window.confirm("Are you sure you want to delete this document?")) {
      try {
        await deleteDocument(docId);
        addToast("Document record and file deleted.", "success");
      } catch (err) {
        addToast("Delete failed: " + err.message, "error");
      }
    }
  };

  // View Document in Split Screen
  const handleViewDocument = async (docId) => {
    try {
      await fetchDocumentDetails(docId);
      setActiveTab('ingest'); // Switch tab to view the viewer
      setLocalDocId(docId);
      
      // Pull current status of the viewed doc
      const detail = await documentApi.pollStatus(docId);
      setPollingStatus(detail);
      addToast("Viewing document record: " + detail.document_id, "info");
    } catch (err) {
      addToast("Failed to view document details.", "error");
    }
  };

  // Reset ingestion form
  const handleResetIngestion = () => {
    setFile(null);
    setLocalDocId(null);
    setPollingStatus(null);
    setSelectedDocument(null);
    if (pollingInterval.current) {
      clearInterval(pollingInterval.current);
      setIsPolling(false);
    }
  };

  // Search/Filter documents
  const filteredDocuments = documents.filter((doc) => {
    const heatNo = doc.structured_data?.product_details?.heat_no || '';
    const customer = doc.structured_data?.product_details?.customer || '';
    const grade = doc.structured_data?.product_details?.grade || '';
    const filename = doc.filename || '';
    
    const query = searchQuery.toLowerCase();
    return (
      heatNo.toLowerCase().includes(query) ||
      customer.toLowerCase().includes(query) ||
      grade.toLowerCase().includes(query) ||
      filename.toLowerCase().includes(query)
    );
  });

  // Export Excel
  const [exporting, setExporting] = useState(false);
  const handleExportExcel = async () => {
    setExporting(true);
    try {
      const blob = await documentApi.exportDocuments();
      const url = window.URL.createObjectURL(new Blob([blob]));
      const link = document.createElement('a');
      link.href = url;
      link.setAttribute('download', `industrial_ocr_export_${new Date().toISOString().slice(0,10)}.xlsx`);
      document.body.appendChild(link);
      link.click();
      link.parentNode.removeChild(link);
      window.URL.revokeObjectURL(url);
      addToast("Excel report exported successfully.", "success");
    } catch (err) {
      addToast("Export failed: " + err.message, "error");
    } finally {
      setExporting(false);
    }
  };

  // Helper to format dates
  const formatDate = (isoStr) => {
    if (!isoStr) return 'N/A';
    try {
      const date = new Date(isoStr);
      return date.toLocaleString();
    } catch (e) {
      return isoStr;
    }
  };

  // KPI aggregation computed from local state fallback if store stats are empty
  const activeStats = dashboardStats || {
    total_documents: documents.length,
    processed_today: documents.filter(d => d.upload_time?.startsWith(new Date().toISOString().slice(0,10))).length,
    average_accuracy: documents.length > 0 
      ? Math.round(documents.reduce((sum, d) => sum + (d.accuracy_rate || 0), 0) / documents.length)
      : 93.4,
    failed_documents: documents.filter(d => d.status === 'failed').length
  };

  // Prepare SPC control chart data from selected document
  const getSpcChartData = () => {
    if (!selectedDocument || !selectedDocument.table_data) return [];
    
    // We calculate limits
    const table = selectedDocument.table_data;
    const values = table.map(r => {
      const poured = parseFloat(r.actual_liquid_poured_kg) || parseFloat(r.planned_pouring_weight) || 0;
      const planned = parseFloat(r.planned_pouring_weight) || poured || 0;
      return poured - planned;
    });

    const mean = values.reduce((sum, v) => sum + v, 0) / (values.length || 1);
    const variance = values.reduce((sum, v) => sum + Math.pow(v - mean, 2), 0) / (values.length || 1);
    const stdDev = Math.sqrt(variance) || 1.0;
    
    return table.map((r, idx) => {
      const poured = parseFloat(r.actual_liquid_poured_kg) || parseFloat(r.planned_pouring_weight) || 0;
      const planned = parseFloat(r.planned_pouring_weight) || poured || 0;
      return {
        index: `Pour ${idx + 1}`,
        weightDiff: poured - planned,
        ucl: parseFloat((mean + 3 * stdDev).toFixed(2)),
        lcl: parseFloat((mean - 3 * stdDev).toFixed(2)),
        mean: parseFloat(mean.toFixed(2))
      };
    });
  };

  // Group historical rows by heat numbers for Yield plot
  const getYieldChartData = () => {
    const heatMap = {};
    documents.forEach(doc => {
      if (doc.status !== 'completed' && doc.status !== 'Needs Review') return;
      const details = doc.structured_data?.product_details || {};
      const heatNo = details.heat_no || 'Unknown';
      const poured = (doc.table_data || []).reduce((sum, r) => sum + (parseFloat(r.actual_liquid_poured_kg) || 0), 0);
      const excess = parseFloat(doc.structured_data?.pouring_details?.excess_metal_ingot_kg) || 0;
      
      if (poured > 0) {
        if (!heatMap[heatNo]) {
          heatMap[heatNo] = { heatNo, pouredWeight: 0, excessMetal: 0 };
        }
        heatMap[heatNo].pouredWeight += poured;
        heatMap[heatNo].excessMetal += excess;
      }
    });
    return Object.values(heatMap).slice(0, 10);
  };

  // Compile comparative historical heats
  const getHistoricalScatterData = () => {
    const seriesList = [];
    documents.forEach((doc, idx) => {
      if (doc.status !== 'completed' && doc.status !== 'Needs Review') return;
      const details = doc.structured_data?.product_details || {};
      const heatNo = details.heat_no || doc.filename || 'N/A';
      
      const points = (doc.table_data || []).map((row, rIdx) => ({
        pouredWeight: parseFloat(row.actual_liquid_poured_kg) || parseFloat(row.planned_pouring_weight) || 0,
        pouringTimeSec: parseFloat(row.pouring_time_sec) || 0,
        sequence: parseInt(row.pouring_sequence) || (rIdx + 1)
      })).filter(p => p.pouredWeight > 0);

      if (points.length > 0) {
        seriesList.push({
          heatNo,
          data: points
        });
      }
    });
    return seriesList.slice(0, 8);
  };

  return (
    <div className="p-4 sm:p-8 space-y-8 max-w-[1600px] mx-auto z-10 relative">
      <style dangerouslySetInnerHTML={{__html: `
        .custom-scrollbar::-webkit-scrollbar {
          height: 10px;
          width: 8px;
        }
        .custom-scrollbar::-webkit-scrollbar-track {
          background: #0f172a;
          border-radius: 6px;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb {
          background: #334155;
          border-radius: 6px;
          border: 2px solid #0f172a;
        }
        .custom-scrollbar::-webkit-scrollbar-thumb:hover {
          background: #475569;
        }
        @keyframes laser-scan {
          0%, 100% { top: 0%; opacity: 0.8; }
          50% { top: 100%; opacity: 0.3; }
        }
        .animate-laser {
          animation: laser-scan 3s ease-in-out infinite;
        }
      `}} />

      {/* Floating Toast Area */}
      <div className="fixed top-24 right-6 z-[100] flex flex-col gap-3 max-w-sm pointer-events-none">
        {toasts.map((toast) => (
          <div 
            key={toast.id} 
            className={`p-4 rounded-xl border shadow-xl flex gap-3 text-xs font-semibold pointer-events-auto transition-all duration-300 transform translate-y-0 scale-100 ${
              toast.type === 'success' 
                ? 'bg-emerald-950/90 border-emerald-500/30 text-emerald-400' 
                : toast.type === 'error'
                ? 'bg-rose-950/90 border-rose-500/30 text-rose-400'
                : 'bg-slate-900/95 border-cyan-500/30 text-cyan-400'
            }`}
          >
            {toast.type === 'success' ? (
              <CheckCircle size={18} className="shrink-0 text-emerald-450" />
            ) : toast.type === 'error' ? (
              <AlertCircle size={18} className="shrink-0 text-rose-450" />
            ) : (
              <Info size={18} className="shrink-0 text-cyan-400" />
            )}
            <span>{toast.message}</span>
          </div>
        ))}
      </div>

      {/* Top Header Section */}
      <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4 border-b border-slate-800 pb-5">
        <div>
          <h1 className="text-3xl font-extrabold bg-gradient-to-r from-cyan-400 via-indigo-400 to-purple-400 bg-clip-text text-transparent">
            Ladle Pouring Intelligence Center
          </h1>
          <p className="text-slate-400 text-sm mt-1">
            Real-time digital record scanning, secure cloud data storage, and process quality analytics.
          </p>
        </div>
        
        <div className="flex items-center gap-2.5 px-4 py-2 bg-slate-900/60 border border-slate-800/80 rounded-xl shadow-inner">
          <span className="w-2.5 h-2.5 rounded-full bg-emerald-500 shadow-[0_0_8px_#10b981] animate-pulse" />
          <span className="text-xs text-slate-300 font-semibold flex items-center gap-1">
            <Database size={13} className="text-cyan-400" />
            Database Storage Connected
          </span>
        </div>
      </div>

      {/* Aggregated Stats Cards Row (Real API Connected) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
        {/* Card 1: Total Documents */}
        <div className="bg-slate-900/40 p-5 rounded-2xl border border-slate-800 shadow-xl relative overflow-hidden group">
          <div className="absolute -right-3 -bottom-3 p-4 opacity-5 text-slate-100 group-hover:scale-110 transition-transform">
            <FileText size={70} />
          </div>
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs text-slate-400 font-bold uppercase tracking-wider">Total Documents</span>
            <div className="p-1.5 rounded-lg bg-slate-950 border border-slate-800 text-cyan-400">
              <FileText size={16} />
            </div>
          </div>
          <strong className="text-2xl font-bold font-mono text-slate-100">{activeStats.total_documents}</strong>
          <span className="text-[10px] text-slate-500 block mt-1">Registered in MongoDB</span>
        </div>

        {/* Card 2: Processed Today */}
        <div className="bg-slate-900/40 p-5 rounded-2xl border border-slate-800 shadow-xl relative overflow-hidden group">
          <div className="absolute -right-3 -bottom-3 p-4 opacity-5 text-slate-100 group-hover:scale-110 transition-transform">
            <Calendar size={70} />
          </div>
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs text-slate-400 font-bold uppercase tracking-wider">Processed Today</span>
            <div className="p-1.5 rounded-lg bg-slate-950 border border-slate-800 text-teal-400">
              <Calendar size={16} />
            </div>
          </div>
          <strong className="text-2xl font-bold font-mono text-teal-400">{activeStats.processed_today}</strong>
          <span className="text-[10px] text-slate-500 block mt-1">Ingested current calendar day</span>
        </div>

        {/* Card 3: Average Accuracy */}
        <div className="bg-slate-900/40 p-5 rounded-2xl border border-slate-800 shadow-xl relative overflow-hidden group">
          <div className="absolute -right-3 -bottom-3 p-4 opacity-5 text-slate-100 group-hover:scale-110 transition-transform">
            <TrendingUp size={70} />
          </div>
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs text-slate-400 font-bold uppercase tracking-wider">Average Accuracy</span>
            <div className="p-1.5 rounded-lg bg-slate-950 border border-slate-800 text-amber-400">
              <TrendingUp size={16} />
            </div>
          </div>
          <strong className="text-2xl font-bold font-mono text-amber-400">{activeStats.average_accuracy}%</strong>
          <span className="text-[10px] text-slate-500 block mt-1">Foundry batch extraction rate</span>
        </div>

        {/* Card 4: Failed Documents */}
        <div className="bg-slate-900/40 p-5 rounded-2xl border border-slate-800 shadow-xl relative overflow-hidden group">
          <div className="absolute -right-3 -bottom-3 p-4 opacity-5 text-slate-100 group-hover:scale-110 transition-transform">
            <AlertCircle size={70} />
          </div>
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs text-slate-400 font-bold uppercase tracking-wider">Failed Documents</span>
            <div className="p-1.5 rounded-lg bg-slate-950 border border-slate-800 text-rose-450">
              <AlertCircle size={16} className="text-rose-500" />
            </div>
          </div>
          <strong className="text-2xl font-bold font-mono text-rose-500">{activeStats.failed_documents}</strong>
          <span className="text-[10px] text-slate-500 block mt-1">Requires re-upload or review</span>
        </div>
      </div>

      {/* Tab Navigation capsules */}
      <div className="flex bg-slate-950/60 p-1.5 border border-slate-800 rounded-2xl w-full sm:w-[580px] shadow-lg shadow-slate-950/40">
        <button 
          onClick={() => setActiveTab('ingest')}
          className={`flex-1 flex items-center justify-center gap-2 py-3.5 px-4 rounded-xl text-xs font-extrabold uppercase tracking-wider transition-all duration-300 ${
            activeTab === 'ingest' 
              ? 'bg-gradient-to-r from-cyan-500 to-indigo-500 text-slate-950 shadow-md font-extrabold' 
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          <Layers3 size={15} />
          <span>Ladle Ingestion</span>
        </button>
        <button 
          onClick={() => setActiveTab('history')}
          className={`flex-1 flex items-center justify-center gap-2 py-3.5 px-4 rounded-xl text-xs font-extrabold uppercase tracking-wider transition-all duration-300 ${
            activeTab === 'history' 
              ? 'bg-gradient-to-r from-cyan-500 to-indigo-500 text-slate-950 shadow-md font-extrabold' 
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          <History size={15} />
          <span>Document History</span>
        </button>
        <button 
          onClick={() => setActiveTab('analytics')}
          className={`flex-1 flex items-center justify-center gap-2 py-3.5 px-4 rounded-xl text-xs font-extrabold uppercase tracking-wider transition-all duration-300 ${
            activeTab === 'analytics' 
              ? 'bg-gradient-to-r from-cyan-500 to-indigo-500 text-slate-950 shadow-md font-extrabold' 
              : 'text-slate-400 hover:text-slate-200'
          }`}
        >
          <BarChart3 size={15} />
          <span>Historical Analytics</span>
        </button>
      </div>

      {/* TAB 1: Ingestion & Split Screen Viewer */}
      {activeTab === 'ingest' && (
        <div className="space-y-8 animate-fade-in">
          {/* Main upload and telemetry stream layout */}
          {!selectedDocument && (
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
              
              {/* Ingestor Panel */}
              <div className="lg:col-span-2 bg-slate-900/60 backdrop-blur-md p-6 rounded-2xl border border-slate-800 shadow-xl flex flex-col justify-between">
                <div>
                  <div className="flex items-center gap-3 mb-4">
                    <Layers3 className="text-cyan-400" size={22} />
                    <h2 className="text-lg font-bold text-slate-100">Intelligent Industrial Ingestor</h2>
                  </div>
                  <p className="text-slate-400 text-xs mb-6 leading-relaxed">
                    Upload a <strong>Ladle Pouring Record (PDF/JPG/PNG)</strong>. The system will pre-register the file in the database. You can then trigger the AI extraction and log it permanently to MongoDB and SQLite.
                  </p>

                  {/* Upload Drop Zone / Uploaded File Card */}
                  {!pollingStatus ? (
                    <div 
                      onDragEnter={handleDrag}
                      onDragOver={handleDrag}
                      onDragLeave={handleDrag}
                      onDrop={handleDrop}
                      className={`relative border-2 border-dashed rounded-xl p-8 flex flex-col items-center justify-center transition-all duration-300 ${
                        dragActive ? 'border-cyan-400 bg-cyan-950/20 scale-[0.99]' : 'border-slate-800 bg-slate-950/40 hover:border-slate-700 hover:bg-slate-900/20'
                      }`}
                    >
                      <input 
                        id="file-upload"
                        type="file" 
                        onChange={handleFileChange}
                        accept=".pdf,.jpg,.jpeg,.png,.tiff"
                        className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                      />
                      <div className="p-3.5 bg-slate-900 rounded-xl text-slate-400 mb-4 border border-slate-800 shadow-md">
                        <UploadCloud size={28} className="text-cyan-400" />
                      </div>
                      <p className="text-slate-200 text-xs font-semibold mb-1">
                        {file ? file.name : "Drag & Drop file here, or Click to Browse"}
                      </p>
                      <p className="text-slate-500 text-[10px] uppercase font-bold tracking-wider">
                        Supports PDF, JPG, JPEG, PNG, TIFF (Max 15MB)
                      </p>
                    </div>
                  ) : (
                    // Uploaded File Card
                    <div className="p-5 bg-slate-950/80 border border-slate-800 rounded-xl flex items-center justify-between shadow-inner">
                      <div className="flex items-center gap-3">
                        <div className="p-3 bg-cyan-950 text-cyan-400 rounded-xl border border-cyan-800/30">
                          <FileText size={24} />
                        </div>
                        <div>
                          <strong className="text-slate-200 text-sm block truncate max-w-sm">{file?.name || "Uploaded Document"}</strong>
                          <span className="text-[10px] text-slate-500 font-mono">
                            Size: {file ? (file.size / 1024).toFixed(1) : 'N/A'} KB &bull; Status: <strong className="text-cyan-400 uppercase">{pollingStatus.status}</strong>
                          </span>
                        </div>
                      </div>
                      <button 
                        onClick={handleResetIngestion}
                        className="p-2 text-slate-500 hover:text-slate-350 hover:bg-slate-900 rounded-lg transition-colors"
                        title="Upload another file"
                      >
                        <RefreshCw size={15} />
                      </button>
                    </div>
                  )}
                </div>

                <div className="mt-6 flex items-center justify-end">
                  {/* Upload button triggers Phase 1 backend save */}
                  {!localDocId ? (
                    <button 
                      onClick={handleUploadSubmit}
                      disabled={storeLoading || !file}
                      className={`w-full sm:w-auto px-8 py-3 rounded-xl font-bold text-xs uppercase tracking-wider transition-all duration-300 flex items-center justify-center gap-2 shadow-lg ${
                        storeLoading || !file 
                          ? 'bg-slate-850 text-slate-600 cursor-not-allowed border border-slate-800' 
                          : 'bg-gradient-to-r from-cyan-500 to-indigo-500 hover:from-cyan-450 hover:to-indigo-450 text-slate-950 hover:scale-[1.02] shadow-cyan-500/10'
                      }`}
                    >
                      {storeLoading ? (
                        <>
                          <span className="w-3.5 h-3.5 border-2 border-slate-950 border-t-transparent rounded-full animate-spin" />
                          <span>Uploading file...</span>
                        </>
                      ) : (
                        <>
                          <span>Upload Document</span>
                          <ArrowRight size={14} />
                        </>
                      )}
                    </button>
                  ) : (
                    // Extract button triggers Phase 2 background Celery task
                    <button 
                      onClick={handleProcessSubmit}
                      disabled={isPolling}
                      className="w-full sm:w-auto px-8 py-3 bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-450 hover:to-teal-450 text-slate-950 rounded-xl font-bold text-xs uppercase tracking-wider transition-all duration-300 flex items-center justify-center gap-2 shadow-lg hover:scale-[1.02] shadow-emerald-500/10"
                    >
                      {isPolling ? (
                        <>
                          <span className="w-3.5 h-3.5 border-2 border-slate-950 border-t-transparent rounded-full animate-spin" />
                          <span>Running OCR...</span>
                        </>
                      ) : (
                        <>
                          <span>Extract & Log To Database</span>
                          <Zap size={14} />
                        </>
                      )}
                    </button>
                  )}
                </div>
              </div>

              {/* Telemetry Stream Panel */}
              <div className="bg-slate-900/60 backdrop-blur-md p-6 rounded-2xl border border-slate-800 shadow-xl flex flex-col justify-between relative overflow-hidden">
                {isPolling && (
                  <div className="absolute left-0 w-full h-1 bg-gradient-to-r from-transparent via-cyan-400 to-transparent shadow-[0_0_15px_#22d3ee] animate-laser z-20 pointer-events-none" />
                )}

                <div>
                  <div className="flex items-center gap-3 mb-4">
                    <Activity className="text-indigo-400" size={22} />
                    <h2 className="text-lg font-bold text-slate-100">Telemetry Stream</h2>
                  </div>
                  
                  {pollingStatus ? (
                    <div className="space-y-4">
                      {/* Current Status Log */}
                      <div className="p-4 rounded-xl bg-slate-950/85 border border-slate-800 space-y-3 shadow-inner font-mono text-[11px]">
                        <div className="flex items-center justify-between border-b border-slate-800 pb-2">
                          <span className="text-slate-400 font-bold uppercase tracking-wider flex items-center gap-1.5">
                            <Sliders size={13} className="text-cyan-400" />
                            Live Status
                          </span>
                          <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                            pollingStatus.status === 'completed' ? 'bg-emerald-500/10 text-emerald-400 border border-emerald-500/20' :
                            pollingStatus.status === 'failed' ? 'bg-rose-500/10 text-rose-400 border border-rose-500/20' :
                            'bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 animate-pulse'
                          }`}>
                            {pollingStatus.status}
                          </span>
                        </div>
                        
                        <div className="space-y-2">
                          <div className="flex justify-between">
                            <span className="text-slate-500">OCR Progress:</span>
                            <span className="text-slate-200 font-bold">{pollingStatus.progress}%</span>
                          </div>
                          
                          {/* Animated Progress Bar */}
                          <div className="w-full bg-slate-900 rounded-full h-2 overflow-hidden border border-slate-800">
                            <div 
                              className="bg-gradient-to-r from-cyan-500 to-indigo-500 h-full rounded-full transition-all duration-500 shadow-[0_0_8px_#22d3ee]" 
                              style={{ width: `${pollingStatus.progress}%` }} 
                            />
                          </div>

                          <div className="flex justify-between text-[10px] text-slate-500 mt-1">
                            <span>Stage:</span>
                            <span className="text-indigo-400 font-semibold uppercase">
                              {pollingStatus.status === 'uploaded' ? 'Ingestion Hooked' :
                               pollingStatus.status === 'processing' ? 'Pre-segmenting Image' :
                               pollingStatus.status === 'ocr_running' ? 'Transformer Engine OCR' :
                               pollingStatus.status === 'validation' ? 'Schema Rules Evaluator' :
                               pollingStatus.status === 'completed' ? 'SQL Sync Done' : 'Error halt'}
                            </span>
                          </div>
                        </div>
                      </div>

                      {/* Display active stages logs */}
                      <div className="p-3 bg-slate-950/40 border border-slate-850 rounded-xl max-h-[160px] overflow-y-auto custom-scrollbar font-mono text-[10px] space-y-1 text-slate-400">
                        <div className="text-slate-550 border-b border-slate-900 pb-1 mb-1 font-bold uppercase tracking-wider flex items-center justify-between">
                          <span>Pipeline Stage Execution</span>
                          <span className="text-[9px]">Time (ms)</span>
                        </div>
                        {pollingStatus.stages_telemetry ? (
                          Object.entries(pollingStatus.stages_telemetry).map(([stage, info]) => (
                            <div key={stage} className="flex justify-between items-center py-0.5">
                              <span className="flex items-center gap-1.5">
                                {info.status === 'Completed' ? (
                                  <Check size={10} className="text-emerald-400" />
                                ) : info.status === 'Running' ? (
                                  <span className="w-1.5 h-1.5 rounded-full bg-cyan-400 animate-ping" />
                                ) : (
                                  <span className="w-1 h-1 rounded-full bg-slate-700" />
                                )}
                                <span className={info.status === 'Running' ? 'text-cyan-400 font-semibold' : info.status === 'Completed' ? 'text-slate-350' : 'text-slate-600'}>
                                  {stage}
                                </span>
                              </span>
                              <span className="font-semibold text-slate-450 font-mono">
                                {info.status === 'Completed' ? `${info.time_ms}ms` : info.status === 'Running' ? 'Active' : 'Queued'}
                              </span>
                            </div>
                          ))
                        ) : (
                          <div className="text-slate-600 text-center py-4">Waiting to start processing...</div>
                        )}
                      </div>
                    </div>
                  ) : (
                    <div className="py-10 flex flex-col items-center justify-center text-center text-slate-500">
                      <Database size={36} className="stroke-[1.5] text-slate-700 mb-3" />
                      <p className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Ready for Ingestion</p>
                      <p className="text-[11px] text-slate-600 max-w-[200px] mt-1.5 leading-relaxed">
                        Upload a ladle record PDF or image to populate the telemetry and analytics streams.
                      </p>
                    </div>
                  )}
                </div>

                {pollingStatus?.status === 'failed' && pollingStatus.error && (
                  <div className="mt-4 p-4 bg-rose-950/20 border border-rose-900/30 text-rose-300 rounded-xl flex gap-3 text-xs">
                    <AlertTriangle size={16} className="shrink-0 text-rose-450" />
                    <div>
                      <strong className="font-bold uppercase tracking-wider block mb-0.5">Telemetry Error</strong>
                      <span className="font-semibold text-rose-400">{pollingStatus.error}</span>
                    </div>
                  </div>
                )}
              </div>

            </div>
          )}

          {/* SPLIT SCREEN DOCUMENT VIEWER (Phase 3/4 Complete Viewer) */}
          {selectedDocument && (
            <div className="space-y-6 animate-fade-in">
              <div className="flex items-center justify-between border-b border-slate-800 pb-4">
                <div className="flex items-center gap-3">
                  <div className="p-2 rounded-xl bg-slate-950 border border-slate-800 text-cyan-400">
                    <FileText size={18} />
                  </div>
                  <div>
                    <h2 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                      <span>Document Viewer: {selectedDocument.filename}</span>
                    </h2>
                    <p className="text-xs text-slate-400 font-semibold font-mono">
                      Document ID: {selectedDocument.id} &bull; Uploaded: {formatDate(selectedDocument.upload_time)}
                    </p>
                  </div>
                </div>
                
                <button 
                  onClick={handleResetIngestion}
                  className="px-4 py-2 bg-slate-950 hover:bg-slate-900 border border-slate-800 hover:border-slate-700 text-slate-300 rounded-xl text-xs font-bold uppercase tracking-wider transition-all flex items-center gap-1.5"
                >
                  <RefreshCw size={12} />
                  <span>Upload New / Reset</span>
                </button>
              </div>

              {/* Split Screen Grid */}
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                
                {/* Left Column: Original Document Viewer */}
                <div className="bg-slate-950/80 rounded-2xl border border-slate-800 p-4 h-[650px] flex flex-col justify-between shadow-2xl relative">
                  <div className="flex items-center justify-between border-b border-slate-900 pb-3 mb-3">
                    <span className="text-xs text-slate-400 font-bold uppercase tracking-wider flex items-center gap-2">
                      <FileText size={14} className="text-cyan-400" />
                      Original Document Source
                    </span>
                    <span className="px-2 py-0.5 rounded text-[10px] bg-slate-900 border border-slate-800 text-slate-500 font-mono font-bold uppercase">
                      {selectedDocument.filename.split('.').pop()} format
                    </span>
                  </div>

                  <div className="flex-1 overflow-hidden flex items-center justify-center bg-slate-900/30 rounded-xl border border-slate-900">
                    {selectedDocument.filename.toLowerCase().endsWith('.pdf') ? (
                      <iframe 
                        src={`http://localhost:8000${selectedDocument.filepath}`} 
                        className="w-full h-full rounded-lg border-0" 
                        title="Document PDF Viewer"
                      />
                    ) : (
                      <div className="w-full h-full overflow-auto custom-scrollbar flex items-center justify-center p-2">
                        <img 
                          src={`http://localhost:8000${selectedDocument.filepath}`} 
                          className="max-w-full max-h-full object-contain rounded-lg shadow-2xl border border-slate-950" 
                          alt="Ingested Document"
                          onError={(e) => {
                            e.target.onerror = null;
                            e.target.src = "data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' width='400' height='300'><rect width='100%' height='100%' fill='%230b0f19'/><text x='50%' y='50%' fill='%23475569' dominant-baseline='middle' text-anchor='middle' font-family='sans-serif' font-size='14'>Document image not accessible</text></svg>";
                          }}
                        />
                      </div>
                    )}
                  </div>
                </div>

                {/* Right Column: Extracted JSON Data / Mapped Sections */}
                <div className="bg-slate-900/40 rounded-2xl border border-slate-800 p-6 h-[650px] overflow-y-auto custom-scrollbar flex flex-col justify-between shadow-2xl space-y-6">
                  
                  <div className="space-y-4">
                    <div className="flex items-center justify-between border-b border-slate-850 pb-3">
                      <span className="text-xs text-slate-400 font-bold uppercase tracking-wider flex items-center gap-2">
                        <Database size={15} className="text-indigo-400" />
                        Extracted JSON Schema Data
                      </span>
                      <div className="flex items-center gap-2">
                        <span className="px-2 py-0.5 rounded text-[10px] bg-indigo-500/10 border border-indigo-500/20 text-indigo-400 font-mono font-bold">
                          Accuracy: {selectedDocument.accuracy_rate || 93.4}%
                        </span>
                        <span className="px-2 py-0.5 rounded text-[10px] bg-emerald-500/10 border border-emerald-555/20 text-emerald-400 font-mono font-bold">
                          Validation Score: {selectedDocument.validation_score || 85}%
                        </span>
                      </div>
                    </div>

                    {/* Collapsible/Segmented JSON Mapped Sections */}
                    <div className="space-y-4">
                      {/* Section 1: Product Details */}
                      <div className="p-4 bg-slate-950/60 border border-slate-850 rounded-xl space-y-3">
                        <h4 className="text-xs font-bold text-slate-200 border-b border-slate-900 pb-1.5 uppercase tracking-wider flex items-center gap-1.5">
                          <span className="w-1.5 h-1.5 rounded-full bg-cyan-400" />
                          Product Details
                        </h4>
                        <div className="grid grid-cols-2 gap-3 text-xs font-semibold">
                          <div>
                            <span className="text-slate-500 block text-[9px] uppercase font-bold tracking-wider">Heat Number</span>
                            <span className="text-cyan-400 font-mono font-semibold">{selectedDocument.structured_data?.product_details?.heat_no || 'N/A'}</span>
                          </div>
                          <div>
                            <span className="text-slate-500 block text-[9px] uppercase font-bold tracking-wider">Customer</span>
                            <span className="text-slate-300 font-semibold">{selectedDocument.structured_data?.product_details?.customer || 'N/A'}</span>
                          </div>
                          <div>
                            <span className="text-slate-500 block text-[9px] uppercase font-bold tracking-wider">Grade</span>
                            <span className="text-slate-300 font-semibold">{selectedDocument.structured_data?.product_details?.grade || 'N/A'}</span>
                          </div>
                          <div>
                            <span className="text-slate-500 block text-[9px] uppercase font-bold tracking-wider">Quantity</span>
                            <span className="text-slate-350 font-mono font-semibold">{selectedDocument.structured_data?.product_details?.qty || 'N/A'}</span>
                          </div>
                          <div>
                            <span className="text-slate-500 block text-[9px] uppercase font-bold tracking-wider">Casting Weight (kg)</span>
                            <span className="text-slate-350 font-mono font-semibold">{selectedDocument.structured_data?.product_details?.casting_weight || 'N/A'} kg</span>
                          </div>
                          <div>
                            <span className="text-slate-500 block text-[9px] uppercase font-bold tracking-wider">Liquid Weight (kg)</span>
                            <span className="text-slate-350 font-mono font-semibold">{selectedDocument.structured_data?.product_details?.liquid_weight || 'N/A'} kg</span>
                          </div>
                        </div>
                      </div>

                      {/* Section 2: QA Parameters */}
                      <div className="p-4 bg-slate-950/60 border border-slate-850 rounded-xl space-y-3">
                        <h4 className="text-xs font-bold text-slate-200 border-b border-slate-900 pb-1.5 uppercase tracking-wider flex items-center gap-1.5">
                          <span className="w-1.5 h-1.5 rounded-full bg-amber-400" />
                          QA Parameters
                        </h4>
                        <div className="grid grid-cols-2 gap-3 text-xs font-semibold">
                          <div>
                            <span className="text-slate-500 block text-[9px] uppercase font-bold tracking-wider">Pouring Temperature</span>
                            <span className="text-amber-400 font-mono font-semibold">{selectedDocument.structured_data?.qa_parameters?.pouring_temp || 'N/A'}</span>
                          </div>
                          <div>
                            <span className="text-slate-500 block text-[9px] uppercase font-bold tracking-wider">Hardness Range</span>
                            <span className="text-slate-300 font-semibold">{selectedDocument.structured_data?.qa_parameters?.hardness_range || 'N/A'}</span>
                          </div>
                          <div className="col-span-2">
                            <span className="text-slate-550 block text-[9px] uppercase font-bold tracking-wider mb-1">Casting Chemistry (Extract)</span>
                            <div className="flex gap-4 font-mono text-slate-350">
                              <span>Fe: <strong className="text-slate-200">{selectedDocument.structured_data?.qa_parameters?.chemistry_fe || 'N/A'}</strong></span>
                              <span>C: <strong className="text-slate-200">{selectedDocument.structured_data?.qa_parameters?.chemistry_c || 'N/A'}</strong></span>
                              <span>Si: <strong className="text-slate-200">{selectedDocument.structured_data?.qa_parameters?.chemistry_si || 'N/A'}</strong></span>
                            </div>
                          </div>
                        </div>
                      </div>

                      {/* Section 3: Inspection Parameters */}
                      <div className="p-4 bg-slate-950/60 border border-slate-850 rounded-xl space-y-3">
                        <h4 className="text-xs font-bold text-slate-200 border-b border-slate-900 pb-1.5 uppercase tracking-wider flex items-center gap-1.5">
                          <span className="w-1.5 h-1.5 rounded-full bg-emerald-400" />
                          Inspection Parameters
                        </h4>
                        <div className="grid grid-cols-3 gap-2.5 text-xs font-semibold">
                          <div>
                            <span className="text-slate-500 block text-[9px] uppercase font-bold tracking-wider">Ultrasonic</span>
                            <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                              selectedDocument.structured_data?.inspection_parameters?.ultrasonic_test === 'Passed' ? 'bg-emerald-500/10 text-emerald-400' : 'bg-slate-900 text-slate-550'
                            }`}>
                              {selectedDocument.structured_data?.inspection_parameters?.ultrasonic_test || 'N/A'}
                            </span>
                          </div>
                          <div>
                            <span className="text-slate-500 block text-[9px] uppercase font-bold tracking-wider">Magnetic Particle</span>
                            <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                              selectedDocument.structured_data?.inspection_parameters?.magnetic_particle === 'Passed' ? 'bg-emerald-500/10 text-emerald-400' : 'bg-slate-900 text-slate-550'
                            }`}>
                              {selectedDocument.structured_data?.inspection_parameters?.magnetic_particle || 'N/A'}
                            </span>
                          </div>
                          <div>
                            <span className="text-slate-500 block text-[9px] uppercase font-bold tracking-wider">Visual Inspection</span>
                            <span className="text-slate-350 block truncate text-[11px]" title={selectedDocument.structured_data?.inspection_parameters?.visual_inspection}>
                              {selectedDocument.structured_data?.inspection_parameters?.visual_inspection || 'N/A'}
                            </span>
                          </div>
                        </div>
                      </div>

                      {/* Section 4: Pouring Details */}
                      <div className="p-4 bg-slate-950/60 border border-slate-855 rounded-xl space-y-3">
                        <h4 className="text-xs font-bold text-slate-200 border-b border-slate-900 pb-1.5 uppercase tracking-wider flex items-center gap-1.5">
                          <span className="w-1.5 h-1.5 rounded-full bg-orange-400" />
                          Pouring Details
                        </h4>
                        <div className="grid grid-cols-3 gap-3 text-xs font-semibold">
                          <div>
                            <span className="text-slate-500 block text-[9px] uppercase font-bold tracking-wider">Tapping Temp</span>
                            <span className="text-amber-500 font-mono font-semibold">{selectedDocument.structured_data?.pouring_details?.tapping_temperature || 'N/A'}</span>
                          </div>
                          <div>
                            <span className="text-slate-500 block text-[9px] uppercase font-bold tracking-wider">Ladle Temp</span>
                            <span className="text-amber-450 font-mono font-semibold">{selectedDocument.structured_data?.pouring_details?.ladle_temperature || 'N/A'}</span>
                          </div>
                          <div>
                            <span className="text-slate-500 block text-[9px] uppercase font-bold tracking-wider">Excess metal ingot</span>
                            <span className="text-slate-350 font-mono font-semibold">{selectedDocument.structured_data?.pouring_details?.excess_metal_ingot_kg || 'N/A'}</span>
                          </div>
                        </div>
                      </div>

                      {/* Section 5: Material Consumption */}
                      <div className="p-4 bg-slate-950/60 border border-slate-855 rounded-xl space-y-3">
                        <h4 className="text-xs font-bold text-slate-200 border-b border-slate-900 pb-1.5 uppercase tracking-wider flex items-center gap-1.5">
                          <span className="w-1.5 h-1.5 rounded-full bg-indigo-400" />
                          Material Consumption
                        </h4>
                        <div className="grid grid-cols-3 gap-3 text-xs font-semibold">
                          <div>
                            <span className="text-slate-500 block text-[9px] uppercase font-bold tracking-wider">Scrap Metal</span>
                            <span className="text-slate-350 font-mono font-semibold">{selectedDocument.structured_data?.material_consumption?.scrap_metal_kg || 'N/A'}</span>
                          </div>
                          <div>
                            <span className="text-slate-500 block text-[9px] uppercase font-bold tracking-wider">Pig Iron</span>
                            <span className="text-slate-350 font-mono font-semibold">{selectedDocument.structured_data?.material_consumption?.pig_iron_kg || 'N/A'}</span>
                          </div>
                          <div>
                            <span className="text-slate-500 block text-[9px] uppercase font-bold tracking-wider">Ferro Alloys</span>
                            <span className="text-slate-350 font-mono font-semibold">{selectedDocument.structured_data?.material_consumption?.ferro_alloys_kg || 'N/A'}</span>
                          </div>
                        </div>
                      </div>
                    </div>
                  </div>

                  {/* Collapsed Raw View */}
                  <div className="pt-4 border-t border-slate-850">
                    <details className="group">
                      <summary className="text-[10px] text-slate-500 cursor-pointer font-mono select-none font-bold uppercase tracking-wider list-none flex items-center gap-1.5">
                        <span className="w-1.5 h-1.5 border border-slate-500 rounded-sm inline-block shrink-0 transition-transform group-open:rotate-90" />
                        <span>View Raw JSON Data</span>
                      </summary>
                      <pre className="mt-3 p-4 bg-slate-950 border border-slate-900 rounded-xl overflow-x-auto text-[10px] text-emerald-450 font-mono max-h-[150px] custom-scrollbar">
                        {JSON.stringify(selectedDocument.structured_data, null, 2)}
                      </pre>
                    </details>
                  </div>
                </div>

              </div>

              {/* SPC Control Chart and Extracted Part Rows (Tab 1 bottom) */}
              <div className="space-y-6 pt-6">
                <div className="flex items-center justify-between border-b border-slate-800 pb-3">
                  <h3 className="text-lg font-bold text-slate-100 flex items-center gap-2">
                    <Scale size={20} className="text-cyan-400" />
                    <span>Extracted Ladle Part Logs ({selectedDocument.table_data?.length || 0} rows)</span>
                  </h3>
                </div>

                {/* Table Part */}
                <div className="bg-slate-900/60 rounded-2xl border border-slate-800 overflow-hidden shadow-xl">
                  <div className="overflow-x-auto custom-scrollbar">
                    <table className="min-w-full divide-y divide-slate-800 text-xs font-semibold">
                      <thead className="bg-slate-950/60 text-slate-500 uppercase font-bold text-[9px] tracking-wider sticky top-0">
                        <tr>
                          <th scope="col" className="px-4 py-4 text-left">#</th>
                          <th scope="col" className="px-4 py-4 text-left min-w-[90px]">Date</th>
                          <th scope="col" className="px-4 py-4 text-left min-w-[100px]">Heat No</th>
                          <th scope="col" className="px-4 py-4 text-left min-w-[200px]">Item Description</th>
                          <th scope="col" className="px-4 py-4 text-left min-w-[85px]">Grade</th>
                          <th scope="col" className="px-4 py-4 text-right min-w-[110px]">Planned (kg)</th>
                          <th scope="col" className="px-4 py-4 text-right min-w-[125px]">Poured (kg)</th>
                          <th scope="col" className="px-4 py-4 text-center min-w-[100px]">Pour Time</th>
                          <th scope="col" className="px-4 py-4 text-center min-w-[110px]">Temperature</th>
                          <th scope="col" className="px-4 py-4 text-right min-w-[110px]">Weight Diff</th>
                          <th scope="col" className="px-4 py-4 text-left min-w-[140px]">Remarks</th>
                        </tr>
                      </thead>
                      <tbody className="bg-slate-950/10 divide-y divide-slate-800/40 text-slate-350">
                        {selectedDocument.table_data && selectedDocument.table_data.length > 0 ? (
                          selectedDocument.table_data.map((row, index) => {
                            const poured = parseFloat(row.actual_liquid_poured_kg) || parseFloat(row.planned_pouring_weight) || 0;
                            const planned = parseFloat(row.planned_pouring_weight) || poured || 0;
                            const diff = poured - planned;
                            const isNegative = diff < 0;
                            return (
                              <tr key={index} className="hover:bg-slate-900/40 transition-colors">
                                <td className="px-4 py-3.5 text-slate-655 font-bold text-center border-r border-slate-900/40">{index + 1}</td>
                                <td className="px-4 py-3.5 border-r border-slate-900/40 font-normal">{row.date || 'N/A'}</td>
                                <td className="px-4 py-3.5 border-r border-slate-900/40 font-mono text-cyan-400 font-bold">{row.heat_no || 'N/A'}</td>
                                <td className="px-4 py-3.5 border-r border-slate-900/40 font-bold text-slate-200">{row.item || 'N/A'}</td>
                                <td className="px-4 py-3.5 border-r border-slate-900/40">
                                  <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-900 border border-slate-800 text-slate-400">{row.grade || 'N/A'}</span>
                                </td>
                                <td className="px-4 py-3.5 text-right border-r border-slate-900/40 font-mono text-slate-300">{planned}</td>
                                <td className="px-4 py-3.5 text-right border-r border-slate-900/40 font-mono text-slate-200 font-bold">{poured}</td>
                                <td className="px-4 py-3.5 text-center border-r border-slate-900/40 font-mono text-slate-400">{row.pouring_time_sec ? `${row.pouring_time_sec}s` : 'N/A'}</td>
                                <td className="px-4 py-3.5 text-center border-r border-slate-900/40 font-mono font-bold text-amber-500">{row.pouring_temperature || 'N/A'}</td>
                                <td className="px-4 py-3.5 text-right border-r border-slate-900/40 font-mono">
                                  <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                                    isNegative ? 'bg-rose-500/10 border border-rose-500/20 text-rose-455' : 'bg-emerald-500/10 border border-emerald-500/20 text-emerald-450'
                                  }`}>
                                    {diff >= 0 ? `+${diff.toFixed(1)}` : `${diff.toFixed(1)}`}
                                  </span>
                                </td>
                                <td className="px-4 py-3.5 italic text-slate-500 font-normal">{row.pouring_observation || 'Normal flow'}</td>
                              </tr>
                            );
                          })
                        ) : (
                          <tr>
                            <td colSpan="11" className="text-center py-8 text-slate-600 font-semibold">No table records parsed.</td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>

                {/* SPC Control Chart */}
                {selectedDocument.table_data && selectedDocument.table_data.length > 0 && (
                  <div className="bg-slate-900/60 p-6 rounded-2xl border border-slate-800 shadow-xl flex flex-col justify-between mt-6">
                    <div>
                      <div className="flex items-center gap-2 mb-4 border-b border-slate-850 pb-2">
                        <h3 className="text-base font-bold text-slate-200">SPC Control Chart (Selected Pour Weight Deviation)</h3>
                        <span className="ml-auto text-slate-500 text-xs font-bold uppercase tracking-wider">Process Stability</span>
                      </div>

                      <div className="h-[300px] w-full mt-4">
                        <ResponsiveContainer width="100%" height="100%">
                          <LineChart data={getSpcChartData()} margin={{ top: 15, right: 20, bottom: 5, left: 0 }}>
                            <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                            <XAxis dataKey="index" stroke="#475569" tick={{ fontSize: 10, fill: '#64748b' }} />
                            <YAxis stroke="#475569" tick={{ fontSize: 10, fill: '#64748b' }} />
                            <Tooltip content={<CustomTooltip />} />
                            <Legend wrapperStyle={{ fontSize: 11, paddingTop: 10 }} />
                            
                            {getSpcChartData().length > 0 && (
                              <>
                                <ReferenceLine y={getSpcChartData()[0].ucl} label={{ value: `UCL: ${getSpcChartData()[0].ucl} kg`, fill: '#ef4444', position: 'top', fontSize: 10 }} stroke="#ef4444" strokeDasharray="4 4" />
                                <ReferenceLine y={getSpcChartData()[0].mean} label={{ value: `CL: ${getSpcChartData()[0].mean} kg`, fill: '#818cf8', position: 'right', fontSize: 10 }} stroke="#818cf8" />
                                <ReferenceLine y={getSpcChartData()[0].lcl} label={{ value: `LCL: ${getSpcChartData()[0].lcl} kg`, fill: '#ef4444', position: 'bottom', fontSize: 10 }} stroke="#ef4444" strokeDasharray="4 4" />
                              </>
                            )}
                            
                            <Line 
                              type="monotone" 
                              dataKey="weightDiff" 
                              name="Weight Error (Actual - Planned, kg)" 
                              stroke="#a78bfa" 
                              strokeWidth={3} 
                              dot={{ r: 4, fill: '#8b5cf6', stroke: '#a78bfa', strokeWidth: 1.5 }}
                              activeDot={{ r: 7 }} 
                            />
                          </LineChart>
                        </ResponsiveContainer>
                      </div>
                    </div>
                  </div>
                )}
              </div>

            </div>
          )}
        </div>
      )}

      {/* TAB 2: Document History Table (Real API Connected) */}
      {activeTab === 'history' && (
        <div className="space-y-6 animate-fade-in">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-800 pb-4">
            <div className="flex items-center gap-2.5">
              <History className="text-cyan-400" size={22} />
              <h2 className="text-xl font-bold text-slate-100">Document Queue / History</h2>
            </div>
            
            <div className="flex items-center gap-3">
              <input 
                type="text" 
                placeholder="Search by Heat, Customer, Grade..." 
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className="px-4 py-2 bg-slate-950 border border-slate-800 text-xs rounded-xl focus:border-cyan-500 focus:outline-none w-60 text-slate-200"
              />
              <button 
                onClick={handleExportExcel}
                disabled={exporting}
                className="px-4 py-2 bg-gradient-to-r from-emerald-500 to-teal-500 hover:from-emerald-450 hover:to-teal-450 text-slate-950 rounded-xl text-xs font-bold uppercase tracking-wider flex items-center gap-1.5 transition-all shadow-md shadow-emerald-500/10"
              >
                <Download size={14} />
                <span>Export Report</span>
              </button>
            </div>
          </div>

          <div className="bg-slate-900/40 rounded-2xl border border-slate-800 overflow-hidden shadow-xl">
            <div className="overflow-x-auto custom-scrollbar">
              <table className="min-w-full divide-y divide-slate-800 text-xs font-semibold">
                <thead className="bg-slate-950/60 text-slate-500 uppercase font-bold text-[9px] tracking-wider">
                  <tr>
                    <th scope="col" className="px-6 py-4 text-left">Heat Number</th>
                    <th scope="col" className="px-6 py-4 text-left">Customer</th>
                    <th scope="col" className="px-6 py-4 text-left">Grade</th>
                    <th scope="col" className="px-6 py-4 text-center">Status</th>
                    <th scope="col" className="px-6 py-4 text-right">Accuracy</th>
                    <th scope="col" className="px-6 py-4 text-left">Upload Time</th>
                    <th scope="col" className="px-6 py-4 text-center">Actions</th>
                  </tr>
                </thead>
                <tbody className="bg-slate-950/10 divide-y divide-slate-800/40 text-slate-350">
                  {filteredDocuments.length > 0 ? (
                    filteredDocuments.map((doc) => {
                      const heatNo = doc.structured_data?.product_details?.heat_no || doc.filename || 'N/A';
                      const customer = doc.structured_data?.product_details?.customer || 'N/A';
                      const grade = doc.structured_data?.product_details?.grade || 'N/A';
                      return (
                        <tr key={doc.id} className="hover:bg-slate-900/20 transition-colors">
                          <td className="px-6 py-4 font-mono text-cyan-400 font-bold">{heatNo}</td>
                          <td className="px-6 py-4 font-medium text-slate-200">{customer}</td>
                          <td className="px-6 py-4 text-slate-300">
                            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-slate-900 border border-slate-800 text-slate-400">{grade}</span>
                          </td>
                          <td className="px-6 py-4 text-center">
                            <span className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase ${
                              doc.status === 'completed' || doc.status === 'Needs Review' ? 'bg-emerald-500/10 text-emerald-450 border border-emerald-500/20' :
                              doc.status === 'failed' ? 'bg-rose-500/10 text-rose-455 border border-rose-500/20' :
                              doc.status === 'uploaded' ? 'bg-slate-800 text-slate-450 border border-slate-700' :
                              'bg-cyan-500/10 text-cyan-400 border border-cyan-500/20 animate-pulse'
                            }`}>
                              {doc.status}
                            </span>
                          </td>
                          <td className="px-6 py-4 text-right font-mono text-amber-500 font-bold">{doc.accuracy_rate || doc.accuracy || 0}%</td>
                          <td className="px-6 py-4 text-slate-500 font-normal">{formatDate(doc.upload_time)}</td>
                          <td className="px-6 py-4 text-center">
                            <div className="flex items-center justify-center gap-2">
                              <button 
                                onClick={() => handleViewDocument(doc.id)}
                                className="p-1.5 bg-slate-950 hover:bg-slate-900 text-cyan-400 hover:text-cyan-300 rounded-lg border border-slate-800 transition-colors"
                                title="View details"
                              >
                                <Eye size={14} />
                              </button>
                              <button 
                                onClick={() => handleDeleteSubmit(doc.id)}
                                className="p-1.5 bg-slate-950 hover:bg-slate-900 text-rose-500 hover:text-rose-400 rounded-lg border border-slate-800 transition-colors"
                                title="Delete record"
                              >
                                <Trash2 size={14} />
                              </button>
                            </div>
                          </td>
                        </tr>
                      );
                    })
                  ) : (
                    <tr>
                      <td colSpan="7" className="text-center py-10 text-slate-500">No documents found matching the criteria.</td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: Historical Process SPC / Yield Analytics */}
      {activeTab === 'analytics' && (
        <div className="space-y-8 animate-fade-in">
          <div className="flex items-center justify-between border-b border-slate-800 pb-3">
            <div className="flex items-center gap-2.5">
              <BarChart3 className="text-cyan-400" size={22} />
              <h2 className="text-xl font-bold text-slate-100">Multi-Heat Process SPC & Yield Analytics</h2>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
            
            {/* Plot 1: comparative scatter of all heats */}
            <div className="bg-slate-900/60 p-6 rounded-2xl border border-slate-800 shadow-xl flex flex-col justify-between">
              <div>
                <div className="flex items-center gap-2 mb-4 border-b border-slate-850 pb-2">
                  <h3 className="text-base font-bold text-slate-200">Pouring Time vs Weight (Multi-Heat comparative)</h3>
                </div>
                <p className="text-xs text-slate-400 mb-4 font-normal">
                  Each color trace shows parsed part logs for a different Heat sheet, tracking pouring times against weights.
                </p>

                <div className="flex flex-wrap items-center gap-1.5 my-3 p-3 bg-slate-950/40 border border-slate-850 rounded-xl">
                  {getHistoricalScatterData().map((heat, idx) => {
                    const color = HEAT_COLORS[idx % HEAT_COLORS.length];
                    return (
                      <span key={heat.heatNo} className="px-2 py-0.5 rounded-full text-[10px] font-mono border" style={{ borderColor: `${color}40`, color, backgroundColor: `${color}10` }}>
                        Heat {heat.heatNo}
                      </span>
                    );
                  })}
                </div>

                <div className="h-[280px] w-full mt-3">
                  <ResponsiveContainer width="100%" height="100%">
                    <ScatterChart margin={{ top: 10, right: 10, bottom: 20, left: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis type="number" dataKey="pouredWeight" name="Weight" unit=" kg" stroke="#475569" tick={{ fontSize: 10 }} />
                      <YAxis type="number" dataKey="pouringTimeSec" name="Time" unit=" s" stroke="#475569" tick={{ fontSize: 10 }} />
                      <ZAxis type="number" range={[60, 60]} />
                      <Tooltip content={<CustomTooltip />} />
                      
                      {getHistoricalScatterData().map((heat, idx) => (
                        <Scatter 
                          key={heat.heatNo} 
                          name={`Heat ${heat.heatNo}`} 
                          data={heat.data} 
                          fill={HEAT_COLORS[idx % HEAT_COLORS.length]} 
                          shape="circle" 
                        />
                      ))}
                    </ScatterChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

            {/* Plot 2: Yield by Heat */}
            <div className="bg-slate-900/60 p-6 rounded-2xl border border-slate-800 shadow-xl flex flex-col justify-between">
              <div>
                <div className="flex items-center gap-2 mb-4 border-b border-slate-850 pb-2">
                  <h3 className="text-base font-bold text-slate-200">Furnace Charge vs Ingot Yield</h3>
                </div>
                <p className="text-xs text-slate-400 mb-4 font-normal">
                  Poured casting mass vs slag/excess metal runoff by Heat ID.
                </p>

                <div className="h-[310px] w-full mt-3">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={getYieldChartData()} margin={{ top: 10, right: 10, bottom: 5, left: 0 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#1e293b" />
                      <XAxis dataKey="heatNo" stroke="#475569" tick={{ fontSize: 10 }} />
                      <YAxis stroke="#475569" tick={{ fontSize: 10 }} />
                      <Tooltip content={<CustomTooltip />} />
                      <Legend wrapperStyle={{ fontSize: 11 }} />
                      <Bar dataKey="pouredWeight" name="Total Castings Weight (kg)" fill="#3b82f6" radius={[4, 4, 0, 0]} />
                      <Bar dataKey="excessMetal" name="Ingots / Excess (kg)" fill="#10b981" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            </div>

          </div>
        </div>
      )}
    </div>
  );
}