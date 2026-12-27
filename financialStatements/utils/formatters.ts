// 数値フォーマット用ユーティリティ関数

/**
 * 百万円単位の値を億円単位（整数）に変換
 * @param value - 百万円単位の値
 * @returns 億円単位の値（整数）
 */
export const toOku = (value: number): string => (value / 100).toFixed(0);

/**
 * 百万円単位の値を億円単位（小数点1桁）に変換
 * @param value - 百万円単位の値
 * @returns 億円単位の値（小数点1桁）
 */
export const toOkuDecimal = (value: number): string => (value / 100).toFixed(1);

/**
 * 百万円単位の値を符号付き億円単位（小数点1桁）に変換
 * 正値は「+」、負値は「▲」を付け、絶対値で表示する。
 * 増減額（IFRS企業の運転資本増減など正負どちらも取りうる項目）の表示に使う。
 * @param value - 百万円単位の値
 * @returns 例: "+1234.5" / "▲1838.7"
 */
export const toOkuSignedDecimal = (value: number): string =>
  `${value >= 0 ? '+' : '▲'}${toOkuDecimal(Math.abs(value))}`;

/**
 * パーセンテージを計算
 * @param part - 分子
 * @param total - 分母
 * @returns パーセンテージ（小数点1桁）
 */
export const calcPercent = (part: number, total: number): string => ((part / total) * 100).toFixed(1);

/**
 * 前年同期比の表示用フォーマット判定
 * @param yoyChange - 前年同期比の文字列
 * @returns マイナスかどうか
 */
export const isNegativeChange = (yoyChange: string): boolean =>
  yoyChange.startsWith('▲') || yoyChange.startsWith('-');
