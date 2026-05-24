import { useState, useEffect } from 'react';

export function useBlockchainStats() {
  const [stats, setStats] = useState(null);

  useEffect(() => {
    const fetchStats = async () => {
      try {
        const response = await fetch("http://localhost:8000/api/v1/stats");
        if (response.ok) {
          const data = await response.json();
          setStats(data);
        }
      } catch (err) {
        // Silent catch for polling
      }
    };
    
    fetchStats();
    const intervalId = setInterval(fetchStats, 2000);
    return () => clearInterval(intervalId);
  }, []);

  return stats;
}
