type MetricCardProps = {
  label: string;
  value: string | number;
  unit?: string;
  borderColor: string;
  textColor: string;
  yoyChange?: string | undefined;
};

export const MetricCard = ({ label, value, unit = '億円', borderColor, textColor, yoyChange }: MetricCardProps) => (
  <div className={`bg-white rounded-xl p-4 shadow-md border-l-4 ${borderColor}`}>
    <p className="text-sm text-gray-500">{label}</p>
    <p className={`text-2xl font-bold ${textColor}`}>{value}{unit}</p>
    {yoyChange && (
      <p className={`text-xs ${/^[▲-]/.test(yoyChange) ? 'text-red-500' : 'text-green-500'}`}>{yoyChange}</p>
    )}
  </div>
);
