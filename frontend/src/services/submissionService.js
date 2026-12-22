import api from "./api";

export const submissionService = {
  async listReadyApplications() {
    const response = await api.get("/submission/ready-applications");
    return response.data;
  },

  async getReadiness(applicationId) {
    const response = await api.get(`/submission/${applicationId}/readiness`);
    return response.data;
  },

  async getPortalInfo(applicationId) {
    const response = await api.get(`/submission/${applicationId}/portal`);
    return response.data;
  },

  async getSubmissionRecord(applicationId) {
    const response = await api.get(`/submission/${applicationId}/record`);
    return response.data;
  },

  async recordSubmission(applicationId, payload) {
    const formData = new FormData();
    formData.append("reference_number", payload.reference_number);
    formData.append("submission_date", payload.submission_date);
    formData.append("portal_name", payload.portal_name);
    if (payload.submission_notes) {
      formData.append("submission_notes", payload.submission_notes);
    }
    if (payload.acknowledgement_file) {
      formData.append("acknowledgement_file", payload.acknowledgement_file);
    }
    const response = await api.post(`/submission/${applicationId}/record`, formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return response.data;
  },

  async updateSubmissionRecord(applicationId, payload) {
    const formData = new FormData();
    formData.append("reference_number", payload.reference_number);
    formData.append("submission_date", payload.submission_date);
    formData.append("portal_name", payload.portal_name);
    if (payload.submission_notes) {
      formData.append("submission_notes", payload.submission_notes);
    }
    if (payload.acknowledgement_file) {
      formData.append("acknowledgement_file", payload.acknowledgement_file);
    }
    const response = await api.put(`/submission/${applicationId}/record`, formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return response.data;
  },
};
