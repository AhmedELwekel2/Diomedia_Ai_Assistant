import { useState, useEffect } from 'react';
import { BookOpen, Clock } from 'lucide-react';
import { Card } from '../shared/Card';
import { API_BASE_URL } from '../../apiConfig';

interface ExamResult {
    id: number;
    exam_title: string;
    student_name: string;
    student_email: string;
    session_1_score: number;
    session_2_score: number;
    total_score: number;
    max_score: number;
    created_at: string;
}

interface Exam {
    id: number;
    title: string;
}

export function AdminExamResults() {
    const [results, setResults] = useState<ExamResult[]>([]);
    const [exams, setExams] = useState<Exam[]>([]);
    const [selectedExamId, setSelectedExamId] = useState<string>('');
    const [isLoading, setIsLoading] = useState(true);

    useEffect(() => {
        fetchExams();
        fetchResults();
    }, [selectedExamId]);

    const fetchExams = async () => {
        try {
            const token = localStorage.getItem('shala_token');
            const response = await fetch(`${API_BASE_URL}/api/admin/exams`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            if (response.ok) {
                const data = await response.json();
                setExams(data);
            }
        } catch (err) {
            console.error('Failed to fetch exams', err);
        }
    };

    const fetchResults = async () => {
        setIsLoading(true);
        try {
            const token = localStorage.getItem('shala_token');
            const url = new URL(`${API_BASE_URL}/api/admin/exams/results`);
            if (selectedExamId) {
                url.searchParams.append('exam_id', selectedExamId);
            }
            const response = await fetch(url.toString(), {
                headers: {
                    'Authorization': `Bearer ${token}`
                }
            });
            if (response.ok) {
                const data = await response.json();
                console.log('--- ADMIN DEBUG: Results from API ---', data);
                setResults(data);
            } else {
                const errText = await response.text();
                console.error('--- ADMIN ERROR: Failed to fetch results ---', errText);
            }
        } catch (err) {
            console.error('Failed to fetch exam results', err);
        } finally {
            setIsLoading(false);
        }
    };

    if (isLoading) {
        return <div className="p-10 text-center text-gray-500">Loading Student Results...</div>;
    }

    return (
        <Card className="p-6 mt-6">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 mb-6">
                <div>
                    <h3 className="text-lg font-bold text-gray-900">Student Exam Performance</h3>
                    <p className="text-sm text-gray-500">View final scores for all submitted Mock Exams</p>
                </div>
                <div className="flex items-center gap-2">
                    <label htmlFor="exam-filter" className="text-sm font-medium text-gray-700">Filter by Exam:</label>
                    <select
                        id="exam-filter"
                        value={selectedExamId}
                        onChange={(e) => setSelectedExamId(e.target.value)}
                        className="block w-full sm:w-64 pl-3 pr-10 py-2 text-base border-gray-300 focus:outline-none focus:ring-shala-primary-500 focus:border-shala-primary-500 sm:text-sm rounded-md border"
                    >
                        <option value="">All Exams</option>
                        {exams.map(exam => (
                            <option key={exam.id} value={exam.id}>{exam.title}</option>
                        ))}
                    </select>
                </div>
            </div>

            {results.length === 0 ? (
                <div className="text-center py-8 text-gray-500">No students have completed a Mock Exam yet.</div>
            ) : (
                <div className="overflow-x-auto">
                    <table className="w-full">
                        <thead>
                            <tr className="border-b border-gray-100 text-left text-sm text-gray-500">
                                <th className="pb-4 font-medium pl-4">Student</th>
                                <th className="pb-4 font-medium">Exam Taken</th>
                                <th className="pb-4 font-medium text-center">Session 1 (90)</th>
                                <th className="pb-4 font-medium text-center">Session 2 (90)</th>
                                <th className="pb-4 font-medium text-right pr-4">Total Score</th>
                            </tr>
                        </thead>
                        <tbody className="divide-y divide-gray-50">
                            {results.map((r) => (
                                <tr key={r.id} className="hover:bg-gray-50/50 transition-colors">
                                    <td className="py-4 pl-4">
                                        <div>
                                            <p className="font-medium text-gray-900">{r.student_name}</p>
                                            <p className="text-xs text-gray-500">{r.student_email}</p>
                                        </div>
                                    </td>
                                    <td className="py-4">
                                        <div className="flex items-center">
                                            <BookOpen size={14} className="text-gray-400 mr-2" />
                                            <span className="text-sm text-gray-700">{r.exam_title}</span>
                                        </div>
                                        <div className="flex items-center mt-1 text-xs text-gray-400">
                                            <Clock size={12} className="mr-1" />
                                            {new Date(r.created_at).toLocaleDateString()}
                                        </div>
                                    </td>
                                    <td className="py-4 text-center">
                                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800">
                                            {r.session_1_score} / 90
                                        </span>
                                    </td>
                                    <td className="py-4 text-center">
                                        <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800">
                                            {r.session_2_score} / 90
                                        </span>
                                    </td>
                                    <td className="py-4 text-right pr-4">
                                        <span className={`text-sm font-bold ${(r.total_score / r.max_score) >= 0.7 ? 'text-green-600' : 'text-red-600'
                                            }`}>
                                            {((r.total_score / r.max_score) * 100).toFixed(1)}%
                                        </span>
                                        <p className="text-xs text-gray-500 mt-0.5">{r.total_score} / {r.max_score}</p>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}
        </Card>
    );
}
