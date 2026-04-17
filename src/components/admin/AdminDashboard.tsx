import { useState } from 'react';
import { LogOut, Shield } from 'lucide-react';
import { Button } from '../shared/Button';
import { DashboardTab } from './DashboardTab';
import { UserManagement } from './UserManagement';
import { Reports } from './Reports';
import { AdminExams } from './AdminExams';

interface AdminDashboardProps {
  onLogout: () => void;
}

type Tab = 'dashboard' | 'users' | 'reports' | 'exams';

export function AdminDashboard({ onLogout }: AdminDashboardProps) {
  const [activeTab, setActiveTab] = useState<Tab>('dashboard');

  const tabs = [
    { id: 'dashboard' as Tab, label: 'Dashboard' },
    { id: 'users' as Tab, label: 'Users' },
    { id: 'reports' as Tab, label: 'Reports' },
    { id: 'exams' as Tab, label: 'Exams' },
  ];

  return (
    <div className="min-h-screen bg-slate-50">
      {/* Header */}
      <div className="bg-shala-primary-950">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 py-3 sm:py-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <div className="w-9 h-9 sm:w-10 sm:h-10 bg-shala-secondary-500 rounded-lg flex items-center justify-center">
                <Shield className="text-shala-primary-950" size={18} />
              </div>
              <div>
                <h1 className="text-base sm:text-xl font-bold text-white">Admin Portal</h1>
                <p className="text-[10px] sm:text-xs text-white/50 hidden sm:block">AI Learning Assistant Platform</p>
              </div>
            </div>
            <Button variant="outline" size="sm" className="border-white/20 text-white hover:bg-white/10 hover:text-white" onClick={onLogout}>
              <LogOut size={16} className="sm:mr-2" />
              <span className="hidden sm:inline">Logout</span>
            </Button>
          </div>
        </div>
      </div>

      {/* Tab Bar */}
      <div className="bg-shala-primary-900">
        <div className="max-w-7xl mx-auto px-4 sm:px-6">
          <div className="flex space-x-4 sm:space-x-8 overflow-x-auto">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`py-3 sm:py-4 px-1 border-b-2 font-medium text-sm transition-all whitespace-nowrap ${activeTab === tab.id
                  ? 'border-shala-secondary-500 text-shala-secondary-400'
                  : 'border-transparent text-white/50 hover:text-white/80 hover:border-white/30'
                  }`}
              >
                {tab.label}
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* Content */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-4 sm:py-8">
        {activeTab === 'dashboard' && <DashboardTab />}
        {activeTab === 'users' && <UserManagement />}
        {activeTab === 'reports' && <Reports />}
        {activeTab === 'exams' && <AdminExams />}
      </div>
    </div>
  );
}
