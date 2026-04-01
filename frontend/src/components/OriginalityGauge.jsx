import { PolarAngleAxis, RadialBar, RadialBarChart, ResponsiveContainer } from "recharts";

export default function OriginalityGauge({ score }) {
  const clamped = Math.max(0, Math.min(100, score));
  const data = [{ name: "hcs", value: clamped }];

  return (
    <div className="rounded-2xl bg-white/80 p-4 shadow-ledger">
      <p className="font-heading text-lg text-vault-ink">Originality Meter</p>
      <div className="mt-3 h-52 w-full">
        <ResponsiveContainer width="100%" height="100%">
          <RadialBarChart
            data={data}
            startAngle={210}
            endAngle={-30}
            innerRadius="45%"
            outerRadius="90%"
            barSize={22}
          >
            <PolarAngleAxis type="number" domain={[0, 100]} tick={false} />
            <RadialBar dataKey="value" cornerRadius={14} fill="#1f4d8f" background />
            <text
              x="50%"
              y="50%"
              textAnchor="middle"
              dominantBaseline="middle"
              className="fill-vault-ink font-heading text-xl"
            >
              {`${clamped.toFixed(1)}%`}
            </text>
          </RadialBarChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}
