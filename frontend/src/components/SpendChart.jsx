import { Bar, BarChart, Cell, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { formatINR, formatLongDay } from '../utils/format'

function ChartTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) return null
  const point = payload[0].payload
  return (
    <div className="chart-tooltip">
      <strong>{formatINR(point.amount)}</strong>
      <span>{formatLongDay(point.date)}</span>
    </div>
  )
}

export default function SpendChart({ daily }) {
  const today = daily.length ? daily[daily.length - 1].date : null
  const tickInterval = daily.length > 10 ? 1 : 0

  return (
    <div className="chart-wrap">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={daily} margin={{ top: 8, right: 6, left: -10, bottom: 0 }} barCategoryGap="26%">
          <defs>
            <linearGradient id="barLav" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#9a91e6" />
              <stop offset="100%" stopColor="#8b82d9" stopOpacity={0.5} />
            </linearGradient>
            <linearGradient id="barMint" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#4fc4a2" />
              <stop offset="100%" stopColor="#b7e4d0" />
            </linearGradient>
          </defs>
          <XAxis
            dataKey="date"
            tickFormatter={(value) => String(Number(String(value).slice(8, 10)))}
            tickLine={false}
            axisLine={false}
            tick={{ fontSize: 11.5, fill: '#8a91a6' }}
            interval={tickInterval}
            dy={6}
          />
          <YAxis
            tickFormatter={(value) => (value >= 1000 ? `₹${value / 1000}k` : `₹${value}`)}
            tickLine={false}
            axisLine={false}
            tick={{ fontSize: 11.5, fill: '#a2a8ba' }}
            width={54}
            tickCount={4}
          />
          <Tooltip content={<ChartTooltip />} cursor={{ fill: 'rgba(139, 130, 217, 0.09)', radius: 8 }} />
          <Bar
            dataKey="amount"
            radius={[8, 8, 8, 8]}
            maxBarSize={26}
            animationDuration={600}
            animationEasing="ease-out"
          >
            {daily.map((point) => (
              <Cell
                key={point.date}
                fill={point.date === today ? 'url(#barMint)' : 'url(#barLav)'}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
