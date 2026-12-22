import api from "./api";

export const documentService = {
  async uploadDocument(formData, onUploadProgress) {
    const response = await api.post("/documents/upload", formData, {
      headers: { "Content-Type": "multipart/form-data" },
      onUploadProgress,
    });
    return response.data;
  },

  async listMyDocuments(params = {}) {
    const response = await api.get("/documents/", { params });
    return response.data;
  },

  async getMyDocument(documentId) {
    const response = await api.get(`/documents/${documentId}`);
    return response.data;
  },

  async updateMyDocument(documentId, payloadOrFormData, isMultipart = false, onUploadProgress) {
    const config = isMultipart
      ? {
          headers: { "Content-Type": "multipart/form-data" },
          onUploadProgress,
        }
      : {};
    const response = await api.put(`/documents/${documentId}`, payloadOrFormData, config);
    return response.data;
  },

  async deleteMyDocument(documentId) {
    const response = await api.delete(`/documents/${documentId}`);
    return response.data;
  },

  async downloadMyDocumentBlob(documentId, inline = false) {
    const response = await api.get(`/documents/${documentId}/download`, {
      params: { inline },
      responseType: "blob",
    });
    return response.data;
  },

  async getSchemeDocuments(schemeId) {
    const response = await api.get(`/schemes/${schemeId}/documents`);
    return response.data;
  },

  async getSchemeChecklist(schemeId) {
    const response = await api.get(`/schemes/${schemeId}/documents/checklist`);
    return response.data;
  },

  async getSchemeCompletion(schemeId) {
    const response = await api.get(`/schemes/${schemeId}/documents/completion`);
    return response.data;
  },

  // Admin Verification Endpoints
  async listPendingDocuments() {
    const response = await api.get("/admin/documents/pending");
    return response.data;
  },

  async getAdminDocument(documentId) {
    const response = await api.get(`/admin/documents/${documentId}`);
    return response.data;
  },

  async previewAdminDocumentBlob(documentId) {
    const response = await api.get(`/admin/documents/${documentId}/download`, {
      responseType: "blob",
    });
    return response.data;
  },

  async approveDocument(documentId, reviewerNotes = "") {
    const response = await api.post(`/admin/documents/${documentId}/approve`, {
      reviewer_notes: reviewerNotes || null,
    });
    return response.data;
  },

  async rejectDocument(documentId, { rejection_reason, reviewer_notes = "", needs_replacement = false }) {
    const response = await api.post(`/admin/documents/${documentId}/reject`, {
      rejection_reason,
      reviewer_notes: reviewer_notes || null,
      needs_replacement,
    });
    return response.data;
  },

  async getDocumentHistory(documentId) {
    const response = await api.get(`/admin/documents/${documentId}/history`);
    return response.data;
  },
};
