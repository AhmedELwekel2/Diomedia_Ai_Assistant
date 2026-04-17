interface ButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: 'primary' | 'secondary' | 'outline' | 'ghost';
  size?: 'sm' | 'md' | 'lg';
  children: React.ReactNode;
}

export function Button({
  variant = 'primary',
  size = 'md',
  children,
  className = '',
  ...props
}: ButtonProps) {
  const baseStyles = 'rounded-lg font-semibold transition-all duration-200 disabled:opacity-50 disabled:cursor-not-allowed inline-flex items-center justify-center';

  const variants = {
    primary: 'bg-shala-secondary-500 text-shala-primary-950 hover:bg-shala-secondary-400 shadow-sm hover:shadow-md active:bg-shala-secondary-600',
    secondary: 'bg-shala-primary-800 text-white hover:bg-shala-primary-700 shadow-sm hover:shadow-md',
    outline: 'border-2 border-shala-primary-800 text-shala-primary-800 hover:bg-shala-primary-800 hover:text-white',
    ghost: 'text-shala-primary-800 hover:bg-shala-primary-50',
  };

  const sizes = {
    sm: 'px-3 py-1.5 text-sm',
    md: 'px-4 py-2 text-base',
    lg: 'px-6 py-3 text-lg',
  };

  return (
    <button
      className={`${baseStyles} ${variants[variant]} ${sizes[size]} ${className}`}
      {...props}
    >
      {children}
    </button>
  );
}
