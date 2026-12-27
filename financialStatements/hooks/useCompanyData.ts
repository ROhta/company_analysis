import { useState, useEffect } from 'react';
import type { CompanyData } from '../types/companyData';

type CompanyDataState =
  | { status: 'loading' }
  | { status: 'error'; message: string }
  | { status: 'success'; companyData: CompanyData };

/**
 * URLパラメータから企業データを読み込むカスタムフック
 */
export const useCompanyData = (): CompanyDataState => {
  const [state, setState] = useState<CompanyDataState>({ status: 'loading' });

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const dataFile = params.get('companyData');

    if (!dataFile) {
      setState({ status: 'error', message: '404: companyDataパラメータが指定されていません' });
      return;
    }

    const load = async () => {
      try {
        const response = await fetch(`${import.meta.env.BASE_URL}${dataFile}.json`);
        if (!response.ok) {
          throw new Error(`404: ${dataFile}.json が見つかりません`);
        }
        const companyData: CompanyData = await response.json();
        setState({ status: 'success', companyData });
      } catch (err) {
        setState({ status: 'error', message: err instanceof Error ? err.message : String(err) });
      }
    };
    void load();
  }, []);

  return state;
};
