import { useState, useEffect } from 'react';

/**
 * URLパラメータから企業データを読み込むカスタムフック
 * @returns {{ companyData: object|null, loading: boolean, error: string|null }}
 */
export const useCompanyData = () => {
  const [companyData, setCompanyData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    const dataFile = params.get('companyData');

    if (!dataFile) {
      setError('404: companyDataパラメータが指定されていません');
      setLoading(false);
      return;
    }

    const load = async () => {
      try {
        const response = await fetch(`${import.meta.env.BASE_URL}${dataFile}.json`);
        if (!response.ok) {
          throw new Error(`404: ${dataFile}.json が見つかりません`);
        }
        setCompanyData(await response.json());
      } catch (err) {
        setError(err.message);
      } finally {
        setLoading(false);
      }
    };
    void load();
  }, []);

  return { companyData, loading, error };
};
