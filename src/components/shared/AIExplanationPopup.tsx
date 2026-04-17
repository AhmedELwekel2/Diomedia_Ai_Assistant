import { useState, useEffect, useRef } from 'react';
import { Button } from './Button';
import { Card } from './Card';
import { API_BASE_URL } from '../../apiConfig';
import { Loader2, Send, X, Bot, User } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

interface ChatMessage {
  role: 'user' | 'assistant';
  content: string;
}

interface AIExplanationPopupProps {
  isOpen: boolean;
  onClose: () => void;
  questionContext: {
    question_text: string;
    options: string[];
    student_answer: number;
    correct_answer: number;
    explanation: string;
  };
}

export function AIExplanationPopup({ isOpen, onClose, questionContext }: AIExplanationPopupProps) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (isOpen && messages.length === 0) {
      handleInitialExplanation();
    }
  }, [isOpen]);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const handleInitialExplanation = async () => {
    setIsLoading(true);
    try {
      const token = localStorage.getItem('shala_token');
      const response = await fetch(`${API_BASE_URL}/api/chat/explain`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify(questionContext)
      });

      if (!response.ok) throw new Error('Failed to get explanation');
      
      const data = await response.json();
      setMessages([{ role: 'assistant', content: data.explanation }]);
    } catch (err) {
      console.error(err);
      setMessages([{ role: 'assistant', content: 'Sorry, I encountered an error while trying to explain this question.' }]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSendMessage = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const userMsg = input;
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: userMsg }]);
    setIsLoading(true);

    try {
      const token = localStorage.getItem('shala_token');
      // For follow-up questions, we currently use the standard chat endpoint 
      // but we could optimize this to keep context.
      // For now, we'll just use the regular chat but prefix with context.
      const response = await fetch(`${API_BASE_URL}/api/chat/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          content: `Regarding the question: "${questionContext.question_text}". ${userMsg}`
        })
      });

      if (!response.ok) throw new Error('Failed to send message');
      const data = await response.json();
      setMessages(prev => [...prev, { role: 'assistant', content: data.content }]);
    } catch (err) {
      console.error(err);
      setMessages(prev => [...prev, { role: 'assistant', content: 'Connection error. Please try again.' }]);
    } finally {
      setIsLoading(false);
    }
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 z-[60] flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm">
      <Card className="w-full max-w-lg h-[600px] flex flex-col shadow-2xl border-shala-primary-200 overflow-hidden bg-white animate-in fade-in zoom-in duration-200">
        {/* Header */}
        <div className="p-4 border-b border-gray-100 bg-shala-primary-gradient text-white flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <div className="bg-white/20 p-1.5 rounded-lg">
              <Bot size={20} />
            </div>
            <div>
              <h3 className="font-bold">Shala AI Assistant</h3>
              <p className="text-xs text-white/70">Topic Explanation</p>
            </div>
          </div>
          <button onClick={onClose} className="p-1 hover:bg-white/10 rounded-full transition-colors">
            <X size={20} />
          </button>
        </div>

        {/* Messages */}
        <div 
          ref={scrollRef}
          className="flex-1 overflow-y-auto p-4 space-y-4 bg-shala-primary-50/30 custom-scrollbar"
        >
          {messages.map((msg, idx) => (
            <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`flex max-w-[85%] space-x-2 ${msg.role === 'user' ? 'flex-row-reverse space-x-reverse' : 'flex-row'}`}>
                <div className={`flex-shrink-0 w-8 h-8 rounded-full flex items-center justify-center ${
                  msg.role === 'user' ? 'bg-shala-secondary-500 text-white' : 'bg-shala-primary-800 text-white'
                }`}>
                  {msg.role === 'user' ? <User size={16} /> : <Bot size={16} />}
                </div>
                <div className={`p-3 rounded-2xl text-sm shadow-sm ${
                  msg.role === 'user' 
                    ? 'bg-shala-secondary-500 text-white rounded-tr-none' 
                    : 'bg-white text-shala-primary-950 border border-shala-primary-100 rounded-tl-none'
                }`}>
                  <div className={`prose prose-sm max-w-none leading-relaxed break-words ${
                    msg.role === 'user' ? 'text-white' : 'text-shala-primary-950'
                  }`}>
                    <ReactMarkdown remarkPlugins={[remarkGfm]}>
                      {msg.content}
                    </ReactMarkdown>
                  </div>
                </div>
              </div>
            </div>
          ))}
          {isLoading && (
            <div className="flex justify-start">
              <div className="flex max-w-[85%] space-x-2">
                <div className="flex-shrink-0 w-8 h-8 rounded-full bg-shala-primary-800 text-white flex items-center justify-center">
                  <Bot size={16} />
                </div>
                <div className="bg-white p-3 rounded-2xl rounded-tl-none border border-shala-primary-100 shadow-sm">
                  <Loader2 size={16} className="animate-spin text-shala-secondary-500" />
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Question Minimal Context */}
        <div className="bg-shala-primary-100/50 p-3 text-xs text-shala-primary-800 border-t border-shala-primary-200 line-clamp-1">
          Context: {questionContext.question_text}
        </div>

        {/* Input */}
        <form onSubmit={handleSendMessage} className="p-4 bg-white border-t border-gray-100 flex items-center space-x-2">
          <input
            type="text"
            className="flex-1 bg-gray-50 border border-gray-200 rounded-xl px-4 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-shala-secondary-500/20 focus:border-shala-secondary-500 transition-all"
            placeholder="Ask a follow-up question..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={isLoading}
          />
          <Button 
            type="submit" 
            size="sm" 
            className="rounded-xl h-10 w-10 p-0 flex items-center justify-center flex-shrink-0"
            disabled={isLoading || !input.trim()}
          >
            <Send size={18} />
          </Button>
        </form>
      </Card>
    </div>
  );
}
