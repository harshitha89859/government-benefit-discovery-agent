import api from "./api";

export const applicationService = {
  async listSchemeForms() {
    const response = await api.get("/applications/forms");
    return response.data;
  },

  async getSchemeForm(schemeId) {
    const response = await api.get(`/applications/schemes/${schemeId}/form`);
    return response.data;
  },

  async startForScheme(schemeId, reuseExistingDraft = true) {
    const response = await api.post(`/applications/schemes/${schemeId}/start`, {
      reuse_existing_draft: reuseExistingDraft,
    });
    return response.data;
  },

  async listMyApplications() {
    const response = await api.get("/applications/");
    return response.data;
  },

  async getApplication(applicationId) {
    const response = await api.get(`/applications/${applicationId}`);
    return response.data;
  },

  async refreshAutofill(applicationId) {
    const response = await api.post(`/applications/${applicationId}/autofill`);
    return response.data;
  },

  async saveDraft(applicationId, fieldValues, saveAsStatus = null) {
    const payload = { field_values: fieldValues };
    if (saveAsStatus) {
      payload.save_as_status = saveAsStatus;
    }
    const response = await api.put(`/applications/${applicationId}/draft`, payload);
    return response.data;
  },

  async getPreview(applicationId) {
    const response = await api.get(`/applications/${applicationId}/preview`);
    return response.data;
  },

  async confirmApplication(applicationId, { fieldValues = null, acknowledgeResponsibility = true } = {}) {
    const response = await api.post(`/applications/${applicationId}/confirm`, {
      field_values: fieldValues,
      acknowledge_responsibility: acknowledgeResponsibility,
    });
    return response.data;
  },

  async deleteApplication(applicationId) {
    const response = await api.delete(`/applications/${applicationId}`);
    return response.data;
  },
};
