import React from 'react';
import { clsx } from 'clsx';

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: 'normal' | 'warning' | 'critical' | 'info' | 'purple' | 'neutral';
  size?: 'sm' | 'md';
}

export const Badge: React.FC<BadgeProps> = ({
  children,
  variant = 'normal',
  size = 'md',
  className,
  ...props
}) => {
  const sizeClasses = {
    sm: 'text-[10px] px-2 py-0.5 font-medium',
    md: 'text-xs px-2.5 py-1 font-semibold',
  };

  const variantClasses = {
    normal: 'bg-accent-green/15 text-accent-green border border-accent-green/30',
    warning: 'bg-accent-amber/15 text-accent-amber border border-accent-amber/30',
    critical: 'bg-accent-red/15 text-accent-red border border-accent-red/30',
    info: 'bg-accent-teal/15 text-accent-teal border border-accent-teal/30',
    purple: 'bg-accent-purple/15 text-accent-purple border border-accent-purple/30',
    neutral: 'bg-slate-700/40 text-text-secondary border border-slate-600/40',
  };

  return (
    <span
      className={clsx(
        'inline-flex items-center gap-1.5 rounded-full uppercase tracking-wider',
        sizeClasses[size],
        variantClasses[variant],
        className
      )}
      {...props}
    >
      {children}
    </span>
  );
};
