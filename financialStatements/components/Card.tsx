import type { ReactNode } from 'react';

type CardProps = {
  title: string;
  note?: string;
  children: ReactNode;
};

export const Card = ({ title, note, children }: CardProps) => (
  <div className="bg-white rounded-xl p-6 shadow-md">
    <h2 className={`text-xl font-bold text-gray-800 ${note ? 'mb-2' : 'mb-4'}`}>{title}</h2>
    {note && <p className="text-sm text-gray-500 mb-6">{note}</p>}
    {children}
  </div>
);
