import React from 'react';

interface AirflowPinwheelLogoProps {
  className?: string;
}

export const AirflowPinwheelLogo: React.FC<AirflowPinwheelLogoProps> = ({
  className = 'w-6 h-6',
}) => {
  return (
    <svg
      viewBox="0 0 100 100"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-label="Apache Airflow Logo"
    >
      {/* Top Left Teal Petal */}
      <path
        d="M50 50 C50 22 25 10 15 25 C5 40 25 50 50 50 Z"
        fill="#06B6D4"
      />
      {/* Top Right Sky Blue Petal */}
      <path
        d="M50 50 C78 50 90 25 75 15 C60 5 50 25 50 50 Z"
        fill="#38BDF8"
      />
      {/* Bottom Right Coral/Red Petal */}
      <path
        d="M50 50 C50 78 75 90 85 75 C95 60 75 50 50 50 Z"
        fill="#EF4444"
      />
      {/* Bottom Left Emerald Green Petal */}
      <path
        d="M50 50 C22 50 10 75 25 85 C40 95 50 75 50 50 Z"
        fill="#10B981"
      />
    </svg>
  );
};
