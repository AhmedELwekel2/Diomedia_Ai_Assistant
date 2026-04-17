import { useState, useEffect } from 'react';
import { UserCheck, UserX, AlertCircle, Clock, Eye, Edit, TrendingDown, MessageSquare } from 'lucide-react';
import { Button } from '../shared/Button';
import { Card } from '../shared/Card';
import { Modal } from '../shared/Modal';
import { Input } from '../shared/Input';
import { API_BASE_URL } from '../../apiConfig';

interface PendingUser {
  id: number;
  email: string;
  full_name: string;
  role: string;
  status: string;
  created_at: string;
}

interface ActiveUser {
  id: number;
  name: string;
  email: string;
  status: string;
  tokensUsed: number;
  tokenLimit: number;
  weakestTopic: string;
  conversationCount: number;
  lastActivity: string;
  topicProgress: { topic: string; progress: number }[];
}

export function UserManagement() {
  const [pendingUsers, setPendingUsers] = useState<PendingUser[]>([]);
  const [activeUsers, setActiveUsers] = useState<ActiveUser[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');

  const [selectedUser, setSelectedUser] = useState<ActiveUser | null>(null);
  const [showEditModal, setShowEditModal] = useState(false);
  const [newTokenLimit, setNewTokenLimit] = useState<number>(25000);

  const fetchData = async () => {
    setIsLoading(true);
    try {
      const token = localStorage.getItem('shala_token');
      const headers = { 'Authorization': `Bearer ${token}` };

      const [pendingRes, activeRes] = await Promise.all([
        fetch(`${API_BASE_URL}/api/admin/users/pending`, { headers }),
        fetch(`${API_BASE_URL}/api/admin/users/all`, { headers })
      ]);

      if (!pendingRes.ok || !activeRes.ok) throw new Error('Failed to fetch data from API endpoints. Check backend.');

      setPendingUsers(await pendingRes.json());
      setActiveUsers(await activeRes.json());
    } catch (err: any) {
      setError(err.message);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  const handleUpdatePending = async (userId: number, status: 'approved' | 'rejected') => {
    try {
      const token = localStorage.getItem('shala_token');
      await fetch(`${API_BASE_URL}/api/admin/users/${userId}/status`, {
        method: 'POST',
        headers: { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({ status })
      });
      fetchData();
    } catch (err: any) {
      alert(err.message);
    }
  };

  const handleToggleStatus = async (userId: number) => {
    try {
      const token = localStorage.getItem('shala_token');
      await fetch(`${API_BASE_URL}/api/admin/users/${userId}/toggle_status`, {
        method: 'PUT',
        headers: { 'Authorization': `Bearer ${token}` }
      });
      fetchData();
    } catch (err: any) {
      alert(err.message);
    }
  };

  const handleUpdateLimit = async () => {
    if (!selectedUser) return;
    try {
      const token = localStorage.getItem('shala_token');
      await fetch(`${API_BASE_URL}/api/admin/users/${selectedUser.id}/limit`, {
        method: 'PUT',
        headers: { 'Authorization': `Bearer ${token}`, 'Content-Type': 'application/json' },
        body: JSON.stringify({ tokenLimit: newTokenLimit })
      });
      setShowEditModal(false);
      setSelectedUser(null);
      fetchData();
    } catch (err: any) {
      alert(err.message);
    }
  };

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <h2 className="text-xl sm:text-2xl font-bold text-shala-primary-950">User Management</h2>
      </div>

      {error && (
        <div className="p-4 bg-red-50 text-red-600 rounded-xl flex items-center">
          <AlertCircle className="mr-2" size={20} />
          {error}
        </div>
      )}

      {/* Pending Approvals Section */}
      <div className="mb-8">
        <h3 className="text-lg font-semibold text-shala-primary-900 mb-4 flex items-center">
          <Clock className="mr-2" size={20} />
          Pending Approvals
        </h3>
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full text-left">
              <thead>
                <tr className="bg-shala-primary-900 text-white">
                  <th className="py-4 px-6 text-sm font-semibold">Name</th>
                  <th className="py-4 px-6 text-sm font-semibold">Email</th>
                  <th className="py-4 px-6 text-sm font-semibold">Registration Date</th>
                  <th className="py-4 px-6 text-sm font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {isLoading ? (
                  <tr><td colSpan={4} className="text-center py-8 text-gray-500">Loading...</td></tr>
                ) : pendingUsers.length === 0 ? (
                  <tr><td colSpan={4} className="text-center py-8 text-gray-500">No pending registrations.</td></tr>
                ) : (
                  pendingUsers.map((user) => (
                    <tr key={user.id} className="border-b border-gray-100 hover:bg-shala-primary-50 transition-colors">
                      <td className="py-4 px-6 text-sm font-medium text-shala-primary-950">{user.full_name}</td>
                      <td className="py-4 px-6 text-sm text-gray-600">{user.email}</td>
                      <td className="py-4 px-6 text-sm text-gray-500">{new Date(user.created_at).toLocaleDateString()}</td>
                      <td className="py-4 px-6 text-right">
                        <div className="flex justify-end space-x-2">
                          <Button variant="secondary" className="bg-green-100 text-green-700 hover:bg-green-200" onClick={() => handleUpdatePending(user.id, 'approved')}>
                            <UserCheck size={16} className="mr-1" /> Approve
                          </Button>
                          <Button variant="outline" className="text-red-600 hover:bg-red-50 hover:border-red-200" onClick={() => handleUpdatePending(user.id, 'rejected')}>
                            <UserX size={16} className="mr-1" /> Reject
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </Card>
      </div>

      {/* Active Users Section */}
      <div>
        <h3 className="text-lg font-semibold text-shala-primary-900 mb-4 flex items-center">
          <UserCheck className="mr-2" size={20} />
          Registered Learners
        </h3>
        <Card>
          <div className="overflow-x-auto">
            <table className="w-full text-left">
                <thead>
                  <tr className="bg-shala-primary-900 text-white">
                    <th className="py-4 px-6 text-sm font-semibold">Name</th>
                    <th className="py-4 px-6 text-sm font-semibold">Email</th>
                    <th className="py-4 px-6 text-sm font-semibold">Status</th>
                    <th className="py-4 px-6 text-sm font-semibold">Tokens Used</th>
                    <th className="py-4 px-6 text-sm font-semibold">Actions</th>
                  </tr>
                </thead>
              <tbody>
                {isLoading ? (
                  <tr><td colSpan={5} className="text-center py-8 text-gray-500">Loading...</td></tr>
                ) : activeUsers.length === 0 ? (
                  <tr><td colSpan={5} className="text-center py-8 text-gray-500">No active users.</td></tr>
                ) : (
                  activeUsers.map((user) => (
                    <tr key={user.id} className="border-b border-gray-100 hover:bg-shala-primary-50 transition-colors">
                      <td className="py-4 px-6 text-sm font-medium text-shala-primary-950">{user.name}</td>
                      <td className="py-4 px-6 text-sm text-gray-600">{user.email}</td>
                      <td className="py-4 px-6">
                        <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${user.status === 'Active' ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'}`}>
                          {user.status}
                        </span>
                      </td>
                      <td className="py-4 px-6 text-sm text-shala-primary-950">{user.tokensUsed.toLocaleString()} / {user.tokenLimit.toLocaleString()}</td>
                      <td className="py-4 px-6">
                        <div className="flex items-center space-x-2">
                          <button onClick={() => setSelectedUser(user)} className="p-2 hover:bg-shala-primary-100 rounded-lg transition-colors" title="View Details">
                            <Eye size={16} className="text-shala-primary-800" />
                          </button>
                          <button onClick={() => { setSelectedUser(user); setNewTokenLimit(user.tokenLimit); setShowEditModal(true); }} className="p-2 hover:bg-shala-primary-100 rounded-lg transition-colors" title="Edit Limit">
                            <Edit size={16} className="text-shala-primary-800" />
                          </button>
                          <button onClick={() => handleToggleStatus(user.id)} className="p-2 hover:bg-red-50 rounded-lg transition-colors" title="Toggle User Access">
                            <UserX size={16} className={user.status === 'Active' ? 'text-red-500' : 'text-green-500'} />
                          </button>
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </Card>
      </div>

      <Modal isOpen={selectedUser !== null && !showEditModal} onClose={() => setSelectedUser(null)} title={`User Details: ${selectedUser?.name}`} size="lg">
        {selectedUser && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 gap-4">
              <Card className="p-4">
                <div className="flex items-center space-x-3">
                  <div className="bg-shala-primary-900/10 p-3 rounded-lg"><MessageSquare className="text-shala-primary-800" size={20} /></div>
                  <div><p className="text-sm text-gray-500">Conversations</p><p className="text-2xl font-bold text-shala-primary-950">{selectedUser.conversationCount}</p></div>
                </div>
              </Card>
              <Card className="p-4">
                <div className="flex items-center space-x-3">
                  <div className="bg-green-50 p-3 rounded-lg"><Clock className="text-green-600" size={20} /></div>
                  <div><p className="text-sm text-gray-500">Last Activity</p><p className="text-sm font-medium text-shala-primary-950">{selectedUser.lastActivity}</p></div>
                </div>
              </Card>
            </div>

            <div>
              <h4 className="text-sm font-semibold text-shala-primary-950 mb-3 flex items-center">
                <TrendingDown className="mr-2 text-shala-secondary-500" size={16} /> Topic Mastery Breakdown
              </h4>
              <div className="space-y-3">
                {selectedUser.topicProgress.length === 0 ? (
                  <div className="text-sm text-gray-500 italic">No quizzes taken yet.</div>
                ) : (
                  selectedUser.topicProgress.map((item) => (
                    <div key={item.topic}>
                      <div className="flex justify-between text-sm mb-1"><span className="text-gray-700">{item.topic}</span><span className="font-medium text-shala-primary-950">{item.progress}%</span></div>
                      <div className="w-full bg-gray-100 rounded-full h-2">
                        <div className={`h-2 rounded-full transition-all ${item.progress >= 70 ? 'bg-green-500' : item.progress >= 50 ? 'bg-shala-secondary-500' : 'bg-red-500'}`} style={{ width: `${item.progress}%` }} />
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>

            <div>
              <h4 className="text-sm font-semibold text-shala-primary-950 mb-3">Token Usage</h4>
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-gray-500">Used</span>
                  <span className="font-medium text-shala-primary-950">{selectedUser.tokensUsed.toLocaleString()} / {selectedUser.tokenLimit.toLocaleString()}</span>
                </div>
                <div className="w-full bg-gray-100 rounded-full h-3">
                  <div className="bg-shala-primary-800 h-3 rounded-full transition-all" style={{ width: `${Math.min((selectedUser.tokensUsed / selectedUser.tokenLimit) * 100, 100)}%` }} />
                </div>
              </div>
            </div>
          </div>
        )}
      </Modal>

      <Modal isOpen={showEditModal} onClose={() => { setShowEditModal(false); setSelectedUser(null); }} title="Edit Token Limit">
        <div className="space-y-4">
          <Input label="User" value={selectedUser?.name || ''} disabled />
          <Input label="New Token Limit" type="number" value={newTokenLimit} onChange={(e) => setNewTokenLimit(parseInt(e.target.value) || 0)} />
          <div className="flex justify-end space-x-3">
            <Button variant="outline" onClick={() => { setShowEditModal(false); setSelectedUser(null); }}>Cancel</Button>
            <Button onClick={handleUpdateLimit}>Save Changes</Button>
          </div>
        </div>
      </Modal>

    </div>
  );
}
