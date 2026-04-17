import { useState, useEffect } from 'react';
import { LineChart } from '../shared/LineChart';
import { Users, Activity, MessageSquare, TrendingUp } from 'lucide-react';
import { KPICard } from '../shared/KPICard';
import { Card } from '../shared/Card';
import { API_BASE_URL } from '../../apiConfig';

export function DashboardTab() {
  const [data, setData] = useState<any>({
    kpis: {
      totalUsers: 0,
      activeUsers: 0,
      totalAIResponses: 0,
      avgTokensPerUser: 0,
    },
    dailyActiveUsers: [],
    mostAskedQuestions: [],
  });

  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchDashboardData = async () => {
      try {
        const token = localStorage.getItem('shala_token');
        const response = await fetch(`${API_BASE_URL}/api/admin/dashboard`, {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        });
        if (response.ok) {
          const fetchedData = await response.json();
          setData(fetchedData);
        }
      } catch (err) {
        console.error('Failed to fetch admin dashboard summary', err);
      } finally {
        setIsLoading(false);
      }
    };
    fetchDashboardData();
  }, []);

  const { kpis, dailyActiveUsers, mostAskedQuestions } = data;

  if (isLoading) {
    return <div className="p-8 text-center text-gray-500">Loading Dashboard Data...</div>;
  }
  return (
    <div className="space-y-8 animate-fade-in">
      <div>
        <h2 className="text-2xl font-bold text-shala-primary-950 mb-6">Platform Overview</h2>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          <KPICard
            title="Total Users"
            value={kpis.totalUsers}
            icon={Users}
          />
          <KPICard
            title="Active Users"
            value={kpis.activeUsers}
            icon={Activity}
          />
          <KPICard
            title="Total AI Responses"
            value={kpis.totalAIResponses.toLocaleString()}
            icon={MessageSquare}
          />
          <KPICard
            title="Avg Tokens Per User"
            value={kpis.avgTokensPerUser.toLocaleString()}
            icon={TrendingUp}
          />
        </div >
      </div >

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card className="p-6">
          <h3 className="text-lg font-semibold text-shala-primary-950 mb-4">Daily Active Users</h3>
          <div className="h-64">
            <LineChart data={dailyActiveUsers} color="#1e293b" />
          </div>
        </Card>

        <Card className="p-6">
          <h3 className="text-lg font-semibold text-shala-primary-950 mb-4">Most Asked Questions</h3>
          <div className="space-y-3">
            {mostAskedQuestions.map((item: any, index: any) => (
              <div key={index} className="flex items-start space-x-3 p-3 bg-slate-50 rounded-lg">
                <div className="flex-shrink-0 w-6 h-6 bg-shala-primary-800 text-white rounded-full flex items-center justify-center text-xs font-bold">
                  {index + 1}
                </div>
                <div className="flex-1">
                  <p className="text-sm text-shala-primary-900">{item.question}</p>
                  <p className="text-xs text-gray-500 mt-1">{item.count} times</p>
                </div>
              </div>
            ))}
          </div>
        </Card>
      </div>
    </div >
  );
}
