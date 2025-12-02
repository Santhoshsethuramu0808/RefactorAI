import { useState, useEffect } from 'react';
import offlineStorage from '../utils/offlineStorage';

// Custom hook for offline functionality
export const useOffline = () => {
  const [isOnline, setIsOnline] = useState(navigator.onLine);
  const [hasOfflineData, setHasOfflineData] = useState(offlineStorage.hasOfflineData());

  useEffect(() => {
    const updateOnlineStatus = () => {
      const online = navigator.onLine;
      setIsOnline(online);
      
      // Update offline data status when coming back online
      if (online) {
        setHasOfflineData(offlineStorage.hasOfflineData());
      }
    };

    // Add event listeners
    window.addEventListener('online', updateOnlineStatus);
    window.addEventListener('offline', updateOnlineStatus);

    // Initial status
    setIsOnline(navigator.onLine);
    setHasOfflineData(offlineStorage.hasOfflineData());

    // Cleanup
    return () => {
      window.removeEventListener('online', updateOnlineStatus);
      window.removeEventListener('offline', updateOnlineStatus);
    };
  }, []);

  return {
    isOnline,
    hasOfflineData,
    // Methods from offlineStorage
    saveCodeSubmission: offlineStorage.saveCodeSubmission,
    getOfflineSubmissions: offlineStorage.getOfflineSubmissions,
    saveReviewResult: offlineStorage.saveReviewResult,
    getReviewResult: offlineStorage.getReviewResult,
    getOfflineReviews: offlineStorage.getOfflineReviews,
    clearSubmission: offlineStorage.clearSubmission,
    clearAll: offlineStorage.clearAll,
    getStorageInfo: offlineStorage.getStorageInfo,
    isOffline: !isOnline,
    status: isOnline ? 'online' : 'offline'
  };
};