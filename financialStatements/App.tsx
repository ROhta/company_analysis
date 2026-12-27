import { useCompanyData } from './hooks/useCompanyData';
import { FinancialStatements } from './financialStatements';

export default function App() {
  const state = useCompanyData();
  if (state.status === 'success') return <FinancialStatements companyData={state.companyData} />;

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-blue-50 flex items-center justify-center">
      {state.status === 'loading'
        ? <div className="text-xl text-gray-600">読み込み中...</div>
        : <div className="text-xl text-red-600">エラー: {state.message}</div>}
    </div>
  );
}
