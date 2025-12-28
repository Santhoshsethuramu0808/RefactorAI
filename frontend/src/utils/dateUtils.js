/**
 * Utility functions for date formatting in Indian Standard Time (IST)
 */

/**
 * Formats a date string to Indian Standard Time (IST) with specified options
 * @param {string|Date} dateString - The date to format
 * @param {Object} options - Formatting options (defaults to date and time format)
 * @returns {string} - Formatted date string in IST
 */
export const formatToIST = (dateString, options = {}) => {
  if (!dateString) return 'N/A';
  
  // Use default options if none provided
  const defaultOptions = {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'Asia/Kolkata' // IST timezone
  };
  
  const mergedOptions = { ...defaultOptions, ...options };
  
  try {
    const date = new Date(dateString);
    
    // Check if the date is valid
    if (isNaN(date.getTime())) {
      return dateString; // Return original string if invalid
    }
    
    // Format the date in IST
    return date.toLocaleString('en-IN', mergedOptions);
  } catch (error) {
    console.error('Error formatting date to IST:', error);
    return dateString; // Return original string on error
  }
};

/**
 * Formats a date to just the date part in IST
 * @param {string|Date} dateString - The date to format
 * @returns {string} - Formatted date string in IST (date only)
 */
export const formatDateOnlyToIST = (dateString) => {
  return formatToIST(dateString, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    timeZone: 'Asia/Kolkata'
  });
};

/**
 * Formats a date to just the time part in IST
 * @param {string|Date} dateString - The date to format
 * @returns {string} - Formatted time string in IST
 */
export const formatTimeOnlyToIST = (dateString) => {
  return formatToIST(dateString, {
    hour: '2-digit',
    minute: '2-digit',
    timeZone: 'Asia/Kolkata'
  });
};