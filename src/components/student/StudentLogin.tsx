import { useState } from 'react';
import { GraduationCap, Sparkles, BookOpen, Brain } from 'lucide-react';
import { Input } from '../shared/Input';
import { Button } from '../shared/Button';
import { API_BASE_URL } from '../../apiConfig';

interface StudentLoginProps {
  onLogin: () => void;
}

export function StudentLogin({ onLogin }: StudentLoginProps) {
  const [isRegistering, setIsRegistering] = useState(false);
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [isPending, setIsPending] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');

    try {
      if (isRegistering) {
        const response = await fetch(`${API_BASE_URL}/api/auth/register`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email, password, full_name: fullName })
        });

        if (!response.ok) {
          const data = await response.json();
          throw new Error(data.detail || 'Registration failed');
        }

        const data = await response.json();
        if (data.status === 'pending') {
          setIsPending(true);
        } else {
          // If auto-approved (first admin user)
          setIsRegistering(false);
          setPassword(''); // clear password to let them log in
        }
      } else {
        // Login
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

        if (data.user.role === 'admin') {
          setError('Access Denied. Student account required.');
          return;
        }

        if (data.user.status === 'pending') {
          setIsPending(true);
          return;
        } else if (data.user.status === 'rejected') {
          setError('Your account registration was rejected.');
          return;
        }

        localStorage.setItem('shala_token', data.access_token);
        localStorage.setItem('shala_user', JSON.stringify(data.user));

        onLogin();
      }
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
        <div className="diamond top-16 -left-10 animate-float" style={{ animationDelay: '0s' }} />
        <div className="diamond-filled top-32 right-20" style={{ animationDelay: '2s' }} />
        <div className="diamond-shala-secondary bottom-40 left-20 animate-float" style={{ animationDelay: '1s' }} />
        <div className="diamond top-1/2 right-10 w-48 h-48 animate-float" style={{ animationDelay: '3s' }} />
        <div className="diamond-filled bottom-20 right-40 w-16 h-16" />
        <div className="diamond-shala-secondary top-20 left-1/3 w-12 h-12 animate-float" style={{ animationDelay: '4s' }} />

        {/* Large decorative diamond in center background */}
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[500px] h-[500px] border border-white/5 rotate-45" />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[350px] h-[350px] border border-white/5 rotate-45" />

        <div className="relative z-10 text-white max-w-lg animate-fade-in">
          <div className="flex items-center space-x-3 mb-8">
            <div className="w-12 h-12 bg-shala-secondary-500 rounded-xl flex items-center justify-center">
              <GraduationCap className="text-shala-primary-950" size={28} />
            </div>
            <span className="text-lg font-semibold text-shala-secondary-400">Diomedea</span>
          </div>

          <h1 className="text-5xl font-bold leading-tight mb-6">
            AI-Powered Learning
            <br />
            for Real Career Outcomes
          </h1>

          <p className="text-lg text-white/70 mb-10 leading-relaxed">
            Build job-ready skills with structured programs, real-world practice, and intelligent guidance designed to prepare you for freelancing and employment opportunities.
          </p>

          <div className="grid grid-cols-3 gap-6">
            <div className="glass-card p-4 text-center">
              <Sparkles className="text-shala-secondary-400 mx-auto mb-2" size={24} />
              <p className="text-sm font-medium">Adaptive AI Learning</p>
              <p className="text-xs text-white/50 mt-1">1️⃣</p>
            </div>
            <div className="glass-card p-4 text-center">
              <BookOpen className="text-shala-secondary-400 mx-auto mb-2" size={24} />
              <p className="text-sm font-medium">Career-Focused Programs</p>
              <p className="text-xs text-white/50 mt-1">2️⃣</p>
            </div>
            <div className="glass-card p-4 text-center">
              <Brain className="text-shala-secondary-400 mx-auto mb-2" size={24} />
              <p className="text-sm font-medium">Smart Assessments</p>
              <p className="text-xs text-white/50 mt-1">3️⃣</p>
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
              <GraduationCap className="text-shala-secondary-400" size={32} />
            </div>
            <h2 className="text-xl font-bold text-shala-primary-950">Diomedea</h2>
          </div>

          <div className="bg-white rounded-2xl shadow-lg border border-gray-100 p-8">
            <div className="text-center mb-8">
              <div className="hidden lg:inline-flex items-center justify-center w-14 h-14 bg-shala-primary-900 rounded-xl mb-4">
                <GraduationCap className="text-shala-secondary-400" size={28} />
              </div>
              <h1 className="text-2xl font-bold text-shala-primary-950 mb-2">
                {isRegistering ? 'Create Account' : 'Welcome Back'}
              </h1>
              <p className="text-sm text-gray-500">
                {isRegistering ? 'Register for your student portal' : 'Sign in to continue your learning journey'}
              </p>
            </div>

            {isPending ? (
              <div className="text-center p-6 bg-yellow-50 rounded-xl border border-yellow-200">
                <h3 className="text-lg font-semibold text-yellow-800 mb-2">Registration Pending</h3>
                <p className="text-sm text-yellow-700">
                  Your account has been created and is awaiting approval from the Administrator.
                  You will be able to log in once they review your request.
                </p>
                <div className="mt-4">
                  <Button variant="outline" onClick={() => { setIsPending(false); setIsRegistering(false); }}>
                    Back to Login
                  </Button>
                </div>
              </div>
            ) : (
              <form onSubmit={handleSubmit} className="space-y-5">
                {error && (
                  <div className="p-3 bg-red-50 text-red-600 text-sm rounded-lg border border-red-200">
                    {error}
                  </div>
                )}

                {isRegistering && (
                  <Input
                    label="Full Name"
                    type="text"
                    placeholder="John Doe"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    required
                  />
                )}
                <Input
                  label="Email"
                  type="email"
                  placeholder="your.email@student.edu"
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
                  {isRegistering ? 'Register' : 'Sign In'}
                </Button>

                <div className="text-center mt-4">
                  <button type="button" onClick={() => { setIsRegistering(!isRegistering); setError(''); }} className="text-sm text-shala-primary-700 hover:text-shala-primary-900 font-medium">
                    {isRegistering ? 'Already have an account? Sign In' : "Don't have an account? Register"}
                  </button>
                </div>
              </form>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
