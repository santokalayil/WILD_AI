import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

// A chart for numbers the agent has looked up. Bar and line charts compare values or show a
// change over time; a pie chart shows shares of a total (it uses the first series only).
// The numbers are always also written out in a table, for screen readers and for the case
// where the drawing cannot be read.
const COLORS = ['#4f46e5', '#0891b2', '#16a34a', '#d97706', '#dc2626', '#9333ea'];

export type Row = Record<string, string | number>;
export type Series = {key: string; label?: string};

function Drawing({chartType, xKey, series, data}: {chartType: 'bar' | 'line' | 'pie'; xKey: string; series: Series[]; data: Row[]}) {
  if (chartType === 'pie') {
    const first = series[0];
    return (
      <PieChart>
        <Pie data={data} dataKey={first.key} nameKey={xKey} outerRadius="80%" label>
          {data.map((_, i) => (
            <Cell key={i} fill={COLORS[i % COLORS.length]} />
          ))}
        </Pie>
        <Tooltip />
        <Legend />
      </PieChart>
    );
  }
  const Plot = chartType === 'bar' ? BarChart : LineChart;
  return (
    <Plot data={data}>
      <CartesianGrid strokeDasharray="3 3" />
      <XAxis dataKey={xKey} />
      <YAxis />
      <Tooltip />
      <Legend />
      {series.map((s, i) =>
        chartType === 'bar' ? (
          <Bar key={s.key} dataKey={s.key} name={s.label ?? s.key} fill={COLORS[i % COLORS.length]} />
        ) : (
          <Line key={s.key} dataKey={s.key} name={s.label ?? s.key} stroke={COLORS[i % COLORS.length]} />
        ),
      )}
    </Plot>
  );
}

type ChartViewProps = {title?: string; chartType: 'bar' | 'line' | 'pie'; xKey: string; series: Series[]; data: Row[]};

// The part that draws. It knows nothing about A2UI, so it can be tested on its own.
export function ChartView({title, chartType, xKey, series, data}: ChartViewProps) {
  const label = title ? `Chart: ${title}` : 'Chart';
  return (
    <figure className="chart">
      {title ? <figcaption>{title}</figcaption> : null}
      <div role="img" aria-label={label} className="chart-drawing">
        <ResponsiveContainer width="100%" height={260}>
          <Drawing chartType={chartType} xKey={xKey} series={series} data={data} />
        </ResponsiveContainer>
      </div>
      <details>
        <summary>Show the numbers</summary>
        <table>
          <thead>
            <tr>
              <th>{xKey}</th>
              {series.map((s) => (
                <th key={s.key}>{s.label ?? s.key}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {data.map((row, i) => (
              <tr key={i}>
                <td>{row[xKey]}</td>
                {series.map((s) => (
                  <td key={s.key}>{row[s.key]}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </figure>
  );
}
