import api from "./api";

export const notificationService = {
  async listNotifications(unreadOnly = false) {
    const response = await api.get("/notifications", {
      params: unreadOnly ? { unread_only: true } : {},
    });
    return response.data;
  },

  async getUnreadCount() {
    const response = await api.get("/notifications/unread-count");
    return response.data;
  },

  async markAsRead(notificationId) {
    const response = await api.put(`/notifications/${notificationId}/read`);
    return response.data;
  },

  async markAllRead() {
    const response = await api.put("/notifications/mark-all-read");
    return response.data;
  },
};
