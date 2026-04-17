import { useState } from 'react';
import { StudentLogin } from './components/student/StudentLogin';
import { StudentChat } from './components/student/StudentChat';
import { AdminLogin } from './components/admin/AdminLogin';
import { AdminDashboard } from './components/admin/AdminDashboard';

type View = 'student-login' | 'student-chat' | 'admin-login' | 'admin-dashboard';

function App() {
  const [currentView, setCurrentView] = useState<View>(() => {
    // Check local storage to persist auth state across manual page refreshes
    const token = localStorage.getItem('shala_token');
    const userStr = localStorage.getItem('shala_user');
    if (token && userStr) {
      try {
        const user = JSON.parse(userStr);
        if (user.role === 'admin') return 'admin-dashboard';
        if (user.role === 'student' && user.status === 'approved') return 'student-chat';
      } catch (err) {
        console.error('Failed to parse cached user data', err);
      }
    }
    return 'student-login';
  });

  const handleStudentLogin = () => {
    setCurrentView('student-chat');
  };

  const handleStudentLogout = () => {
    localStorage.removeItem('shala_token');
    localStorage.removeItem('shala_user');
    setCurrentView('student-login');
  };

  const handleAdminLogin = () => {
    setCurrentView('admin-dashboard');
  };

  const handleAdminLogout = () => {
    localStorage.removeItem('shala_token');
    localStorage.removeItem('shala_user');
    setCurrentView('admin-login');
  };

  return (
    <div className="min-h-screen">
      {currentView === 'student-login' && (
        <>
          <StudentLogin onLogin={handleStudentLogin} />
          <button
            onClick={() => setCurrentView('admin-login')}
            className="fixed bottom-4 left-4 px-4 py-2 bg-shala-primary-900 text-white text-sm rounded-lg hover:bg-shala-primary-800 transition-colors shadow-lg"
          >
            Admin Portal
          </button>
        </>
      )}

      {currentView === 'student-chat' && (
        <StudentChat onLogout={handleStudentLogout} />
      )}

      {currentView === 'admin-login' && (
        <>
          <AdminLogin onLogin={handleAdminLogin} />
          <button
            onClick={() => setCurrentView('student-login')}
            className="fixed bottom-4 left-4 px-4 py-2 bg-shala-primary-900 text-white text-sm rounded-lg hover:bg-shala-primary-800 transition-colors shadow-lg"
          >
            Student Portal
          </button>
        </>
      )}

      {currentView === 'admin-dashboard' && (
        <AdminDashboard onLogout={handleAdminLogout} />
      )}
    </div>
  );
}

export default App;
