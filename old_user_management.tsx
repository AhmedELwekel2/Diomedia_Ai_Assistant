import { useState } from 'react';
import { Eye, Edit, UserX, UserPlus, TrendingDown, MessageSquare, Clock } from 'lucide-react';
import { Button } from '../shared/Button';
import { Card } from '../shared/Card';
import { Modal } from '../shared/Modal';
import { Input } from '../shared/Input';
import { mockAdminData } from '../../data/mockData';

export function UserManagement() {
  const [selectedUser, setSelectedUser] = useState<typeof mockAdminData.users[0] | null>(null);
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [showEditModal, setShowEditModal] = useState(false);

  return (
    <div className="space-y-6 animate-fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <h2 className="text-xl sm:text-2xl font-bold text-navy-950">User Management</h2>
        <Button onClick={() => setShowCreateModal(true)}>
          <UserPlus size={16} className="sm:mr-2" />
          <span className="hidden sm:inline">Create New User</span>
          <span className="sm:hidden">Add User</span>
        </Button>
      </div>

      <Card>
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead>
              <tr className="bg-navy-900">
                <th className="text-left py-4 px-6 text-sm font-semibold text-white">Name</th>
                <th className="text-left py-4 px-6 text-sm font-semibold text-white">Email</th>
                <th className="text-left py-4 px-6 text-sm font-semibold text-white">Status</th>
                <th className="text-left py-4 px-6 text-sm font-semibold text-white">Tokens Used</th>
                <th className="text-left py-4 px-6 text-sm font-semibold text-white">Token Limit</th>
                <th className="text-left py-4 px-6 text-sm font-semibold text-white">Weakest Topic</th>
                <th className="text-left py-4 px-6 text-sm font-semibold text-white">Actions</th>
              </tr>
            </thead>
            <tbody>
              {mockAdminData.users.map((user) => (
                <tr key={user.id} className="border-b border-gray-100 hover:bg-navy-50 transition-colors">
                  <td className="py-4 px-6 text-sm font-medium text-navy-950">{user.name}</td>
                  <td className="py-4 px-6 text-sm text-gray-600">{user.email}</td>
                  <td className="py-4 px-6">
                    <span
                      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${user.status === 'Active'
                        ? 'bg-green-100 text-green-800'
                        : 'bg-gold-500/10 text-gold-700'
                        }`}
                    >
                      {user.status}
                    </span>
                  </td>
                  <td className="py-4 px-6 text-sm text-navy-950">{user.tokensUsed.toLocaleString()}</td>
                  <td className="py-4 px-6 text-sm text-navy-950">{user.tokenLimit.toLocaleString()}</td>
                  <td className="py-4 px-6 text-sm text-navy-950">{user.weakestTopic}</td>
                  <td className="py-4 px-6">
                    <div className="flex items-center space-x-2">
                      <button
                        onClick={() => setSelectedUser(user)}
                        className="p-2 hover:bg-navy-100 rounded-lg transition-colors"
                        title="View Details"
                      >
                        <Eye size={16} className="text-navy-800" />
                      </button>
                      <button
                        onClick={() => {
                          setSelectedUser(user);
                          setShowEditModal(true);
                        }}
                        className="p-2 hover:bg-navy-100 rounded-lg transition-colors"
                        title="Edit Limit"
                      >
                        <Edit size={16} className="text-navy-800" />
                      </button>
                      <button
                        className="p-2 hover:bg-red-50 rounded-lg transition-colors"
                        title="Disable User"
                      >
                        <UserX size={16} className="text-red-500" />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Modal
        isOpen={selectedUser !== null && !showEditModal}
        onClose={() => setSelectedUser(null)}
        title={`User Details: ${selectedUser?.name}`}
        size="lg"
      >
        {selectedUser && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 gap-4">
              <Card className="p-4">
                <div className="flex items-center space-x-3">
                  <div className="bg-navy-900/10 p-3 rounded-lg">
                    <MessageSquare className="text-navy-800" size={20} />
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">Conversations</p>
                    <p className="text-2xl font-bold text-navy-950">{selectedUser.conversationCount}</p>
                  </div>
                </div>
              </Card>
              <Card className="p-4">
                <div className="flex items-center space-x-3">
                  <div className="bg-green-50 p-3 rounded-lg">
                    <Clock className="text-green-600" size={20} />
                  </div>
                  <div>
                    <p className="text-sm text-gray-500">Last Activity</p>
                    <p className="text-sm font-medium text-navy-950">{selectedUser.lastActivity}</p>
                  </div>
                </div>
              </Card>
            </div>

            <div>
              <h4 className="text-sm font-semibold text-navy-950 mb-3 flex items-center">
                <TrendingDown className="mr-2 text-gold-500" size={16} />
                Topic Mastery Breakdown
              </h4>
              <div className="space-y-3">
                {selectedUser.topicProgress.map((item) => (
                  <div key={item.topic}>
                    <div className="flex justify-between text-sm mb-1">
                      <span className="text-gray-700">{item.topic}</span>
                      <span className="font-medium text-navy-950">{item.progress}%</span>
                    </div>
                    <div className="w-full bg-gray-100 rounded-full h-2">
                      <div
                        className={`h-2 rounded-full transition-all ${item.progress >= 70 ? 'bg-green-500' : item.progress >= 50 ? 'bg-gold-500' : 'bg-red-500'
                          }`}
                        style={{ width: `${item.progress}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div>
              <h4 className="text-sm font-semibold text-navy-950 mb-3">Token Usage</h4>
              <div className="space-y-2">
                <div className="flex justify-between text-sm">
                  <span className="text-gray-500">Used</span>
                  <span className="font-medium text-navy-950">
                    {selectedUser.tokensUsed.toLocaleString()} / {selectedUser.tokenLimit.toLocaleString()}
                  </span>
                </div>
                <div className="w-full bg-gray-100 rounded-full h-3">
                  <div
                    className="bg-navy-800 h-3 rounded-full transition-all"
                    style={{ width: `${(selectedUser.tokensUsed / selectedUser.tokenLimit) * 100}%` }}
                  />
                </div>
              </div>
            </div>
          </div>
        )}
      </Modal>

      <Modal
        isOpen={showEditModal}
        onClose={() => {
          setShowEditModal(false);
          setSelectedUser(null);
        }}
        title="Edit Token Limit"
      >
        <div className="space-y-4">
          <Input
            label="User"
            value={selectedUser?.name || ''}
            disabled
          />
          <Input
            label="New Token Limit"
            type="number"
            placeholder="25000"
            defaultValue={selectedUser?.tokenLimit}
          />
          <div className="flex justify-end space-x-3">
            <Button variant="outline" onClick={() => {
              setShowEditModal(false);
              setSelectedUser(null);
            }}>
              Cancel
            </Button>
            <Button onClick={() => {
              setShowEditModal(false);
              setSelectedUser(null);
            }}>
              Save Changes
            </Button>
          </div>
        </div>
      </Modal>

      <Modal
        isOpen={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        title="Create New User"
      >
        <div className="space-y-4">
          <Input
            label="Full Name"
            placeholder="John Doe"
          />
          <Input
            label="Email"
            type="email"
            placeholder="john.doe@student.edu"
          />
          <Input
            label="Password"
            type="password"
            placeholder="Generate secure password"
          />
          <Input
            label="Token Limit"
            type="number"
            placeholder="25000"
            defaultValue="25000"
          />
          <div className="flex justify-end space-x-3">
            <Button variant="outline" onClick={() => setShowCreateModal(false)}>
              Cancel
            </Button>
            <Button onClick={() => setShowCreateModal(false)}>
              Create User
            </Button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
