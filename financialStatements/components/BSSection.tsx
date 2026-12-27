import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, type LabelProps } from 'recharts';
import { toOku, toOkuDecimal, formatOkuTick, calcPercent, sumValues } from '../utils/formatters';
import { COLORS } from '../constants/colors';
import { Card } from './Card';
import { MetricCard } from './MetricCard';
import { BreakdownPanel } from './BreakdownPanel';
import { StackedTooltip } from './ChartTooltip';
import type { AxisSettings, BalanceSheet, GetComment } from '../types/companyData';

type BSSectionProps = {
  bs: BalanceSheet;
  settings: AxisSettings;
  getComment: GetComment;
};

/** 積み上げ順（下から） */
const STACK: { name: keyof typeof COLORS.bs; hasLabel?: boolean; isTop?: boolean }[] = [
  { name: '投資その他', hasLabel: true },
  { name: '無形固定資産' },
  { name: '有形固定資産', hasLabel: true },
  { name: 'その他流動資産', hasLabel: true },
  { name: '現金預金', hasLabel: true, isTop: true },
  { name: '純資産', hasLabel: true },
  { name: '固定負債' },
  { name: '流動負債', hasLabel: true, isTop: true },
];

export const BSSection = ({ bs, settings, getComment }: BSSectionProps) => {
  const { assets, liabilities, equity } = bs;
  const values = { ...assets, ...liabilities, ...equity };
  const totalAssets = sumValues(assets);

  const renderBarLabel = (name: keyof typeof values) => (props: LabelProps) => {
    // recharts の型は文字列の座標も許すが、棒グラフのラベルには数値が渡る
    const [x, y, width, height] = [Number(props.x), Number(props.y), Number(props.width), Number(props.height)];
    if (height < 25 || !values[name]) return null;
    return (
      <text x={x + width / 2} y={y + height / 2} fill="white" textAnchor="middle" dominantBaseline="middle" fontSize={12} fontWeight="bold">
        {formatOkuTick(values[name])}
      </text>
    );
  };

  const item = (dotColor: string, label: keyof typeof values, format = toOku) =>
    ({ dotColor, label, value: format(values[label]), percent: calcPercent(values[label], totalAssets) });

  return (
    <div className="space-y-8">
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <MetricCard label="総資産" value={toOku(totalAssets)} borderColor="border-blue-500" textColor="text-blue-600" />
        <MetricCard label="負債合計" value={toOku(sumValues(liabilities))} borderColor="border-red-500" textColor="text-red-600" />
        <MetricCard label="自己資本比率" value={bs.自己資本比率} unit="%" borderColor="border-purple-500" textColor="text-purple-600" />
        <MetricCard label="純資産" value={toOku(equity.純資産)} borderColor="border-green-500" textColor="text-green-600" />
      </div>

      <Card title="貸借対照表（積み上げ図）" note="左：資産の部 ／ 右：負債・純資産の部（単位：億円）">
        <ResponsiveContainer width="100%" height={450}>
          <BarChart data={[{ side: '資産の部', ...assets }, { side: '負債・純資産の部', ...liabilities, ...equity }]} barCategoryGap="20%">
            <CartesianGrid strokeDasharray="3 3" vertical={false} />
            <XAxis dataKey="side" tick={{ fontSize: 14, fontWeight: 'bold' }} axisLine={{ stroke: '#e5e7eb' }} />
            <YAxis tickFormatter={formatOkuTick} axisLine={{ stroke: '#e5e7eb' }} {...settings} />
            <Tooltip content={StackedTooltip} />
            <Legend wrapperStyle={{ paddingTop: 20 }} iconType="square" />
            {STACK.map(({ name, hasLabel = false, isTop }) => (
              <Bar key={name} dataKey={name} stackId="stack" fill={COLORS.bs[name]} radius={isTop ? [4, 4, 0, 0] : 0} label={hasLabel && renderBarLabel(name)} />
            ))}
          </BarChart>
        </ResponsiveContainer>

        <div className="mt-6 grid md:grid-cols-2 gap-6">
          <BreakdownPanel
            title={`【資産の部】${toOku(totalAssets)}億円`}
            bgColor="bg-blue-50"
            titleColor="text-blue-700"
            items={[
              item('bg-green-500', '現金預金'),
              item('bg-lime-500', 'その他流動資産'),
              item('bg-blue-500', '有形固定資産'),
              item('bg-violet-500', '無形固定資産'),
              item('bg-cyan-500', '投資その他'),
            ]}
            comment={getComment('bs', 'assets')}
            commentColor="border-blue-200 text-blue-700"
          />
          <BreakdownPanel
            title={`【負債・純資産の部】${toOku(totalAssets)}億円`}
            bgColor="bg-red-50"
            titleColor="text-red-700"
            items={[
              item('bg-red-500', '流動負債'),
              item('bg-orange-500', '固定負債', toOkuDecimal),
              item('bg-emerald-500', '純資産'),
            ]}
            comment={getComment('bs', 'liabilities')}
            commentColor="border-green-200 text-green-700"
          />
        </div>
      </Card>
    </div>
  );
};
