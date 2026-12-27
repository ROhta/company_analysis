import { useState } from 'react';
import { calcPercent, sumValues } from './utils/formatters';
import { DEFAULT_CHART_SETTINGS } from './constants/defaultSettings';
import { PLSection } from './components/PLSection';
import { BSSection } from './components/BSSection';
import { CFSection } from './components/CFSection';
import type { CompanyData, DefaultComments, GetComment } from './types/companyData';

const TABS = [
  { id: 'pl', label: '損益計算書 (P/L)', activeColor: 'bg-blue-600' },
  { id: 'bs', label: '貸借対照表 (B/S)', activeColor: 'bg-green-600' },
  { id: 'cf', label: 'C/F計算書 (C/F)', activeColor: 'bg-purple-600' },
] as const;

export const FinancialStatements = ({ companyData }: { companyData: CompanyData }) => {
  const [activeTab, setActiveTab] = useState<(typeof TABS)[number]['id']>('cf');
  const { name, code, market, period, announcementDate, pl, plComparison, bs, cf, cfComparison, chartSettings, comments } = companyData;

  const defaultComments: DefaultComments = {
    bs: {
      assets: `流動比率${calcPercent(bs.assets.現金預金 + bs.assets.その他流動資産, bs.liabilities.流動負債)}% ／ 現金比率${calcPercent(bs.assets.現金預金, sumValues(bs.assets))}%`,
      liabilities: `自己資本比率${bs.自己資本比率}%`,
    },
    cf: {
      operating: `営業CFマージン${calcPercent(cf.営業CF.value, pl.売上高.value)}% ／ 対純利益比${((cf.営業CF.value / pl.当期純利益.value) * 100).toFixed(0)}%`,
      investing: null,
      financing: null,
    },
  };

  const getComment: GetComment = (section, key) => {
    const comment: string | false | null | undefined = comments?.[section]?.[key];
    return comment === false ? null : comment ?? defaultComments[section][key];
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 p-6">
      <div className="max-w-6xl mx-auto">
        <div className="text-center mb-8">
          <h1 className="text-3xl font-bold text-gray-800 mb-2">{name}</h1>
          <p className="text-gray-600">{period} 連結財務諸表</p>
          <p className="text-sm text-gray-500 mt-1">証券コード: {code}（{market}）</p>
        </div>

        <div className="flex justify-center gap-4 mb-8 flex-wrap">
          {TABS.map(({ id, label, activeColor }) => (
            <button
              key={id}
              onClick={() => setActiveTab(id)}
              className={`px-6 py-3 rounded-lg font-semibold transition-all ${id === activeTab ? `${activeColor} text-white shadow-lg` : 'bg-white text-gray-600 hover:bg-gray-100'}`}
            >
              {label}
            </button>
          ))}
        </div>

        {activeTab === 'pl' && <PLSection pl={pl} plComparison={plComparison} settings={chartSettings?.pl ?? DEFAULT_CHART_SETTINGS.pl} />}
        {activeTab === 'bs' && <BSSection bs={bs} settings={chartSettings?.bs ?? DEFAULT_CHART_SETTINGS.bs} getComment={getComment} />}
        {activeTab === 'cf' && <CFSection cf={cf} cfComparison={cfComparison} settings={{ ...DEFAULT_CHART_SETTINGS.cf, ...chartSettings?.cf }} getComment={getComment} />}

        <div className="mt-8 text-center text-sm text-gray-500">
          <p>データ出典：{period} 有価証券報告書・決算短信</p>
          <p>決算発表日：{announcementDate}</p>
        </div>
      </div>
    </div>
  );
};
