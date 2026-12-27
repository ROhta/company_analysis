import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, Cell, ComposedChart, Line, ReferenceLine } from 'recharts';
import { toOku, toOkuDecimal, toOkuSigned, formatOkuTick } from '../utils/formatters';
import { COLORS } from '../constants/colors';
import { Card } from './Card';
import { MetricCard } from './MetricCard';
import { BreakdownPanel } from './BreakdownPanel';
import { CfTooltip } from './ChartTooltip';
import type { CashFlow, CashFlowPeriod, ChartSettings, GetComment } from '../types/companyData';

type CFSectionProps = {
  cf: CashFlow;
  cfComparison: CashFlowPeriod[] | undefined;
  settings: ChartSettings['cf'];
  getComment: GetComment;
};

const FLOWS = ['営業CF', '投資CF', '財務CF'] as const;

export const CFSection = ({ cf, cfComparison, settings, getComment }: CFSectionProps) => {
  const [operating, investing, financing, free] = [cf.営業CF.value, cf.投資CF.value, cf.財務CF.value, cf.フリーCF.value];
  const { 営業CF: operatingDetails, 投資CF: investingDetails, 財務CF: financingDetails } = cf.details;
  const flows = FLOWS.map(name => ({ name, value: cf[name].value, color: COLORS.cf[name] }));
  const waterfall = [
    { name: '期首現金', value: cf.期首現金残高.value, color: COLORS.cf.期首現金 },
    ...flows,
    { name: '期末現金', value: cf.期末現金残高.value, color: COLORS.cf.期末現金 },
  ];
  const cashChange = cf.期末現金残高.value - cf.期首現金残高.value;

  return (
    <div className="space-y-8">
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <MetricCard label="営業CF" value={toOkuDecimal(operating)} borderColor="border-green-500" textColor="text-green-600" yoyChange={cf.営業CF.yoyChange} />
        <MetricCard label="投資CF" value={toOkuSigned(investing)} borderColor="border-red-500" textColor="text-red-600" yoyChange={cf.投資CF.yoyChange} />
        <MetricCard label="財務CF" value={toOkuSigned(financing)} borderColor="border-orange-500" textColor="text-orange-600" yoyChange={cf.財務CF.yoyChange} />
        <MetricCard label="フリーCF" value={toOkuSigned(free)} borderColor="border-purple-500" textColor={free >= 0 ? 'text-purple-600' : 'text-red-600'} />
      </div>

      <Card title="キャッシュフロー構成（億円）">
        <ResponsiveContainer width="100%" height={350}>
          <BarChart data={flows}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="name" tick={{ fontSize: 12 }} />
            <YAxis tickFormatter={formatOkuTick} {...settings.composition} />
            <Tooltip content={CfTooltip} />
            <ReferenceLine y={0} stroke="#374151" strokeWidth={1} />
            <ReferenceLine
              y={free}
              stroke={COLORS.cf.フリーCF}
              strokeWidth={3}
              strokeDasharray="8 4"
              label={{ value: `フリーCF: ${toOkuDecimal(free)}億円`, position: 'right', fill: COLORS.cf.フリーCF, fontSize: 12, fontWeight: 'bold' }}
            />
            <Bar dataKey="value" radius={[8, 8, 0, 0]}>
              {flows.map(({ name, color }) => <Cell key={name} fill={color} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
        <div className="flex justify-center gap-6 mt-4">
          {flows.map(({ name, color }) => (
            <div key={name} className="flex items-center gap-2"><span className="w-3 h-3 rounded" style={{ background: color }}></span><span className="text-sm">{name}</span></div>
          ))}
          <div className="flex items-center gap-2"><span className="w-6 h-0.5 bg-purple-500" style={{ borderTop: '3px dashed #8b5cf6' }}></span><span className="text-sm">フリーCF（営業CF+投資CF）</span></div>
        </div>
      </Card>

      <Card title="現金増減フロー（億円）">
        <ResponsiveContainer width="100%" height={350}>
          <BarChart data={waterfall}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="name" tick={{ fontSize: 12 }} />
            <YAxis tickFormatter={formatOkuTick} {...settings.waterfall} />
            <Tooltip formatter={v => [`${toOkuDecimal(Number(v))}億円`, '金額']} labelStyle={{ fontWeight: 'bold' }} />
            <ReferenceLine y={0} stroke="#374151" strokeWidth={2} />
            <Bar dataKey="value" radius={[4, 4, 4, 4]}>
              {waterfall.map(({ name, color }) => <Cell key={name} fill={color} />)}
            </Bar>
          </BarChart>
        </ResponsiveContainer>

        <div className="text-center text-gray-500 text-sm mt-4 p-3 bg-gray-50 rounded-lg">
          <span className="font-semibold">現金増減:</span> {cashChange >= 0 ? '+' : ''}{toOkuDecimal(cashChange)}億円
          <span className="mx-2">|</span>
          <span className="text-green-600">営業CF {toOkuDecimal(operating)}億</span>
          <span className="mx-1">+</span>
          <span className="text-red-600">投資CF {toOkuDecimal(investing)}億</span>
          <span className="mx-1">+</span>
          <span className="text-orange-600">財務CF {toOkuDecimal(financing)}億</span>
          <span className="mx-1">=</span>
          <span className="font-bold">{toOkuDecimal(operating + investing + financing)}億</span>
        </div>
      </Card>

      {cfComparison && cfComparison.length > 0 && (
        <Card title={`${cfComparison.length}期キャッシュフロー比較（億円）`}>
          <ResponsiveContainer width="100%" height={350}>
            <ComposedChart data={cfComparison}>
              <CartesianGrid strokeDasharray="3 3" />
              <XAxis dataKey="period" />
              <YAxis tickFormatter={formatOkuTick} {...settings.comparison} />
              <Tooltip formatter={v => `${toOkuDecimal(Number(v))}億円`} />
              <Legend />
              <ReferenceLine y={0} stroke="#374151" strokeWidth={1} />
              {flows.map(({ name, color }) => <Bar key={name} dataKey={name} fill={color} radius={[4, 4, 0, 0]} />)}
              <Line type="monotone" dataKey="フリーCF" stroke={COLORS.cf.フリーCF} strokeWidth={3} strokeDasharray="8 4" dot={{ fill: COLORS.cf.フリーCF, strokeWidth: 2, r: 6 }} />
              <Line type="monotone" dataKey="期末現金" stroke={COLORS.cf.期末現金} strokeWidth={3} dot={{ fill: COLORS.cf.期末現金, strokeWidth: 2, r: 6 }} />
            </ComposedChart>
          </ResponsiveContainer>
        </Card>
      )}

      <Card title="キャッシュフロー内訳">
        <div className="grid md:grid-cols-3 gap-6">
          <BreakdownPanel
            title={`営業CF ${toOkuDecimal(operating)}億円`}
            bgColor="bg-green-50"
            titleColor="text-green-700"
            items={[
              { dotColor: 'bg-green-500', label: '税前利益', value: toOku(operatingDetails.税前利益) },
              { dotColor: 'bg-green-400', label: '減価償却費', value: `+${toOku(operatingDetails.減価償却費)}` },
              { dotColor: 'bg-green-300', label: '運転資本増減等', value: toOkuSigned(operatingDetails.運転資本増減, '+') },
            ]}
            comment={getComment('cf', 'operating')}
            commentColor="border-green-200 text-green-700"
          />
          <BreakdownPanel
            title={`投資CF ${toOkuDecimal(investing)}億円`}
            bgColor="bg-red-50"
            titleColor="text-red-700"
            items={[
              { dotColor: 'bg-red-500', label: '子会社株式取得', value: toOkuDecimal(investingDetails.子会社株式取得) },
              { dotColor: 'bg-red-400', label: '有形固定資産取得', value: toOkuDecimal(investingDetails.有形固定資産取得) },
              ...(investingDetails.その他 === undefined ? [] : [{ dotColor: 'bg-red-300', label: 'その他', value: toOkuDecimal(investingDetails.その他) }]),
            ]}
            comment={getComment('cf', 'investing')}
            commentColor="border-red-200 text-red-700"
          />
          <BreakdownPanel
            title={`財務CF ${toOkuDecimal(financing)}億円`}
            bgColor="bg-orange-50"
            titleColor="text-orange-700"
            items={[
              { dotColor: 'bg-orange-500', label: '配当金支払', value: toOkuDecimal(financingDetails.配当金支払) },
              { dotColor: 'bg-orange-400', label: 'その他', value: toOkuDecimal(financingDetails.その他) },
            ]}
            comment={getComment('cf', 'financing')}
            commentColor="border-orange-200 text-orange-700"
          />
        </div>
      </Card>
    </div>
  );
};
