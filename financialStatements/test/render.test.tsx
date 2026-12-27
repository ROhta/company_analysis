// react、react-is、recharts の版が噛み合わないとビルドは通ってもチャートが消えるため、描画されることを確かめる。
// jsdom では棒の数がブラウザと異なり、折れ線と棒の塗りは描画されないので、種別ごとの有無だけを見る。
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { describe, it, expect, afterEach } from 'vite-plus/test';
import { render, screen, fireEvent, cleanup } from '@testing-library/react';
import { FinancialStatements } from '../financialStatements';
import type { CompanyData } from '../types/companyData';

const companyData: CompanyData = JSON.parse(
  readFileSync(join(import.meta.dirname, '../public/kakiyasu2026.json'), 'utf8'),
);

const renderApp = () => render(<FinancialStatements companyData={companyData} />);

const count = (container: HTMLElement, selector: string) => container.querySelectorAll(selector).length;

const expectChartsRendered = (container: HTMLElement, tabLabel: string) => {
  expect(count(container, '.recharts-surface'), `${tabLabel}: surface`).toBeGreaterThan(0);
  expect(count(container, '.recharts-bar-rectangle'), `${tabLabel}: bar`).toBeGreaterThan(0);
  expect(count(container, '.recharts-cartesian-axis'), `${tabLabel}: axis`).toBeGreaterThan(0);
};

afterEach(cleanup);

describe('FinancialStatements のチャート描画', () => {
  it('3 タブすべてでチャートが描画され、C/F では ReferenceLine も出る', () => {
    const { container } = renderApp();
    const clickTab = (name: string) => fireEvent.click(screen.getByRole('button', { name }));

    expectChartsRendered(container, 'C/F（既定）');
    expect(count(container, '.recharts-reference-line')).toBeGreaterThan(0);

    clickTab('損益計算書 (P/L)');
    expectChartsRendered(container, 'P/L');
    expect(count(container, '.recharts-reference-line')).toBe(0);

    clickTab('貸借対照表 (B/S)');
    expectChartsRendered(container, 'B/S');

    clickTab('C/F計算書 (C/F)');
    expectChartsRendered(container, 'C/F（復帰）');
    expect(count(container, '.recharts-reference-line')).toBeGreaterThan(0);
  });

  it('企業名の見出しが表示される', () => {
    renderApp();

    expect(screen.getByRole('heading', { name: companyData.name })).toBeTruthy();
  });
});
