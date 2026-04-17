import { useState } from 'react';
import { Shield, Settings, Users, BarChart3 } from 'lucide-react';
import { Input } from '../shared/Input';
import { Button } from '../shared/Button';
import { API_BASE_URL } from '../../apiConfig';

interface AdminLoginProps {
  onLogin: () => void;
}

export function AdminLogin({ onLogin }: AdminLoginProps) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    try {
      const formData = new URLSearchParams();
      formData.append('username', email);
      formData.append('password', password);

      const response = await fetch(`${API_BASE_URL}/api/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: formData.toString()
      });

      if (!response.ok) {
        throw new Error('Invalid email or password');
      }

      const data = await response.json();

      if (data.user.role !== 'admin') {
        setError('Access Denied. Administrator privileges required.');
        return;
      }

      localStorage.setItem('shala_token', data.access_token);
      localStorage.setItem('shala_user', JSON.stringify(data.user));

      onLogin();
    } catch (err: any) {
      setError(err.message || 'An error occurred during authentication');
      console.error(err);
    }
  };

  return (
    <div className="min-h-screen flex">
      {/* Left Panel - Primary gradient with geometric shapes */}
      <div className="hidden lg:flex lg:w-1/2 bg-shala-primary-gradient relative overflow-hidden items-center justify-center p-12">
        {/* Decorative diamond shapes */}
        <div className="diamond top-20 -left-8 animate-float" style={{ animationDelay: '0s' }} />
        <div className="diamond-filled bottom-32 right-16" />
        <div className="diamond-shala-secondary top-40 right-24 animate-float" style={{ animationDelay: '2s' }} />
        <div className="diamond bottom-20 left-24 w-40 h-40 animate-float" style={{ animationDelay: '1s' }} />
        <div className="diamond-filled top-16 left-1/3 w-12 h-12" />

        {/* Large decorative diamond */}
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[500px] h-[500px] border border-white/5 rotate-45" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[350px] h-[350px] border border-white/5 rotate-45" />

        <div className="relative z-10 text-white max-w-lg animate-fade-in">
          <div className="flex items-center space-x-3 mb-8">
            <div className="w-12 h-12 bg-shala-secondary-500 rounded-xl flex items-center justify-center">
              <Shield className="text-shala-primary-950" size={28} />
            </div>
            <span className="text-lg font-semibold text-shala-secondary-400">Administration</span>
          </div>

          <h1 className="text-5xl font-bold leading-tight mb-6">
            Platform
            <br />
            Management
          </h1>

          <p className="text-lg text-white/70 mb-10 leading-relaxed">
            Monitor student progress, manage user accounts, and access comprehensive analytics for AI-powered learning outcomes.
          </p>

          <div className="grid grid-cols-3 gap-6">
            <div className="glass-card p-4 text-center">
              <Users className="text-shala-secondary-400 mx-auto mb-2" size={24} />
              <p className="text-sm font-medium">User Mgmt</p>
              <p className="text-xs text-white/50 mt-1">Full Control</p>
            </div>
            <div className="glass-card p-4 text-center">
              <BarChart3 className="text-shala-secondary-400 mx-auto mb-2" size={24} />
              <p className="text-sm font-medium">Analytics</p>
              <p className="text-xs text-white/50 mt-1">Deep Insights</p>
            </div>
            <div className="glass-card p-4 text-center">
              <Settings className="text-shala-secondary-400 mx-auto mb-2" size={24} />
              <p className="text-sm font-medium">Controls</p>
              <p className="text-xs text-white/50 mt-1">Token Limits</p>
            </div>
          </div>
        </div>
      </div>

      {/* Right Panel - White with form */}
      <div className="w-full lg:w-1/2 flex items-center justify-center p-8 bg-slate-50">
        <div className="w-full max-w-md animate-slide-up">
          {/* Mobile logo */}
          <div className="lg:hidden text-center mb-8">
            <div className="inline-flex items-center justify-center w-16 h-16 bg-shala-primary-900 rounded-xl mb-4">
              <Shield className="text-shala-secondary-400" size={32} />
            </div>
            <h2 className="text-xl font-bold text-shala-primary-950">Admin Portal</h2>
          </div>

          <div className="bg-white rounded-2xl shadow-lg border border-gray-100 p-8">
            <div className="text-center mb-8">
              <div className="hidden lg:inline-flex items-center justify-center w-14 h-14 bg-shala-primary-900 rounded-xl mb-4">
                <Shield className="text-shala-secondary-400" size={28} />
              </div>
              <h1 className="text-2xl font-bold text-shala-primary-950 mb-2">
                Admin Portal
              </h1>
              <p className="text-sm text-gray-500">
                AI Learning Assistant Management
              </p>
            </div>

            <form onSubmit={handleSubmit} className="space-y-5">
              {error && (
                <div className="p-3 bg-red-50 text-red-600 text-sm rounded-lg border border-red-200">
                  {error}
                </div>
              )}
              <Input
                label="Email"
                type="email"
                placeholder="admin@institution.edu"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
              <Input
                label="Password"
                type="password"
                placeholder="Enter your password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
              <Button type="submit" className="w-full" size="lg">
                Login to Admin Portal
              </Button>
            </form>

            <div className="mt-6 p-3 bg-shala-primary-900/5 rounded-lg">
              <p className="text-xs text-center text-shala-primary-800 font-medium">
                Secure access for authorized administrators only
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
