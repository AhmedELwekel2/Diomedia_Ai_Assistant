import { useState, useEffect } from 'react';
import { ArrowLeft, Save, Edit3, Check } from 'lucide-react';
import { Button } from '../shared/Button';
import { Card } from '../shared/Card';
import { API_BASE_URL } from '../../apiConfig';

interface ExamQuestion {
    id: number;
    exam_id: number;
    topic: string;
    text: string;
    options: string[];
    correct_answer: number;
    explanation: string;
}

interface ExamEditorProps {
    examId: number;
    onBack: () => void;
}

export function ExamEditor({ examId, onBack }: ExamEditorProps) {
    const [exam, setExam] = useState<any>(null);
    const [questions, setQuestions] = useState<ExamQuestion[]>([]);
    const [isLoading, setIsLoading] = useState(true);

    const [editingQId, setEditingQId] = useState<number | null>(null);
    const [editForm, setEditForm] = useState<Partial<ExamQuestion>>({});

    useEffect(() => {
        fetchExam();
    }, [examId]);

    const fetchExam = async () => {
        setIsLoading(true);
        try {
            const token = localStorage.getItem('shala_token');
            const response = await fetch(`${API_BASE_URL}/api/admin/exams/${examId}`, {
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });
            if (response.ok) {
                const data = await response.json();
                setExam(data);
                setQuestions(data.questions || []);
            }
        } catch (err) {
            console.error('Failed to fetch exam', err);
        } finally {
            setIsLoading(false);
        }
    };

    const handleEditClick = (q: ExamQuestion) => {
        setEditingQId(q.id);
        setEditForm({
            text: q.text,
            options: [...q.options],
            correct_answer: q.correct_answer
        });
    };

    const handleSaveQuestion = async (qId: number) => {
        try {
            const token = localStorage.getItem('shala_token');
            const response = await fetch(`${API_BASE_URL}/api/admin/exams/${examId}/questions/${qId}`, {
                method: 'PUT',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify(editForm)
            });

            if (response.ok) {
                setEditingQId(null);
                fetchExam(); // refresh
            } else {
                alert('Failed to save question edits');
            }
        } catch (err) {
            console.error(err);
            alert('Error saving question');
        }
    };

    if (isLoading) {
        return <div className="p-10 text-center text-gray-500">Loading Exam Questions...</div>;
    }

    return (
        <div className="space-y-6">
            <div className="flex items-center space-x-4">
                <button onClick={onBack} className="p-2 hover:bg-gray-100 rounded-full transition-colors">
                    <ArrowLeft size={20} className="text-gray-500" />
                </button>
                <div>
                    <h2 className="text-xl sm:text-2xl font-bold text-shala-primary-950">
                        {exam?.title || 'Editing Exam'}
                    </h2>
                    <p className="text-sm text-gray-500 mt-1">Review and modify AI-generated questions</p>
                </div>
            </div>

            <div className="bg-blue-50 text-blue-800 p-4 rounded-lg flex items-start space-x-3">
                <div className="mt-0.5"><Edit3 size={18} /></div>
                <p className="text-sm">
                    <strong>Review Mode:</strong> You can manually override any AI-generated question below. Changes are saved immediately and reflect for all new student attempts.
                </p>
            </div>

            <div className="space-y-4">
                {questions.map((q, index) => (
                    <Card key={q.id} className="p-6">
                        <div className="flex justify-between items-start mb-4">
                            <span className="text-xs font-semibold bg-gray-100 text-gray-600 px-2 py-1 rounded">
                                Q{index + 1} - {q.topic}
                            </span>
                            {editingQId !== q.id ? (
                                <Button variant="outline" size="sm" onClick={() => handleEditClick(q)}>
                                    Edit
                                </Button>
                            ) : (
                                <div className="space-x-2">
                                    <Button variant="outline" size="sm" onClick={() => setEditingQId(null)}>Cancel</Button>
                                    <Button size="sm" onClick={() => handleSaveQuestion(q.id)}>
                                        <Save size={14} className="mr-1" /> Save
                                    </Button>
                                </div>
                            )}
                        </div>

                        {editingQId === q.id ? (
                            <div className="space-y-4">
                                <div>
                                    <label className="block text-sm font-medium text-gray-700 mb-1">Question Text</label>
                                    <textarea
                                        className="w-full border-gray-300 rounded-lg shadow-sm focus:ring-shala-secondary-500 focus:border-shala-secondary-500"
                                        rows={3}
                                        value={editForm.text || ''}
                                        onChange={(e) => setEditForm({ ...editForm, text: e.target.value })}
                                    />
                                </div>

                                <div className="space-y-2">
                                    <label className="block text-sm font-medium text-gray-700">Options</label>
                                    {(editForm.options || []).map((opt, oIdx) => (
                                        <div key={oIdx} className="flex items-center space-x-3">
                                            <input
                                                type="radio"
                                                name={`correct-${q.id}`}
                                                checked={editForm.correct_answer === oIdx}
                                                onChange={() => setEditForm({ ...editForm, correct_answer: oIdx })}
                                                className="text-shala-secondary-500 focus:ring-shala-secondary-500"
                                            />
                                            <input
                                                type="text"
                                                className="flex-1 text-sm border-gray-300 rounded-md focus:ring-shala-secondary-500 focus:border-shala-secondary-500"
                                                value={opt}
                                                onChange={(e) => {
                                                    const newOpts = [...(editForm.options || [])];
                                                    newOpts[oIdx] = e.target.value;
                                                    setEditForm({ ...editForm, options: newOpts });
                                                }}
                                            />
                                        </div>
                                    ))}
                                    <p className="text-xs text-gray-500 mt-1">Select the radio button next to the correct answer.</p>
                                </div>
                            </div>
                        ) : (
                            <div>
                                <p className="font-medium text-gray-900 mb-4">{q.text}</p>
                                <div className="space-y-2 pl-4 border-l-2 border-gray-200">
                                    {q.options.map((opt, oIdx) => (
                                        <div
                                            key={oIdx}
                                            className={`text-sm py-1 px-2 rounded flex items-center ${q.correct_answer === oIdx ? 'bg-green-50 text-green-800 font-medium' : 'text-gray-600'}`}
                                        >
                                            {q.correct_answer === oIdx && <Check size={14} className="mr-2 text-green-600" />}
                                            {String.fromCharCode(65 + oIdx)}. {opt}
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}
                    </Card>
                ))}
            </div>
        </div>
    );
}
