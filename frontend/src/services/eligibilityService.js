import api from "./api";

export const eligibilityService = {
  async analyzeEligibility(schemeId) {
    const response = await api.post(`/eligibility/analyze/${schemeId}`, {}, { timeout: 50000 });
    return response.data;
  },

  async getAssessments() {
    const response = await api.get("/eligibility/assessments");
    return response.data;
  },

  async getAssessmentReport(assessmentId) {
    const response = await api.get(`/eligibility/assessments/${assessmentId}`);
    return response.data;
  },

  async getSchemeRequirements(schemeId) {
    const response = await api.get(`/eligibility/schemes/${schemeId}/requirements`);
    return response.data;
  },

  async refreshAssessment(assessmentId) {
    const response = await api.post(
      `/eligibility/assessments/${assessmentId}/refresh`,
      {},
      { timeout: 50000 }
    );
    return response.data;
  },
};
