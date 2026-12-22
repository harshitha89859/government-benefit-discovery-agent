import api from "./api";

export const userService = {
  async getProfile() {
    const response = await api.get("/users/me");
    return response.data;
  },

  async updateBasicProfile(payload) {
    const response = await api.put("/users/me", payload);
    return response.data;
  },
};
