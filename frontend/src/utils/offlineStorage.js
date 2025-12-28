// Offline storage utility for the AI Code Reviewer
// Handles caching of code submissions and reviews when offline

class OfflineStorage {
  constructor() {
    this.prefix = 'ai_code_reviewer_';
  }

  // Store code submission data
  saveCodeSubmission(data) {
    try {
      const key = `${this.prefix}submission_${Date.now()}`;
      const submission = {
        id: key,
        title: data.title,
        code: data.code,
        language: data.language,
        reviewType: data.reviewType,
        createdAt: new Date().toISOString(),
        status: 'offline',
        ...data
      };

      // Store in localStorage
      localStorage.setItem(key, JSON.stringify(submission));
      return submission;
    } catch (error) {
      console.error('Error saving submission to offline storage:', error);
      return null;
    }
  }

  // Get all offline submissions
  getOfflineSubmissions() {
    try {
      const submissions = [];
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key && key.startsWith(this.prefix + 'submission_')) {
          const submission = JSON.parse(localStorage.getItem(key));
          submissions.push(submission);
        }
      }
      return submissions;
    } catch (error) {
      console.error('Error retrieving offline submissions:', error);
      return [];
    }
  }

  // Save review result
  saveReviewResult(submissionId, reviewData) {
    try {
      const key = `${this.prefix}review_${submissionId}`;
      const review = {
        id: key,
        submissionId,
        ...reviewData,
        createdAt: new Date().toISOString()
      };

      localStorage.setItem(key, JSON.stringify(review));
      return review;
    } catch (error) {
      console.error('Error saving review to offline storage:', error);
      return null;
    }
  }

  // Get review result
  getReviewResult(submissionId) {
    try {
      const key = `${this.prefix}review_${submissionId}`;
      const review = localStorage.getItem(key);
      return review ? JSON.parse(review) : null;
    } catch (error) {
      console.error('Error retrieving review from offline storage:', error);
      return null;
    }
  }

  // Check if device is online
  isOnline() {
    return navigator.onLine;
  }

  // Get all offline reviews
  getOfflineReviews() {
    try {
      const reviews = [];
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key && key.startsWith(this.prefix + 'review_')) {
          const review = JSON.parse(localStorage.getItem(key));
          reviews.push(review);
        }
      }
      return reviews;
    } catch (error) {
      console.error('Error retrieving offline reviews:', error);
      return [];
    }
  }

  // Clear offline data for specific submission
  clearSubmission(id) {
    try {
      // Remove submission
      localStorage.removeItem(`${this.prefix}submission_${id}`);
      // Remove associated review
      localStorage.removeItem(`${this.prefix}review_${id}`);
    } catch (error) {
      console.error('Error clearing offline submission:', error);
    }
  }

  // Clear all offline data
  clearAll() {
    try {
      for (let i = localStorage.length - 1; i >= 0; i--) {
        const key = localStorage.key(i);
        if (key && key.startsWith(this.prefix)) {
          localStorage.removeItem(key);
        }
      }
    } catch (error) {
      console.error('Error clearing offline storage:', error);
    }
  }

  // Check if there's offline data to sync
  hasOfflineData() {
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key && key.startsWith(this.prefix)) {
          return true;
        }
      }
      return false;
    } catch (error) {
      console.error('Error checking for offline data:', error);
      return false;
    }
  }

  // Get storage usage info
  getStorageInfo() {
    try {
      const offlineData = [];
      let totalSize = 0;

      for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        if (key && key.startsWith(this.prefix)) {
          const data = localStorage.getItem(key);
          totalSize += data.length;
          const parsed = JSON.parse(data);
          offlineData.push({
            key,
            type: key.includes('submission') ? 'submission' : 'review',
            createdAt: parsed.createdAt || 'unknown',
            size: data.length
          });
        }
      }

      return {
        totalItems: offlineData.length,
        totalSize: totalSize,
        approximateSizeMB: (totalSize / (1024 * 1024)).toFixed(2),
        items: offlineData
      };
    } catch (error) {
      console.error('Error getting storage info:', error);
      return { totalItems: 0, totalSize: 0, approximateSizeMB: '0.00', items: [] };
    }
  }
}

// Create singleton instance
const offlineStorage = new OfflineStorage();

export default offlineStorage;