// public/*.json（企業データ）の型。金額の単位はすべて百万円。

/** 金額。前年同期比は主要項目だけが持つ */
export type Amount = {
  value: number;
  /** 例: "+21.2%" / "▲3.4%" */
  yoyChange?: string;
};

/** グラフの Y 軸設定 */
export type AxisSettings = {
  domain: [min: number, max: number];
  ticks: number[];
};

export type ChartSettings = {
  pl: AxisSettings;
  bs: AxisSettings;
  cf: Record<'composition' | 'waterfall' | 'comparison', AxisSettings>;
};

/** 企業データ側の指定。省略した項目はデフォルト設定を使う */
export type CustomChartSettings = Partial<Omit<ChartSettings, 'cf'>> & {
  cf?: Partial<ChartSettings['cf']>;
};

export type ProfitAndLoss = Record<
  | '売上高'
  | '売上原価'
  | '売上総利益'
  | '販管費'
  | '営業利益'
  | '経常利益'
  | '当期純利益'
  | '営業外損益'
  | '特別損益等',
  Amount
>;

export type ProfitAndLossPeriod = { period: string } & Record<
  '売上高' | '営業利益' | '経常利益' | '当期純利益',
  number
>;

export type BalanceSheet = {
  assets: Record<'現金預金' | 'その他流動資産' | '有形固定資産' | '無形固定資産' | '投資その他', number>;
  liabilities: Record<'流動負債' | '固定負債', number>;
  equity: Record<'純資産', number>;
  /** パーセント */
  自己資本比率: number;
};

export type CashFlow = Record<
  '営業CF' | '投資CF' | '財務CF' | 'フリーCF' | '期首現金残高' | '期末現金残高',
  Amount
> & {
  details: {
    営業CF: Record<'税前利益' | '減価償却費' | '運転資本増減', number>;
    投資CF: Record<'子会社株式取得' | '有形固定資産取得', number> & { その他?: number };
    財務CF: Record<'配当金支払' | 'その他', number>;
  };
};

export type CashFlowPeriod = { period: string } & Record<
  '営業CF' | '投資CF' | '財務CF' | 'フリーCF' | '期末現金',
  number
>;

/** コメントを表示する欄 */
type CommentKeys = {
  bs: 'assets' | 'liabilities';
  cf: 'operating' | 'investing' | 'financing';
};

/** 自動計算したコメント。null は表示しない */
export type DefaultComments = {
  [Section in keyof CommentKeys]: Record<CommentKeys[Section], string | null>;
};

/** 企業データ側のコメント。null と未指定は自動計算のコメントを使い、false は表示しない */
export type CustomComments = {
  [Section in keyof CommentKeys]?: Partial<Record<CommentKeys[Section], string | false | null>>;
};

export type GetComment = <Section extends keyof CommentKeys>(
  section: Section,
  key: CommentKeys[Section],
) => string | null;

export type CompanyData = {
  name: string;
  code: string;
  market: string;
  period: string;
  announcementDate: string;
  chartSettings?: CustomChartSettings;
  pl: ProfitAndLoss;
  plComparison?: ProfitAndLossPeriod[];
  bs: BalanceSheet;
  cf: CashFlow;
  cfComparison?: CashFlowPeriod[];
  comments?: CustomComments;
};
