import { useState, useEffect } from 'react';
import type { CompanyData } from '../types/companyData';

type CompanyDataState =
  | { status: 'loading' }
  | { status: 'error'; message: string }
  | { status: 'success'; companyData: CompanyData };

const load = async (): Promise<CompanyData> => {
  const dataFile = new URLSearchParams(window.location.search).get('companyData');
  if (!dataFile) throw new Error('404: companyDataパラメータが指定されていません');
  const response = await fetch(`${import.meta.env.BASE_URL}${dataFile}.json`);
  if (!response.ok) throw new Error(`404: ${dataFile}.json が見つかりません`);
  return response.json();
};

export const useCompanyData = (): CompanyDataState => {
  const [state, setState] = useState<CompanyDataState>({ status: 'loading' });

  useEffect(() => {
    load().then(
      companyData => setState({ status: 'success', companyData }),
      (err: unknown) => setState({ status: 'error', message: err instanceof Error ? err.message : String(err) }),
    );
  }, []);

  return state;
};
