import { useState, useEffect } from 'react';
import { Plus, Clock, FileText, CheckCircle2, Book } from 'lucide-react';
import { Button } from '../shared/Button';
import { Card } from '../shared/Card';
import { API_BASE_URL } from '../../apiConfig';
import { ExamEditor } from './ExamEditor';
import { AdminExamResults } from './AdminExamResults';

interface Exam {
    id: number;
    title: string;
    status: string;
    created_at: string;
}

export function AdminExams() {
    const [exams, setExams] = useState<Exam[]>([]);
    const [isLoading, setIsLoading] = useState(true);
    const [isGenerating, setIsGenerating] = useState(false);
    const [activeTab, setActiveTab] = useState<'history' | 'results'>('history');

    // State for the Exam Editor
    const [editingExamId, setEditingExamId] = useState<number | null>(null);

    const fetchExams = async () => {
        setIsLoading(true);
        try {
            const token = localStorage.getItem('shala_token');
            const response = await fetch(`${API_BASE_URL}/api/admin/exams`, {
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });
            if (response.ok) {
                const data = await response.json();
                setExams(data);
            }
        } catch (err) {
            console.error('Failed to fetch exams', err);
        } finally {
            setIsLoading(false);
        }
    };

    useEffect(() => {
        fetchExams();
    }, []);

    const handleGenerateExam = async () => {
        if (!confirm('This will generate a full 180-question mock exam using AI. It operates strictly on CFA Weights and may take 1-2 minutes. Proceed?')) return;

        setIsGenerating(true);
        try {
            const token = localStorage.getItem('shala_token');
            const response = await fetch(`${API_BASE_URL}/api/admin/exams/generate`, {
                method: 'POST',
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });
            if (response.ok) {
                await fetchExams(); // Refresh list after generation
            } else {
                alert('Failed to generate exam. Check logs.');
            }
        } catch (err) {
            console.error('Error generating exam', err);
            alert('Network error while generating exam.');
        } finally {
            setIsGenerating(false);
        }
    };

    // If we are editing an exam, show the editor instead of the list
    if (editingExamId) {
        return <ExamEditor examId={editingExamId} onBack={() => setEditingExamId(null)} />;
    }

    return (
        <div className="space-y-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div>
                    <h2 className="text-xl sm:text-2xl font-bold text-shala-primary-950">Mock Exam Management</h2>
                    <p className="text-sm text-gray-500 mt-1">Generate 180-question exams maintaining exact CFA Topic Weights</p>
                </div>
                <div className="flex gap-2">
                    <Button variant="outline" onClick={() => setActiveTab(activeTab === 'history' ? 'results' : 'history')}>
                        View {activeTab === 'history' ? 'Student Results' : 'Exam History'}
                    </Button>
                    {activeTab === 'history' && (
                        <Button onClick={handleGenerateExam} disabled={isGenerating}>
                            {isGenerating ? (
                                <span className="flex items-center">
                                    <span className="animate-spin w-4 h-4 mr-2 border-2 border-white border-t-transparent rounded-full"></span>
                                    Generating 180 Qs (Wait)...
                                </span>
                            ) : (
                                <span className="flex items-center">
                                    <Plus size={16} className="mr-2" />
                                    Generate Mock Exam
                                </span>
                            )}
                        </Button>
                    )}
                </div>
            </div>

            {activeTab === 'results' ? (
                <AdminExamResults />
            ) : (
                <Card className="p-6">
                    {isLoading ? (
                        <div className="text-center py-10 text-gray-500">Loading Exam History...</div>
                    ) : exams.length === 0 ? (
                        <div className="text-center py-10">
                            <div className="bg-shala-primary-50 rounded-full w-16 h-16 flex items-center justify-center mx-auto mb-4">
                                <FileText className="text-shala-primary-800" size={24} />
                            </div>
                            <h3 className="text-lg font-medium text-gray-900 mb-2">No Exams Generated Yet</h3>
                            <p className="text-gray-500 mb-6">Click the button above to use AI to build a full, weighted CFA Mock Exam.</p>
                        </div>
                    ) : (
                        <div className="overflow-x-auto">
                            <table className="w-full">
                                <thead>
                                    <tr className="border-b border-gray-100 text-left text-sm text-gray-500">
                                        <th className="pb-4 font-medium pl-4">Exam Title</th>
                                        <th className="pb-4 font-medium">Date Generated</th>
                                        <th className="pb-4 font-medium">Status</th>
                                        <th className="pb-4 font-medium text-right pr-4">Actions</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-gray-50">
                                    {exams.map((exam) => (
                                        <tr key={exam.id} className="hover:bg-gray-50/50 transition-colors">
                                            <td className="py-4 pl-4">
                                                <div className="flex items-center">
                                                    <div className="w-8 h-8 rounded bg-shala-primary-100 flex items-center justify-center mr-3">
                                                        <Book className="text-shala-primary-800" size={16} />
                                                    </div>
                                                    <span className="font-medium text-gray-900">{exam.title}</span>
                                                </div>
                                            </td>
                                            <td className="py-4">
                                                <div className="flex items-center text-sm text-gray-500">
                                                    <Clock size={14} className="mr-1" />
                                                    {new Date(exam.created_at).toLocaleDateString()}
                                                </div>
                                            </td>
                                            <td className="py-4">
                                                <button 
                                                    onClick={async () => {
                                                        const newStatus = exam.status === 'published' ? 'draft' : 'published';
                                                        try {
                                                            const token = localStorage.getItem('shala_token');
                                                            const response = await fetch(`${API_BASE_URL}/api/admin/exams/${exam.id}/status`, {
                                                                method: 'PUT',
                                                                headers: {
                                                                    'Authorization': `Bearer ${token}`,
                                                                    'Content-Type': 'application/json'
                                                                },
                                                                body: JSON.stringify({ status: newStatus })
                                                            });
                                                            if (response.ok) {
                                                                fetchExams();
                                                            }
                                                        } catch (err) {
                                                            console.error('Failed to update status', err);
                                                        }
                                                    }}
                                                    className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium cursor-pointer transition-colors ${
                                                        exam.status === 'published' 
                                                        ? 'bg-green-100 text-green-800 hover:bg-green-200' 
                                                        : 'bg-gray-100 text-gray-800 hover:bg-gray-200'
                                                    }`}
                                                >
                                                    {exam.status === 'published' ? <CheckCircle2 size={12} className="mr-1" /> : <Clock size={12} className="mr-1" />}
                                                    {exam.status}
                                                </button>
                                            </td>
                                            <td className="py-4 text-right pr-4">
                                                <div className="flex justify-end gap-2">
                                                    <Button variant="outline" size="sm" onClick={() => setEditingExamId(exam.id)}>
                                                        View / Edit
                                                    </Button>
                                                </div>
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    )}
                </Card>
            )}
        </div>
    );
}
