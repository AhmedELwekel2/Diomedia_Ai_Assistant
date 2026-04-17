import { useState } from 'react';
import { Modal } from '../shared/Modal';
import { Button } from '../shared/Button';
import { API_BASE_URL } from '../../apiConfig';
import { Input } from '../shared/Input';
import { Loader2, BookOpen } from 'lucide-react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

interface ExplainModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function QuizModal({ isOpen, onClose }: ExplainModalProps) {
  const [isConfiguring, setIsConfiguring] = useState(true);
  const [topic, setTopic] = useState('');
  const [explanation, setExplanation] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');

  const handleExplain = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!topic.trim()) return;

    setIsConfiguring(false);
    setIsLoading(true);
    setError('');

    try {
      const token = localStorage.getItem('shala_token');
      const response = await fetch(`${API_BASE_URL}/api/chat/`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`
        },
        body: JSON.stringify({
          content: topic
        })
      });

      if (!response.ok) {
        const errorText = await response.text();
        throw new Error(`Server error (${response.status}): ${errorText}`);
      }

      const data = await response.json();
      setExplanation(data.content);
    } catch (err: any) {
      console.error('Error getting explanation:', err);
      setError(err.message || 'Error getting explanation');
      setIsConfiguring(true);
    } finally {
      setIsLoading(false);
    }
  };

  const handleReset = () => {
    setIsConfiguring(true);
    setTopic('');
    setExplanation('');
    setError('');
    onClose();
  };

  return (
    <Modal 
      isOpen={isOpen} 
      onClose={handleReset} 
      title="Get Explanation from German Tutor" 
      size="lg"
    >
      {isConfiguring ? (
        <form onSubmit={handleExplain} className="space-y-6 py-4">
          <div className="text-center mb-6">
            <BookOpen className="h-12 w-12 text-shala-secondary-500 mx-auto mb-3" />
            <h3 className="text-xl font-bold text-shala-primary-950">Ask the German Tutor</h3>
            <p className="text-gray-500 mt-2">Enter your question or topic to get detailed explanations.</p>
          </div>
          <div className="space-y-2">
            <label className="block text-sm font-medium text-shala-primary-900">
              Your Question or Topic
            </label>
            <textarea
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="e.g., Explain German cases, How do I use dative prepositions, What is the difference between formal and informal address..."
              required
              rows={4}
              className="w-full px-4 py-3 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-shala-secondary-500/20 focus:border-shala-secondary-500 resize-none transition-all text-sm bg-gray-50/50 hover:bg-gray-50 focus:bg-white"
            />
          </div>
          <div className="flex justify-end pt-4 space-x-3">
            <Button type="button" variant="outline" onClick={handleReset}>Cancel</Button>
            <Button type="submit">Get Explanation</Button>
          </div>
        </form>
      ) : isLoading ? (
        <div className="flex flex-col items-center justify-center py-20">
          <Loader2 className="h-12 w-12 text-shala-secondary-500 animate-spin mb-4" />
          <h3 className="text-xl font-semibold text-shala-primary-950">Getting Explanation...</h3>
          <p className="text-gray-500 mt-2 text-center max-w-sm">
            Our German tutor is analyzing your question and preparing a detailed explanation.
          </p>
        </div>
      ) : error ? (
        <div className="text-center py-10">
          <p className="text-red-500 mb-4">{error}</p>
          <Button onClick={() => setIsConfiguring(true)}>Try Again</Button>
        </div>
      ) : (
        <div className="space-y-4">
          <div className="bg-shala-primary-50 border border-shala-primary-100 rounded-lg p-4 mb-4">
            <p className="text-sm text-shala-primary-700 font-medium">Your Question:</p>
            <p className="text-shala-primary-950 mt-1">{topic}</p>
          </div>
          
          <div className="max-h-[500px] overflow-y-auto custom-scrollbar">
            <div className="prose prose-sm sm:prose-base max-w-none text-gray-900 leading-relaxed break-words markdown-content">
              <ReactMarkdown remarkPlugins={[remarkGfm]}>
                {explanation}
              </ReactMarkdown>
            </div>
          </div>

          <div className="flex justify-end pt-4 border-t border-gray-100">
            <Button onClick={() => setIsConfiguring(true)}>Ask Another Question</Button>
          </div>
        </div>
      )}
    </Modal>
  );
}