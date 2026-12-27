import type { ReactNode } from 'react';
import type { TooltipContentProps } from 'recharts';
import { toOkuDecimal } from '../utils/formatters';

type Payload = TooltipContentProps['payload'];

const createTooltip = (renderBody: (payload: Payload) => ReactNode) =>
  ({ active, payload, label }: TooltipContentProps) =>
    active && payload.length > 0 && (
      <div className="bg-white p-3 border border-gray-200 rounded-lg shadow-lg">
        <p className="font-semibold text-gray-800">{label}</p>
        {renderBody(payload)}
      </div>
    );

export const PlTooltip = createTooltip(([entry]) => (
  <p style={{ color: entry?.fill }} className="text-sm">{toOkuDecimal(Number(entry?.value))}億円</p>
));

export const CfTooltip = createTooltip(([entry]) => {
  const value = Number(entry?.value);
  return <p className="text-sm" style={{ color: value >= 0 ? '#22c55e' : '#ef4444' }}>{toOkuDecimal(value)}億円</p>;
});

export const StackedTooltip = createTooltip(payload => (
  <div className="mt-2">
    {/* グラフの上から順に並べる */}
    {payload.toReversed().filter(entry => Number(entry.value) > 0).map(entry => (
      <p key={entry.name} style={{ color: entry.fill }} className="text-sm">
        {entry.name}: {toOkuDecimal(Number(entry.value))}億円
      </p>
    ))}
    <p className="text-gray-600 font-semibold mt-2 pt-2 border-t">
      合計: {toOkuDecimal(payload.reduce((sum, entry) => sum + Number(entry.value ?? 0), 0))}億円
    </p>
  </div>
));
