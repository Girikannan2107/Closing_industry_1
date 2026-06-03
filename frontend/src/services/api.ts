import axios from 'axios';

const API_BASE_URL = 'http://localhost:8000/api/v1';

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

export const documentApi = {
    // 1. Upload a document (pre-registers record and stores on disk)
    uploadDocument: async (file: File) => {
        const formData = new FormData();
        formData.append('file', file);
        
        const response = await axios.post(`${API_BASE_URL}/documents/upload`, formData, {
            headers: { 'Content-Type': 'multipart/form-data' }
        });
        return response.data; // { status: 'success', document_id: '...', filename: '...' }
    },

    // 2. Trigger background Celery processing
    processDocument: async (documentId: string) => {
        const response = await axios.post(`${API_BASE_URL}/documents/${documentId}/process`);
        return response.data; // { status: 'success', task_id: '...' }
    },

    // 3. Poll document processing status
    pollStatus: async (documentId: string) => {
        const response = await axios.get(`${API_BASE_URL}/documents/${documentId}/status`);
        return response.data; // { document_id, task_id, status, progress, stages_telemetry, error }
    },

    // 4. Retrieve single document details
    getDocument: async (documentId: string) => {
        const response = await axios.get(`${API_BASE_URL}/documents/${documentId}`);
        return response.data;
    },

    // 5. Retrieve list of documents with optional search parameters
    getDocuments: async (params?: DocumentQueryParams) => {
        const response = await axios.get(`${API_BASE_URL}/documents`, { params });
        return response.data;
    },

    // 6. Get aggregate dashboard stats
    getDashboardStats: async () => {
        const response = await axios.get(`${API_BASE_URL}/dashboard/stats`);
        return response.data; // { total_documents, processed_today, average_accuracy, failed_documents }
    },

    // 7. Delete a document record and file
    deleteDocument: async (documentId: string) => {
        const response = await axios.delete(`${API_BASE_URL}/documents/${documentId}`);
        return response.data;
    },

    // 8. Export all documents data in Excel format
    exportDocuments: async () => {
        const response = await axios.get(`${API_BASE_URL}/documents/export`, {
            responseType: 'blob'
        });
        return response.data;
    }
};
