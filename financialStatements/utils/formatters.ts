// 引数の金額はすべて百万円単位

export const toOku = (value: number): string => (value / 100).toFixed(0);

export const toOkuDecimal = (value: number): string => (value / 100).toFixed(1);

/** 負値は「▲」と絶対値で表す */
export const toOkuSigned = (value: number, plus = ''): string =>
  `${value >= 0 ? plus : '▲'}${toOkuDecimal(Math.abs(value))}`;

export const formatOkuTick = (value: number): string => `${toOku(value)}億`;

export const calcPercent = (part: number, total: number): string => ((part / total) * 100).toFixed(1);

export const sumValues = (values: Record<string, number>): number =>
  Object.values(values).reduce((sum, value) => sum + value, 0);
