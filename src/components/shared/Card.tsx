interface CardProps {
  children: React.ReactNode;
  className?: string;
  hover?: boolean;
  accent?: boolean;
}

export function Card({ children, className = '', hover = false, accent = false }: CardProps) {
  return (
    <div
      className={`bg-white rounded-xl shadow-sm border border-gray-100 ${hover ? 'hover:shadow-lg hover:-translate-y-0.5 transition-all duration-300' : ''
        } ${accent ? 'border-l-4 border-l-shala-secondary-500' : ''} ${className}`}
    >
      {children}
    </div>
  );
}
