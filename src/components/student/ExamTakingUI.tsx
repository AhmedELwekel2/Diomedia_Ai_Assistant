import { useState, useEffect } from 'react';
import { ArrowLeft, Clock, CheckCircle2, AlertTriangle, BookOpen } from 'lucide-react';
import { Button } from '../shared/Button';
import { API_BASE_URL } from '../../apiConfig';
import { Card } from '../shared/Card';
import { AIExplanationPopup } from '../shared/AIExplanationPopup';
import { MessageSquareText, Sparkles } from 'lucide-react';

interface Exam {
    id: number;
    title: string;
    status: string;
    created_at: string;
}

interface Question {
    id: number;
    topic: string;
    text: string;
    options: string[];
}

interface ExamTakingUIProps {
    onBack: () => void;
}

export function ExamTakingUI({ onBack }: ExamTakingUIProps) {
    const [exams, setExams] = useState<Exam[]>([]);
    const [activeExamId, setActiveExamId] = useState<number | null>(null);
    const [questions, setQuestions] = useState<Question[]>([]);

    // Session State
    const [currentSession, setCurrentSession] = useState<1 | 2>(1);
    const [answersSession1, setAnswersSession1] = useState<Record<number, number>>({});
    const [answersSession2, setAnswersSession2] = useState<Record<number, number>>({});
    const [timeLeft, setTimeLeft] = useState(2 * 60 * 60 + 15 * 60); // 2 hours 15 mins in seconds
    const [isSubmitting, setIsSubmitting] = useState(false);
    const [scoreData, setScoreData] = useState<any>(null);
    const [isBreakActive, setIsBreakActive] = useState(false);
    const [isReviewMode, setIsReviewMode] = useState(false);

    // AI Popup State
    const [aiPopupOpen, setAiPopupOpen] = useState(false);
    const [activeQuestionForAI, setActiveQuestionForAI] = useState<any>(null);

    // Pagination
    const [currentPage, setCurrentPage] = useState(0);
    const questionsPerPage = 10;

    useEffect(() => {
        fetchExams();
    }, []);

    useEffect(() => {
        if (activeExamId && !scoreData && !isBreakActive && !isReviewMode) {
            saveProgress();
        }
    }, [answersSession1, answersSession2, currentSession]);

    useEffect(() => {
        let timer: any;
        if (activeExamId && !scoreData && timeLeft > 0 && !isBreakActive && !isReviewMode) {
            timer = setInterval(() => setTimeLeft((prev) => prev - 1), 1000);
        } else if (timeLeft === 0 && !scoreData && !isReviewMode) {
            handleTimeUp();
        }
        return () => clearInterval(timer);
    }, [activeExamId, scoreData, timeLeft, isBreakActive, isReviewMode]);

    const fetchExams = async () => {
        try {
            const token = localStorage.getItem('shala_token');
            const response = await fetch(`${API_BASE_URL}/api/quiz/exams`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            if (response.ok) {
                const data = await response.json();
                setExams(data);
            }
        } catch (err) {
            console.error(err);
        }
    };

    const startExam = async (examId: number) => {
        try {
            const token = localStorage.getItem('shala_token');
            // Check for existing session
            const sessionResp = await fetch(`${API_BASE_URL}/api/quiz/exams/${examId}/session`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            let existingSession = null;
            if (sessionResp.ok) {
                existingSession = await sessionResp.json();
            }

            const response = await fetch(`${API_BASE_URL}/api/quiz/exams/${examId}`, {
                headers: { 'Authorization': `Bearer ${token}` }
            });
            
            if (response.ok) {
                const data = await response.json();
                setQuestions(data.questions || []);
                setActiveExamId(examId);

                if (existingSession) {
                    setAnswersSession1(existingSession.session_1_answers || {});
                    setAnswersSession2(existingSession.session_2_answers || {});
                    // Force session 2 if session 1 was marked done
                    const resumedSession = existingSession.status === 'session1_done' ? 2 : (existingSession.current_session || 1);
                    setCurrentSession(resumedSession as 1 | 2);
                    if (existingSession.status === 'session1_done') {
                        setIsBreakActive(true);
                    }
                    // For resume, we approximate time or use a standard reset (simplification)
                    setTimeLeft(2 * 60 * 60 + 15 * 60);
                } else {
                    // Initialize new session on backend
                    await fetch(`${API_BASE_URL}/api/quiz/exams/${examId}/start`, {
                        method: 'POST',
                        headers: { 'Authorization': `Bearer ${token}` }
                    });
                    setCurrentSession(1);
                    setAnswersSession1({});
                    setAnswersSession2({});
                    setTimeLeft(2 * 60 * 60 + 15 * 60);
                    setIsBreakActive(false);
                }
                
                setCurrentPage(0);
                setScoreData(null);
                setIsReviewMode(false);
            }
        } catch (err) {
            console.error(err);
            alert("Failed to load exam details.");
        }
    };

    const saveProgress = async () => {
        if (!activeExamId || isReviewMode) return;
        try {
            const token = localStorage.getItem('shala_token');
            await fetch(`${API_BASE_URL}/api/quiz/exams/${activeExamId}/save`, {
                method: 'PUT',
                headers: { 
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}` 
                },
                body: JSON.stringify({
                    current_session: currentSession,
                    session_1_answers: answersSession1,
                    session_2_answers: answersSession2,
                    status: isBreakActive ? 'session1_done' : 'in_progress'
                })
            });
        } catch (err) {
            console.error('Failed to save progress:', err);
        }
    };

    const handleTimeUp = () => {
        alert("Time is up for this session!");
        if (currentSession === 1) {
            finishSession1();
        } else {
            submitFinalExam();
        }
    };

    const finishSession1 = async () => {
        if (!confirm('Are you sure you want to finish Session 1? You cannot return to these 90 questions.')) return;
        
        setIsBreakActive(true);
        setCurrentSession(2); // Immediately advance state
        
        // Save to backend immediately with explicit status
        try {
            const token = localStorage.getItem('shala_token');
            await fetch(`${API_BASE_URL}/api/quiz/exams/${activeExamId}/save`, {
                method: 'PUT',
                headers: { 
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}` 
                },
                body: JSON.stringify({
                    current_session: 2,
                    session_1_answers: answersSession1,
                    session_2_answers: answersSession2,
                    status: 'session1_done'
                })
            });
        } catch (err) {
            console.error('Failed to save session exit:', err);
        }
        
        window.scrollTo(0, 0);
    };

    const startSession2 = () => {
        setIsBreakActive(false);
        setCurrentSession(2);
        setCurrentPage(0);
        setTimeLeft(2 * 60 * 60 + 15 * 60); // Reset timer for Session 2
        window.scrollTo(0, 0);
    };

    const submitFinalExam = async () => {
        if (timeLeft > 0 && !confirm('Are you sure you want to completely finish and submit the exam?')) return;
        setIsSubmitting(true);

        // In a real secure app, grading happens on the backend.
        // For now, the GET /exams/{id} includes correct_answer so we grade it here mimicking frontend evaluation.
        let score1 = 0;
        let score2 = 0;

        questions.slice(0, 90).forEach((q: any) => {
            if (answersSession1[q.id] === q.correct_answer) score1++;
        });

        questions.slice(90, 180).forEach((q: any) => {
            if (answersSession2[q.id] === q.correct_answer) score2++;
        });

        try {
            const token = localStorage.getItem('shala_token');
            const response = await fetch(`${API_BASE_URL}/api/quiz/exams/${activeExamId}/submit`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${token}`
                },
                body: JSON.stringify({
                    score: score1 + score2,
                    session_1_score: score1,
                    session_2_score: score2,
                    answers: { ...answersSession1, ...answersSession2 }
                })
            });
            if (response.ok) {
                console.log('--- SUCCESS: Exam score submitted ---');
                setScoreData({
                    session1: score1,
                    session2: score2,
                    total: score1 + score2,
                    answers: { ...answersSession1, ...answersSession2 }
                });
            } else {
                const errorText = await response.text();
                console.error('--- ERROR: Exam submission failed ---', errorText);
                alert(`Failed to save your score: ${errorText || 'Server Error'}`);
            }
        } catch (err) {
            console.error(err);
            alert('Error submitting score.');
        } finally {
            setIsSubmitting(false);
        }
    };

    const handleAnswerSelect = (questionId: number, optionIndex: number) => {
        if (currentSession === 1) {
            setAnswersSession1(prev => ({ ...prev, [questionId]: optionIndex }));
        } else {
            setAnswersSession2(prev => ({ ...prev, [questionId]: optionIndex }));
        }
    };

    const formatTime = (seconds: number) => {
        const h = Math.floor(seconds / 3600);
        const m = Math.floor((seconds % 3600) / 60);
        const s = seconds % 60;
        return `${h}h ${m}m ${s.toString().padStart(2, '0')}s`;
    };

    if (!activeExamId) {
        return (
            <div className="flex-1 overflow-y-auto p-4 lg:p-8 bg-slate-50 relative z-0">
                <button onClick={onBack} className="flex items-center text-sm font-medium text-gray-500 hover:text-gray-800 mb-6 transition-colors">
                    <ArrowLeft size={16} className="mr-2" /> Back to Dashboard
                </button>
                <h2 className="text-2xl font-bold text-shala-primary-950 mb-2">Available Mock Exams</h2>
                <p className="text-gray-500 mb-8">Full simulated CFA exams strictly adhering to 2026 weights. 180 questions over two 2h 15m sessions.</p>

                {exams.length === 0 ? (
                    <div className="text-center py-10">
                        <BookOpen className="mx-auto text-gray-300 mb-4" size={48} />
                        <p className="text-gray-500">No mock exams are currently published.</p>
                    </div>
                ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 relative z-0">
                        {exams.map(exam => (
                            <Card key={exam.id} className="p-6 relative z-0">
                                <h3 className="font-bold text-lg text-gray-900 mb-2">{exam.title}</h3>
                                <div className="flex items-center text-sm text-gray-500 mb-4">
                                    <Clock size={14} className="mr-1" />
                                    Published {new Date(exam.created_at).toLocaleDateString()}
                                </div>
                                <Button className="w-full" onClick={() => startExam(exam.id)}>Start Exam</Button>
                            </Card>
                        ))}
                    </div>
                )}
            </div>
        );
    }

    if (scoreData && !isReviewMode) {
        return (
            <div className="flex-1 overflow-y-auto p-4 lg:p-8 bg-slate-50 flex items-center justify-center relative z-0">
                <Card className="max-w-xl w-full p-8 text-center relative z-0">
                    <div className="w-20 h-20 bg-green-100 rounded-full flex items-center justify-center mx-auto mb-6">
                        <CheckCircle2 size={40} className="text-green-600" />
                    </div>
                    <h2 className="text-3xl font-bold text-gray-900 mb-2">Exam Completed</h2>
                    <p className="text-gray-500 mb-8">Your results have been securely saved.</p>

                    <div className="grid grid-cols-2 gap-4 mb-8">
                        <div className="bg-gray-50 p-4 rounded-xl">
                            <p className="text-sm text-gray-500 font-medium">Session 1</p>
                            <p className="text-2xl font-bold text-gray-900">{scoreData.session1} <span className="text-sm font-normal text-gray-500">/ 90</span></p>
                        </div>
                        <div className="bg-gray-50 p-4 rounded-xl">
                            <p className="text-sm text-gray-500 font-medium">Session 2</p>
                            <p className="text-2xl font-bold text-gray-900">{scoreData.session2} <span className="text-sm font-normal text-gray-500">/ 90</span></p>
                        </div>
                        <div className="col-span-2 bg-blue-50 border border-blue-100 p-6 rounded-xl">
                            <p className="text-sm text-blue-600 font-medium uppercase tracking-wider mb-1">Final Total Score</p>
                            <p className="text-4xl font-bold text-blue-900">{scoreData.total} <span className="text-lg font-normal text-blue-700">/ 180</span></p>
                            <p className="text-sm text-blue-700 mt-2 font-medium">
                                {((scoreData.total / 180) * 100).toFixed(1)}% Accuracy
                            </p>
                        </div>
                    </div>

                    <div className="flex flex-col sm:flex-row gap-4 mt-6">
                        <Button onClick={() => setIsReviewMode(true)} className="flex-1" variant="outline">
                            Review Questions & Answers
                        </Button>
                        <Button onClick={() => { setActiveExamId(null); setScoreData(null); setIsReviewMode(false); }} className="flex-1" size="lg">
                            Return to Exam List
                        </Button>
                    </div>
                </Card>
            </div>
        );
    }

    if (isBreakActive) {
        return (
            <div className="flex-1 overflow-y-auto p-4 lg:p-8 bg-slate-50 flex items-center justify-center relative z-0">
                <Card className="max-w-2xl w-full p-8 text-center relative z-0 shadow-xl border-shala-primary-100">
                    <div className="w-20 h-20 bg-shala-primary-100 rounded-full flex items-center justify-center mx-auto mb-6">
                        <Clock size={40} className="text-shala-primary-700" />
                    </div>
                    <h2 className="text-3xl font-bold text-gray-900 mb-2">First Session Complete</h2>
                    <p className="text-gray-600 mb-8 max-w-md mx-auto">
                        You have successfully finished the first 90 questions. You can take a break now and come back later to start Session 2. Your progress is saved.
                    </p>

                    <div className="bg-shala-primary-50 p-6 rounded-2xl mb-8 border border-shala-primary-100 flex items-center justify-between text-left">
                        <div>
                            <p className="text-shala-primary-800 font-bold">Session 2</p>
                            <p className="text-sm text-shala-primary-600">Remaining: 90 Questions (2h 15m)</p>
                        </div>
                        <Button onClick={startSession2} size="lg">
                            Start Session 2 Now
                        </Button>
                    </div>

                    <Button variant="outline" onClick={() => { setActiveExamId(null); setIsBreakActive(false); }} className="w-full">
                        Return to Dashboard (Finish Later)
                    </Button>
                </Card>
            </div>
        );
    }

    const currentQuestionsSet = currentSession === 1 ? questions.slice(0, 90) : questions.slice(90, 180);
    const paginatedQuestions = currentQuestionsSet.slice(currentPage * questionsPerPage, (currentPage + 1) * questionsPerPage);
    const totalPages = Math.ceil(90 / questionsPerPage);

    return (
        <div className="flex-1 flex flex-col bg-slate-50 relative z-0">
            <div className="bg-white border-b border-gray-200 px-6 py-4 flex items-center justify-between sticky top-0 z-10 shadow-sm">
                <div>
                    <h2 className="font-bold text-lg text-gray-900">
                        {exams.find(e => e.id === activeExamId)?.title} - Session {currentSession}
                    </h2>
                    <p className="text-sm text-gray-500">Questions 1-90</p>
                </div>
                <div className="flex items-center space-x-6">
                    <div className="flex items-center text-orange-600 bg-orange-50 px-3 py-1.5 rounded-full font-medium">
                        <Clock size={16} className="mr-2" />
                        {formatTime(timeLeft)}
                    </div>
                    {currentSession === 1 ? (
                        <Button onClick={finishSession1} variant="primary">Submit Session 1</Button>
                    ) : (
                        <Button onClick={submitFinalExam} variant="primary" disabled={isSubmitting}>
                            {isSubmitting ? 'Submitting...' : 'Submit Full Exam'}
                        </Button>
                    )}
                </div>
            </div>

            <div className="flex-1 overflow-y-auto p-4 lg:p-8 space-y-6 relative z-0">
                {paginatedQuestions.map((q, idx) => {
                    const absoluteIndex = (currentPage * questionsPerPage) + idx + 1;
                    const selectedAnswer = scoreData 
                        ? scoreData.answers[q.id] 
                        : currentSession === 1 ? answersSession1[q.id] : answersSession2[q.id];
                    const isCorrect = scoreData && selectedAnswer === (q as any).correct_answer;

                    return (
                        <Card key={q.id} className={`p-6 relative z-0 transition-all ${isReviewMode ? (isCorrect ? 'border-green-200 bg-green-50/20' : 'border-red-200 bg-red-50/20') : ''}`}>
                            <div className="flex justify-between items-start mb-4">
                                <span className={`text-xs font-semibold px-2 py-1 rounded ${
                                    isReviewMode 
                                        ? (isCorrect ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800')
                                        : 'bg-blue-100 text-blue-800'
                                }`}>
                                    Q{absoluteIndex} - {q.topic} {isReviewMode && (isCorrect ? '(Correct)' : '(Incorrect)')}
                                </span>
                                {selectedAnswer === undefined && !isReviewMode && (
                                    <span className="text-amber-500"><AlertTriangle size={16} /></span>
                                )}
                            </div>
                            <p className="font-medium text-gray-900 mb-5 text-base lg:text-lg">{q.text}</p>

                            <div className="space-y-3">
                                {q.options.map((opt, oIdx) => {
                                    const isThisCorrect = isReviewMode && oIdx === (q as any).correct_answer;
                                    const isThisSelected = selectedAnswer === oIdx;

                                    return (
                                        <button
                                            key={oIdx}
                                            disabled={isReviewMode}
                                            onClick={() => handleAnswerSelect(q.id, oIdx)}
                                            className={`w-full text-left p-4 rounded-xl border text-sm transition-all flex items-center justify-between ${
                                                isThisSelected
                                                    ? (isReviewMode 
                                                        ? (isThisCorrect ? 'bg-green-100 border-green-500 text-green-900' : 'bg-red-100 border-red-500 text-red-900')
                                                        : 'bg-shala-secondary-50 border-shala-secondary-500 text-shala-secondary-900 ring-1 ring-shala-secondary-500 shadow-sm relative z-0')
                                                    : (isThisCorrect 
                                                        ? 'bg-green-100 border-green-500 text-green-900'
                                                        : 'border-gray-200 hover:border-shala-secondary-300 hover:bg-gray-50 relative z-0')
                                            }`}
                                        >
                                            <div className="flex items-center">
                                                <span className="inline-block w-6 font-medium text-gray-400 mr-2">{String.fromCharCode(65 + oIdx)}.</span>
                                                <span className={isThisSelected || isThisCorrect ? 'font-medium' : ''}>{opt}</span>
                                            </div>
                                            {isReviewMode && isThisSelected && (
                                                isThisCorrect ? <CheckCircle2 size={18} className="text-green-600" /> : <AlertTriangle size={18} className="text-red-600" />
                                            )}
                                        </button>
                                    );
                                })}
                            </div>

                            {isReviewMode && (
                                <div className="mt-6 pt-6 border-t border-gray-200 animate-in fade-in slide-in-from-top-2 duration-300">
                                    <div className="flex items-start justify-between">
                                        <div className="flex-1">
                                            <h4 className="text-sm font-bold text-shala-primary-950 flex items-center mb-2">
                                                <Sparkles className="text-shala-secondary-500 mr-2" size={16} />
                                                Explanation
                                            </h4>
                                            <p className="text-sm text-shala-primary-800 bg-shala-primary-50 p-4 rounded-xl border border-shala-primary-100 italic">
                                                {(q as any).explanation}
                                            </p>
                                        </div>
                                        <Button 
                                            size="sm" 
                                            variant="secondary" 
                                            className="ml-4 flex-shrink-0"
                                            onClick={() => {
                                                setActiveQuestionForAI({
                                                    question_text: q.text,
                                                    options: q.options,
                                                    student_answer: selectedAnswer,
                                                    correct_answer: (q as any).correct_answer,
                                                    explanation: (q as any).explanation
                                                });
                                                setAiPopupOpen(true);
                                            }}
                                        >
                                            <MessageSquareText size={16} className="mr-2" />
                                            Ask AI
                                        </Button>
                                    </div>
                                </div>
                            )}
                        </Card>
                    );
                })}

                <div className="flex justify-between items-center py-6 border-t border-gray-200 mt-8 relative z-0">
                    <Button
                        variant="outline"
                        disabled={currentPage === 0}
                        onClick={() => { window.scrollTo(0, 0); setCurrentPage(p => p - 1); }}
                    >
                        Previous Page
                    </Button>
                    <span className="text-sm font-medium text-gray-500">
                        Page {currentPage + 1} of {isReviewMode ? Math.ceil(questions.length / questionsPerPage) : totalPages}
                    </span>
                    <Button
                        variant="outline"
                        disabled={currentPage === (isReviewMode ? Math.ceil(questions.length / questionsPerPage) - 1 : totalPages - 1)}
                        onClick={() => { window.scrollTo(0, 0); setCurrentPage(p => p + 1); }}
                    >
                        Next Page
                    </Button>
                </div>
            </div>

            {/* AI Explanation Chat Popup */}
            {activeQuestionForAI && (
                <AIExplanationPopup 
                    isOpen={aiPopupOpen} 
                    onClose={() => setAiPopupOpen(false)}
                    questionContext={activeQuestionForAI}
                />
            )}
        </div>
    );
}
