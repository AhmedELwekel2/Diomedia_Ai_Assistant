import { useState, useRef, useEffect } from 'react';
import { Send, AlertCircle, LogOut, Bot, User, Sparkles, Menu, X, FileText, PanelLeftClose, PanelLeftOpen } from 'lucide-react';
import { Button } from '../shared/Button';
import { ExamTakingUI } from './ExamTakingUI';
import { API_BASE_URL } from '../../apiConfig';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

interface StudentChatProps {
  onLogout: () => void;
}

export function StudentChat({ onLogout }: StudentChatProps) {
  const user = JSON.parse(localStorage.getItem('shala_user') || '{}');
  const [messages, setMessages] = useState<any[]>([]);
  const [inputValue, setInputValue] = useState('');
  const [isTyping, setIsTyping] = useState(false);
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [desktopSidebarOpen, setDesktopSidebarOpen] = useState(true);
  const [activeView, setActiveView] = useState<'chat' | 'exams'>('chat');
  const [sessionId, setSessionId] = useState<number | null>(() => {
    const saved = localStorage.getItem('shala_last_session_id');
    return saved ? parseInt(saved) : null;
  });
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const [metrics, setMetrics] = useState({
    tokensUsed: 0,
    tokenLimit: 25000,
    weakTopics: [],
    topicMastery: [] as { topic: string, progress: number }[]
  });

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const fetchMetrics = async () => {
    const token = localStorage.getItem('shala_token');
    if (!token) return;

    try {
      const mRes = await fetch(`${API_BASE_URL}/api/chat/metrics`, {
        headers: { 'Authorization': `Bearer ${token}` }
      });
      if (mRes.ok) {
        const mData = await mRes.json();
        setMetrics(mData);
      }
    } catch (e) {
      console.error('Metrics fetch error:', e);
    }
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  useEffect(() => {
    const fetchInitialData = async () => {
      const token = localStorage.getItem('shala_token');
      if (!token) return;

      // 1. Fetch Metrics
      try {
        const mRes = await fetch(`${API_BASE_URL}/api/chat/metrics`, {
          headers: { 'Authorization': `Bearer ${token}` }
        });
        if (mRes.ok) {
          const mData = await mRes.json();
          setMetrics(mData);
        }
      } catch (e) { console.error('Metrics fetch error:', e); }

      // 2. Fetch History if session exists
      if (sessionId) {
        try {
          const hRes = await fetch(`${API_BASE_URL}/api/chat/history/${sessionId}`, {
            headers: { 'Authorization': `Bearer ${token}` }
          });
          if (hRes.ok) {
            const hData = await hRes.json();
            const mapped = hData.map((m: any) => ({
              id: m.id.toString(),
              sender: m.role === 'user' ? 'student' : 'ai',
              text: m.content,
              timestamp: new Date(m.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
            }));

            if (mapped.length > 0) {
              setMessages(mapped);
            }
          } else {
            // If session not found or error, reset
            setSessionId(null);
            localStorage.removeItem('shala_last_session_id');
          }
        } catch (e) {
          console.error('History fetch error:', e);
        }
      }

      // If no messages after all that, show welcome
      if (messages.length === 0 && !sessionId) {
        setMessages([
          {
            id: '1',
            sender: 'ai',
            text: `Hello ${user.full_name || 'Student'}! I'm your German Language Tutor. I can help you learn German by answering questions, explaining grammar rules, and providing examples from your lesson materials. Feel free to ask me anything about German language topics!`,
            timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
          }
        ]);
      }
    };

    fetchInitialData();
  }, []);

  const handleSend = async () => {
    if (!inputValue.trim()) return;

    const currentInput = inputValue;
    const newMessage = {
      id: Date.now().toString(),
      sender: 'student' as const,
      text: currentInput,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
    };

    setMessages((prev) => [...prev, newMessage]);
    setInputValue('');
    setIsTyping(true);

    try {
      const token = localStorage.getItem('shala_token');
      const response = await fetch(`${API_BASE_URL}/api/chat/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          content: currentInput,
          session_id: sessionId
        })
      });

      if (!response.ok) throw new Error('API Error');

      const data = await response.json();

      if (data.session_id) {
        setSessionId(data.session_id);
        localStorage.setItem('shala_last_session_id', data.session_id.toString());
      }

      const aiResponse = {
        id: (Date.now() + 1).toString(),
        sender: 'ai' as const,
        text: data.content,
        timestamp: new Date(data.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };
      setMessages((prev) => [...prev, aiResponse]);
      
      // Refresh metrics to update token usage
      await fetchMetrics();
    } catch (error) {
      const errorResponse = {
        id: (Date.now() + 1).toString(),
        sender: 'ai' as const,
        text: "I'm sorry, I'm having trouble connecting to the server.",
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
      };
      setMessages((prev) => [...prev, errorResponse]);
    } finally {
      setIsTyping(false);
    }
  };

  const tokenPercentage = (metrics.tokensUsed / metrics.tokenLimit) * 100;

  const sidebarContent = (
    <div className="flex flex-col h-full overflow-y-auto custom-scrollbar bg-white">
      <div className="p-6 border-b border-gray-100 relative">
        <div className="flex items-center space-x-3 mb-4">
          <div className="w-12 h-12 bg-shala-secondary-500 rounded-full flex items-center justify-center">
            <User className="text-white" size={24} />
          </div>
          <div className="min-w-0">
            <h3 className="font-semibold text-shala-primary-950 truncate">{user.full_name || 'Student User'}</h3>
            <p className="text-xs text-shala-primary-700 truncate">{user.email || 'student@example.com'}</p>
          </div>
        </div>
        {/* Close button for desktop */}
        <button 
          onClick={() => setDesktopSidebarOpen(false)} 
          className="hidden lg:flex absolute top-4 right-4 text-gray-400 hover:text-shala-primary-500 transition-colors p-1"
          title="Close Sidebar"
        >
          <PanelLeftClose size={20} />
        </button>
      </div>

      <div className="p-6 border-b border-gray-100">
        <h4 className="text-sm font-semibold text-shala-primary-950 mb-2">Token Usage</h4>
        <div className="space-y-2">
          <div className="flex justify-between text-xs">
            <span className="text-shala-primary-700">Used</span>
            <span className="font-medium text-shala-primary-950">
              {metrics.tokensUsed.toLocaleString()} / {metrics.tokenLimit.toLocaleString()}
            </span>
          </div>
          <div className="w-full bg-gray-100 rounded-full h-2">
            <div
              className={`h-2 rounded-full transition-all ${tokenPercentage >= 90 ? 'bg-red-500' : tokenPercentage >= 70 ? 'bg-shala-secondary-500' : 'bg-shala-secondary-400'
                }`}
              style={{ width: `${tokenPercentage}%` }}
            />
          </div>
          <p className="text-xs text-shala-primary-600">{Math.round(100 - tokenPercentage)}% remaining</p>
        </div>
      </div>

      <div className="mt-auto p-6">
        <Button variant="outline" className="w-full border-shala-primary-200 text-shala-primary-700 hover:bg-shala-primary-50 hover:text-shala-primary-900 hover:border-shala-primary-300 transition-colors" onClick={onLogout}>
          <LogOut size={16} className="mr-2" />
          Logout
        </Button>
      </div>
    </div>
  );

  return (
    <div className="flex h-screen bg-slate-50 relative overflow-hidden">
      {/* Mobile sidebar overlay */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="absolute inset-0 bg-shala-primary-950/60 backdrop-blur-sm" onClick={() => setSidebarOpen(false)} />
          <div className="relative w-80 h-full bg-white flex flex-col z-50 shadow-2xl animate-in slide-in-from-left duration-300">
            <div className="flex justify-end p-4 border-b border-gray-100">
              <button onClick={() => setSidebarOpen(false)} className="text-gray-500 hover:text-gray-900 transition-colors">
                <X size={24} />
              </button>
            </div>
            {sidebarContent}
          </div>
        </div>
      )}

      {/* Desktop sidebar */}
      <div className={`hidden lg:flex flex-col bg-white border-r border-gray-200 shadow-sm transition-all duration-300 ease-in-out z-20 ${desktopSidebarOpen ? 'w-80' : 'w-16'}`}>
        {desktopSidebarOpen ? (
          <div className="w-80 h-full flex flex-col transition-opacity duration-300 flex-shrink-0">
            {sidebarContent}
          </div>
        ) : (
          <div className="w-16 h-full flex flex-col items-center py-6 space-y-8 flex-shrink-0 animate-in fade-in duration-500">
            <button 
              onClick={() => setDesktopSidebarOpen(true)} 
              className="text-gray-400 hover:text-shala-primary-500 transition-colors p-2 rounded-lg hover:bg-gray-100"
              title="Open Sidebar"
            >
              <PanelLeftOpen size={24} />
            </button>
            <div className="flex-1" />
            <button 
              onClick={onLogout} 
              className="text-gray-400 hover:text-red-500 transition-colors p-2 rounded-lg hover:bg-red-50"
              title="Logout"
            >
              <LogOut size={24} />
            </button>
          </div>
        )}
      </div>

      {activeView === 'exams' ? (
        <ExamTakingUI onBack={() => setActiveView('chat')} />
      ) : (
        <div className="flex-1 flex flex-col min-w-0 h-full">
          <div className="bg-shala-primary-900 border-b border-shala-primary-800 px-4 py-3 lg:px-6">
            <div className="flex items-center justify-between">
              <div className="flex items-center min-w-0">
                {/* Mobile hamburger */}
                <button onClick={() => setSidebarOpen(true)} className="lg:hidden mr-3 text-white/70 hover:text-white transition-colors">
                  <Menu size={24} />
                </button>
                
                <div className="min-w-0">
                  <h1 className="text-lg font-bold text-white flex items-center truncate">
                    <Sparkles className="text-shala-secondary-400 mr-2 flex-shrink-0" size={18} />
                    <span className="truncate">Diomedea AI Assistant</span>
                  </h1>
                </div>
              </div>
            </div>
          </div>

          <div className="flex-1 overflow-y-auto p-3 sm:p-4 lg:p-6 space-y-4 custom-scrollbar">
            {messages.map((message) => (
              <div key={message.id} className={`flex ${message.sender === 'student' ? 'justify-end' : 'justify-start'}`}>
                <div className={`flex items-start space-x-2 sm:space-x-3 max-w-[95%] sm:max-w-4xl ${message.sender === 'student' ? 'flex-row-reverse space-x-reverse' : ''}`}>
                  <div className={`flex-shrink-0 w-8 h-8 sm:w-10 sm:h-10 rounded-full flex items-center justify-center shadow-sm ${message.sender === 'student' ? 'bg-shala-primary-800' : 'bg-shala-secondary-500'}`}>
                    {message.sender === 'student' ? (
                      <User className="text-white" size={16} />
                    ) : (
                      <Bot className="text-shala-primary-950" size={18} />
                    )}
                  </div>
                  <div className="min-w-0">
                    <div className={`rounded-2xl px-4 py-3 sm:px-5 sm:py-4 shadow-sm ${message.sender === 'student' ? 'bg-shala-primary-800 text-white' : 'bg-white border border-gray-200 border-l-4 border-l-shala-secondary-500 text-gray-900'}`}>
                      {message.sender === 'student' ? (
                        <p className="text-sm leading-relaxed whitespace-pre-line break-words">{message.text}</p>
                      ) : (
                        <div className="prose prose-sm sm:prose-base max-w-none text-gray-900 leading-relaxed break-words markdown-content">
                          <ReactMarkdown remarkPlugins={[remarkGfm]}>
                            {message.text}
                          </ReactMarkdown>
                        </div>
                      )}
                    </div>
                    <p className="text-[10px] text-gray-400 mt-1 px-2 font-medium">{message.timestamp}</p>
                  </div>
                </div>
              </div>
            ))}
            {isTyping && (
              <div className="flex justify-start">
                <div className="flex items-start space-x-2 sm:space-x-3 max-w-[90%] sm:max-w-2xl">
                  <div className="flex-shrink-0 w-8 h-8 sm:w-10 sm:h-10 rounded-full bg-shala-secondary-500 flex items-center justify-center shadow-sm">
                    <Bot className="text-shala-primary-950" size={18} />
                  </div>
                  <div className="bg-white border border-gray-200 border-l-4 border-l-shala-secondary-500 rounded-2xl px-4 py-3 shadow-sm">
                    <div className="flex space-x-1">
                      <div className="w-2 h-2 bg-shala-primary-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                      <div className="w-2 h-2 bg-shala-primary-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                      <div className="w-2 h-2 bg-shala-primary-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                    </div>
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          <div className="bg-white border-t border-gray-200 p-3 sm:p-4 lg:p-6 shadow-lg">
            <div className="flex space-x-2 sm:space-x-4 items-end w-full">
              <div className="flex-1 relative">
                <textarea
                  value={inputValue}
                  onChange={(e) => setInputValue(e.target.value)}
                  onKeyPress={(e) => {
                    if (e.key === 'Enter' && !e.shiftKey) {
                      e.preventDefault();
                      handleSend();
                    }
                  }}
                  placeholder="Ask Diomedea a question about German..."
                  className="w-full px-4 py-3 border border-gray-200 rounded-2xl focus:outline-none focus:ring-2 focus:ring-shala-secondary-500/20 focus:border-shala-secondary-500 resize-none transition-all text-sm sm:text-base bg-gray-50/50 hover:bg-gray-50 focus:bg-white"
                  rows={2}
                />
              </div>
              <div className="flex space-x-2 flex-shrink-0 pb-1">
                <Button onClick={handleSend} className="rounded-xl shadow-md px-4 sm:px-6">
                  <Send size={18} className="sm:mr-2" />
                  <span className="hidden sm:inline">Send</span>
                </Button>
              </div>
            </div>
            <p className="text-[10px] text-center text-gray-400 mt-2">Diomedea may provide inaccurate info. Verify with your German curriculum materials.</p>
          </div>
        </div>
      )}
    </div>
  );
}
