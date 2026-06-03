import { create } from 'zustand';
import { documentApi } from '../services/api';

export interface DocumentQueryParams {
    heat_no?: string;
    customer?: string;
    batch_number?: string;
    date?: string;
    product?: string;
    status?: string;
    limit?: number;
    skip?: number;
}

export interface TelemetryStage {
    status: string;
    confidence: number;
    time_ms: number;
}

export interface Document {
    id: string;
    document_id?: string;
    filename: string;
    filepath: string;
    size: number;
    pages: number;
    upload_time: string;
    status: string;
    progress: number;
    validation_score: number;
    handwriting_confidence?: number;
    accuracy_rate?: number;
    stages_telemetry?: Record<string, TelemetryStage>;
    structured_data?: any;
    table_data?: any[];
    validation_rules?: any[];
    cross_validation?: any;
    ai_insights?: string[];
    handwriting_data?: any[];
    timeline?: any[];
    error?: string;
}

export interface DashboardStats {
    total_documents: number;
    processed_today: number;
    average_accuracy: number;
    failed_documents: number;
}

export interface DocumentState {
    documents: Document[];
    selectedDocument: Document | null;
    dashboardStats: DashboardStats | null;
    loading: boolean;
    errors: string | null;
    
    fetchDocuments: (params?: DocumentQueryParams) => Promise<void>;
    fetchDocumentDetails: (id: string) => Promise<void>;
    fetchDashboardStats: () => Promise<void>;
    uploadDocument: (file: File) => Promise<any>;
    processDocument: (id: string) => Promise<any>;
    deleteDocument: (id: string) => Promise<void>;
    setSelectedDocument: (doc: Document | null) => void;
    clearErrors: () => void;
}

export const useDocumentStore = create<DocumentState>((set, get) => ({
    documents: [],
    selectedDocument: null,
    dashboardStats: null,
    loading: false,
    errors: null,

    setSelectedDocument: (doc) => set({ selectedDocument: doc }),
    clearErrors: () => set({ errors: null }),

    fetchDocuments: async (params) => {
        set({ loading: true, errors: null });
        try {
            const data = await documentApi.getDocuments(params);
            set({ documents: data, loading: false });
        } catch (err: any) {
            console.error("fetchDocuments error:", err);
            set({ 
                errors: err.response?.data?.detail || err.message || "Failed to load documents", 
                loading: false 
            });
        }
    },

    fetchDocumentDetails: async (id) => {
        set({ loading: true, errors: null });
        try {
            const data = await documentApi.getDocument(id);
            set({ selectedDocument: data, loading: false });
        } catch (err: any) {
            console.error("fetchDocumentDetails error:", err);
            set({ 
                errors: err.response?.data?.detail || err.message || "Failed to load document details", 
                loading: false 
            });
        }
    },

    fetchDashboardStats: async () => {
        try {
            const data = await documentApi.getDashboardStats();
            set({ dashboardStats: data });
        } catch (err: any) {
            console.error("fetchDashboardStats error:", err);
        }
    },

    uploadDocument: async (file) => {
        set({ loading: true, errors: null });
        try {
            const result = await documentApi.uploadDocument(file);
            set({ loading: false });
            // Refresh documents list and stats
            await get().fetchDocuments();
            await get().fetchDashboardStats();
            return result;
        } catch (err: any) {
            console.error("uploadDocument error:", err);
            const errMsg = err.response?.data?.detail || err.message || "Failed to upload document";
            set({ errors: errMsg, loading: false });
            throw new Error(errMsg);
        }
    },

    processDocument: async (id) => {
        set({ errors: null });
        try {
            const result = await documentApi.processDocument(id);
            // Refresh list and stats
            await get().fetchDocuments();
            await get().fetchDashboardStats();
            return result;
        } catch (err: any) {
            console.error("processDocument error:", err);
            const errMsg = err.response?.data?.detail || err.message || "Failed to start document processing";
            set({ errors: errMsg });
            throw new Error(errMsg);
        }
    },

    deleteDocument: async (id) => {
        set({ loading: true, errors: null });
        try {
            await documentApi.deleteDocument(id);
            // If the deleted document was selected, clear selected
            const selected = get().selectedDocument;
            if (selected && selected.id === id) {
                set({ selectedDocument: null });
            }
            set({ loading: false });
            // Refresh list and stats
            await get().fetchDocuments();
            await get().fetchDashboardStats();
        } catch (err: any) {
            console.error("deleteDocument error:", err);
            set({ 
                errors: err.response?.data?.detail || err.message || "Failed to delete document", 
                loading: false 
            });
        }
    }
}));
