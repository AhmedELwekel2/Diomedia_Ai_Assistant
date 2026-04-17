import { useState, useEffect } from 'react';
import { Download, Calendar, Zap, DollarSign, TrendingUp, Target, Users, AlertCircle } from 'lucide-react';
import { Button } from '../shared/Button';
import { Card } from '../shared/Card';
import { API_BASE_URL } from '../../apiConfig';

export function Reports() {
  const [data, setData] = useState<any>({
    metrics: {
      avgResponseTime: "0.0s",
      totalCost: "$0.00",
      masteryImprovement: "+0%",
      engagementRate: "0%",
      riskScore: "100/100",
      atRiskStudents: 0
    },
    responseTimeData: [],
    tokenCostTrend: [],
    engagementTrend: []
  });
  const [isLoading, setIsLoading] = useState(true);

  useEffect(() => {
    const fetchReportsData = async () => {
      try {
        const token = localStorage.getItem('shala_token');
        const response = await fetch(`${API_BASE_URL}/api/admin/reports`, {
          headers: {
            'Authorization': `Bearer ${token}`
          }
        });
        if (response.ok) {
          const fetchedData = await response.json();
          setData(fetchedData);
        }
      } catch (err) {
        console.error('Failed to fetch admin reports', err);
      } finally {
        setIsLoading(false);
      }
    };
    fetchReportsData();
  }, []);

  const { metrics, responseTimeData, tokenCostTrend } = data;

  if (isLoading) {
    return <div className="p-8 text-center text-gray-500">Loading Reports Data...</div>;
  }

  const maxResponseTime = responseTimeData.length > 0 ? Math.max(...responseTimeData.map((d: any) => d.avgTime)) : 1;
  const maxCost = tokenCostTrend.length > 0 ? Math.max(...tokenCostTrend.map((d: any) => d.cost)) : 1;

  return (
    <div className="space-y-8 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className="text-xl sm:text-2xl font-bold text-shala-primary-950">Comprehensive Analytics</h2>
          <p className="text-xs sm:text-sm text-gray-500 mt-1">Platform performance and learning effectiveness insights</p>
        </div>
        <div className="flex items-center space-x-3 flex-shrink-0">
          <div className="hidden sm:flex items-center space-x-2 px-4 py-2 bg-white border border-gray-200 rounded-lg shadow-sm">
            <Calendar size={16} className="text-shala-primary-800" />
            <span className="text-sm text-shala-primary-800">Last 30 Days</span>
          </div>
          <Button>
            <Download size={16} className="sm:mr-2" />
            <span className="hidden sm:inline">Export Report</span>
          </Button>
        </div>
      </div>

      <div>
        <h3 className="text-lg font-semibold text-shala-primary-950 mb-4">Platform Performance</h3>
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <Card className="p-6">
            <div className="flex items-center justify-between mb-4">
              <h4 className="font-semibold text-shala-primary-950">Average Response Time</h4>
              <div className="bg-green-50 p-2 rounded-lg">
                <Zap className="text-green-600" size={20} />
              </div>
            </div>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-3xl font-bold text-shala-primary-950">{metrics?.avgResponseTime}</span>
                <span className="text-sm text-green-600 font-medium">Auto-measured</span>
              </div>
              <div className="h-40 flex items-end justify-between space-x-3">
                {responseTimeData.map((data: any) => {
                  const height = (data.avgTime / maxResponseTime) * 100;
                  return (
                    <div key={data.hour} className="flex-1 flex flex-col items-center">
                      <div
                        className="w-full bg-green-500 rounded-t-lg hover:bg-green-600 transition-all"
                        style={{ height: `${height}%` }}
                      />
                      <span className="text-xs text-gray-500 mt-2">{data.hour}</span>
                    </div>
                  );
                })}
              </div>
            </div>
          </Card>

          <Card className="p-6">
            <div className="flex items-center justify-between mb-4">
              <h4 className="font-semibold text-shala-primary-950">Token Cost Analysis</h4>
              <div className="bg-shala-primary-900/10 p-2 rounded-lg">
                <DollarSign className="text-shala-primary-800" size={20} />
              </div>
            </div>
            <div className="space-y-4">
              <div className="flex items-center justify-between">
                <span className="text-3xl font-bold text-shala-primary-950">{metrics?.totalCost}</span>
                <span className="text-sm text-shala-primary-800 font-medium">This month</span>
              </div>
              <div className="h-40 flex items-end justify-between space-x-2">
                {tokenCostTrend.map((data: any) => {
                  const height = (data.cost / maxCost) * 100;
                  return (
                    <div key={data.month} className="flex-1 flex flex-col items-center">
                      <div
                        className="w-full bg-shala-primary-800 rounded-t-lg hover:bg-shala-primary-700 transition-all"
                        style={{ height: `${height}%` }}
                      />
                      <span className="text-xs text-gray-500 mt-2">{data.month}</span>
                      <span className="text-xs font-medium text-shala-primary-950">${data.cost}</span>
                    </div>
                  );
                })}
              </div>
            </div>
          </Card>
        </div>
      </div>

      <div>
        <h3 className="text-lg font-semibold text-shala-primary-950 mb-4">Learning Effectiveness</h3>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <Card className="p-6">
            <div className="flex items-center space-x-3 mb-4">
              <div className="bg-purple-50 p-3 rounded-lg">
                <Target className="text-purple-600" size={24} />
              </div>
              <div>
                <p className="text-sm text-gray-500">Avg Mastery Improvement</p>
                <p className="text-2xl font-bold text-shala-primary-950">{metrics?.masteryImprovement}</p>
              </div>
            </div>
            <p className="text-xs text-gray-500">Per topic over 4 weeks</p>
            <div className="mt-3 pt-3 border-t border-gray-100">
              <div className="flex items-center text-green-600 text-sm">
                <TrendingUp size={16} className="mr-1" />
                <span className="font-medium">Calculated from AI Quizzes</span>
              </div>
            </div>
          </Card>

          <Card className="p-6">
            <div className="flex items-center space-x-3 mb-4">
              <div className="bg-shala-secondary-500/10 p-3 rounded-lg">
                <Users className="text-shala-secondary-600" size={24} />
              </div>
              <div>
                <p className="text-sm text-gray-500">Engagement Rate</p>
                <p className="text-2xl font-bold text-shala-primary-950">{metrics?.engagementRate}</p>
              </div>
            </div>
            <p className="text-xs text-gray-500">Students active weekly</p>
            <div className="mt-3 pt-3 border-t border-gray-100">
              <div className="flex items-center text-green-600 text-sm">
                <TrendingUp size={16} className="mr-1" />
                <span className="font-medium">Active Students vs Total</span>
              </div>
            </div>
          </Card>

          <Card className="p-6">
            <div className="flex items-center space-x-3 mb-4">
              <div className="bg-red-50 p-3 rounded-lg">
                <AlertCircle className="text-red-600" size={24} />
              </div>
              <div>
                <p className="text-sm text-gray-500">Risk Detection Score</p>
                <p className="text-2xl font-bold text-shala-primary-950">{metrics?.riskScore}</p>
              </div>
            </div>
            <p className="text-xs text-gray-500">Early intervention accuracy</p>
            <div className="mt-3 pt-3 border-t border-gray-100">
              <div className="flex items-center text-gray-600 text-sm">
                <span className="font-medium">{metrics?.atRiskStudents} students flagged</span>
              </div>
            </div>
          </Card>
        </div>
      </div>


      <Card className="p-6 bg-shala-primary-gradient text-white border-0">
        <div className="flex items-start space-x-4">
          <div className="bg-shala-secondary-500 p-3 rounded-lg">
            <Zap className="text-shala-primary-950" size={24} />
          </div>
          <div>
            <h4 className="font-semibold text-white mb-2">AI Performance Summary</h4>
            <p className="text-sm text-white/70 mb-3">
              The platform has demonstrated strong learning effectiveness with an {metrics?.masteryImprovement} average improvement in topic mastery.
              Response times remain consistently fast at {metrics?.avgResponseTime} average, and engagement rates continue to grow steadily.
              Early intervention systems have successfully identified {metrics?.atRiskStudents} at-risk students for additional support.
            </p>
            <div className="flex flex-wrap gap-2">
              <div className="px-3 py-1 bg-white/10 rounded-full text-xs font-medium text-shala-secondary-400 border border-shala-secondary-500/20">
                AI Adaptive Engine
              </div>
              <div className="px-3 py-1 bg-white/10 rounded-full text-xs font-medium text-shala-secondary-400 border border-shala-secondary-500/20">
                Instructor Identity Preserved
              </div>
              <div className="px-3 py-1 bg-white/10 rounded-full text-xs font-medium text-shala-secondary-400 border border-shala-secondary-500/20">
                Human-Supervised Learning
              </div>
            </div>
          </div>
        </div>
      </Card>
    </div>
  );
}
