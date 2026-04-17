import { useState, useMemo } from 'react';

interface DataPoint {
  date: string;
  users: number;
}

interface LineChartProps {
  data: DataPoint[];
  color?: string;
}

export function LineChart({ data, color = '#15803d' }: LineChartProps) {
  const [hoveredIndex, setHoveredIndex] = useState<number | null>(null);

  const { points, areaPath, linePath } = useMemo(() => {
    if (data.length === 0) return { points: [], areaPath: '', linePath: '' };

    const maxVal = Math.max(...data.map(d => d.users), 1);
    const height = 100;
    const width = 100;
    const padding = 10;
    const chartHeight = height - padding * 2;

    const points = data.map((d, i) => {
      const x = (i / (data.length - 1 || 1)) * width;
      const y = height - padding - (d.users / maxVal) * chartHeight;
      return { x, y, ...d };
    });

    // Create a smooth cubic bezier path
    let linePath = `M ${points[0].x} ${points[0].y}`;
    for (let i = 0; i < points.length - 1; i++) {
      const p0 = points[i];
      const p1 = points[i + 1];
      const cx = (p0.x + p1.x) / 2;
      linePath += ` C ${cx} ${p0.y}, ${cx} ${p1.y}, ${p1.x} ${p1.y}`;
    }

    const areaPath = `${linePath} L ${points[points.length - 1].x} ${height} L 0 ${height} Z`;

    return { points, areaPath, linePath };
  }, [data]);

  if (data.length === 0) {
    return <div className="h-full flex items-center justify-center text-gray-400 italic">No activity data yet</div>;
  }

  return (
    <div className="relative w-full h-full group">
      <svg
        className="w-full h-full overflow-visible"
        viewBox="0 0 100 100"
        preserveAspectRatio="none"
        onMouseLeave={() => setHoveredIndex(null)}
      >
        <defs>
          <linearGradient id="chartGradient" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={color} stopOpacity="0.2" />
            <stop offset="100%" stopColor={color} stopOpacity="0" />
          </linearGradient>
        </defs>

        {/* Grid Lines */}
        {[0, 0.25, 0.5, 0.75, 1].map((f) => (
          <line
            key={f}
            x1="0"
            y1={f * 100}
            x2="100"
            y2={f * 100}
            stroke="#f1f5f9"
            strokeWidth="0.5"
          />
        ))}

        {/* Area */}
        <path d={areaPath} fill="url(#chartGradient)" className="transition-all duration-700" />

        {/* Line */}
        <path
          d={linePath}
          fill="none"
          stroke={color}
          strokeWidth="2.5"
          strokeLinecap="round"
          strokeLinejoin="round"
          className="transition-all duration-700"
        />

        {/* Interaction zones (Invisible vertical bars) */}
        {points.map((p, i) => (
          <rect
            key={i}
            x={i === 0 ? 0 : p.x - (100 / (data.length - 1)) / 2}
            y="0"
            width={100 / (data.length - 1 || 1)}
            height="100"
            fill="transparent"
            className="cursor-pointer"
            onMouseEnter={() => setHoveredIndex(i)}
          />
        ))}

        {/* Hover elements */}
        {hoveredIndex !== null && (
          <>
            <line
              x1={points[hoveredIndex].x}
              y1="0"
              x2={points[hoveredIndex].x}
              y2="100"
              stroke={color}
              strokeWidth="1"
              strokeDasharray="4 2"
              className="pointer-events-none"
            />
            <circle
              cx={points[hoveredIndex].x}
              cy={points[hoveredIndex].y}
              r="4"
              fill={color}
              stroke="white"
              strokeWidth="2"
              className="pointer-events-none shadow-sm"
            />
          </>
        )}
      </svg>

      {/* Tooltip */}
      {hoveredIndex !== null && (
        <div
          className="absolute z-10 bg-white shadow-xl border border-gray-100 rounded-lg p-2 pointer-events-none -translate-x-1/2 -translate-y-full mb-2 transition-all duration-200"
          style={{
            left: `${(hoveredIndex / (data.length - 1 || 1)) * 100}%`,
            top: `${(points[hoveredIndex].y / 100) * 100}%`
          }}
        >
          <div className="text-[10px] uppercase tracking-wider text-gray-500 font-bold mb-0.5">
            {new Date(points[hoveredIndex].date).toLocaleDateString(undefined, { month: 'short', day: 'numeric' })}
          </div>
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full" style={{ backgroundColor: color }} />
            <span className="text-sm font-bold text-shala-primary-950">
              {points[hoveredIndex].users} Active Users
            </span>
          </div>
        </div>
      )}

      {/* X-Axis Labels */}
      <div className="absolute -bottom-6 left-0 right-0 flex justify-between px-2">
        {data.map((d, i) => (
          <div key={i} className="flex flex-col items-center">
            <span className="text-[10px] text-gray-400 font-medium">{new Date(d.date).getDate()}</span>
          </div>
        ))}
      </div>
    </div>
  );
}
