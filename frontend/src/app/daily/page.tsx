'use client';

import { useEffect } from 'react';
import { useRouter } from 'next/navigation';
import dayjs from 'dayjs';

export default function DailyDashboardRedirect() {
  const router = useRouter();

  useEffect(() => {
    // Redirect to today's date in the new URL structure
    const today = dayjs();
    const year = today.format('YYYY');
    const month = today.format('MM');
    const day = today.format('DD');
    
    router.replace(`/daily/${year}/${month}/${day}`);
  }, [router]);

  return null; // This component just redirects, no UI needed
}