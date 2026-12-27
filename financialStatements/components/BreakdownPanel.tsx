type BreakdownItem = {
  dotColor: string;
  label: string;
  /** 億円 */
  value: string;
  percent?: string;
};

type BreakdownPanelProps = {
  title: string;
  bgColor: string;
  titleColor: string;
  items: BreakdownItem[];
  comment?: string | null;
  /** 枠線と文字の色 */
  commentColor?: string;
};

export const BreakdownPanel = ({ title, bgColor, titleColor, items, comment, commentColor }: BreakdownPanelProps) => (
  <div className={`p-4 ${bgColor} rounded-lg`}>
    <h3 className={`font-bold ${titleColor} mb-3 text-lg`}>{title}</h3>
    <div className="space-y-2">
      {items.map(({ dotColor, label, value, percent }) => (
        <div key={label} className="flex justify-between items-center">
          <div className="flex items-center gap-2">
            <span className={`w-3 h-3 ${dotColor} rounded`}></span>
            <span>{label}</span>
          </div>
          <div className="text-right">
            <span className="font-mono font-bold">{value}億円</span>
            {percent && <span className="text-gray-500 ml-2">({percent}%)</span>}
          </div>
        </div>
      ))}
    </div>
    {comment && <p className={`mt-3 p-2 bg-white rounded border text-xs ${commentColor}`}>{comment}</p>}
  </div>
);
