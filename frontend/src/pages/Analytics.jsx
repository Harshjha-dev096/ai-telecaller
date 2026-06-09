import { useEffect, useState } from "react";
import api from "../services/api";
import {
  PieChart, Pie, Cell, Tooltip, Legend,
  BarChart, Bar, XAxis, YAxis, CartesianGrid, ResponsiveContainer,
} from "recharts";
import { FiUsers, FiCheckCircle, FiClock } from "react-icons/fi";

const COLORS = ["#4361ee", "#ff9f1c", "#2ec4b6", "#e71d36", "#6a4c93"];

function Analytics() {
  const [stats, setStats] = useState({
    total: 0,
    statusBreakdown: [],
    conversionRate: "0%",
    meetingRate: "0%",
  });

  useEffect(() => {
    (async () => {
      try {
        const res = await api.get("/api/leads");
        const leads = res.data || [];

        const counts = {};
        leads.forEach((l) => {
          const s = (l.lead_status || "new").toLowerCase();
          counts[s] = (counts[s] || 0) + 1;
        });

        const statusBreakdown = Object.entries(counts).map(([name, value]) => ({
          name: name.charAt(0).toUpperCase() + name.slice(1),
          value,
        }));

        const total = leads.length;
        const converted = leads.filter(
          (l) =>
            (l.lead_status || "").toLowerCase() === "converted" ||
            (l.interest_level || "").toLowerCase() === "hot"
        ).length;

        let meetingsRes = { data: [] };
        try {
          meetingsRes = await api.get("/api/meetings");
        } catch (_) {}
        const meetings = meetingsRes.data || [];
        const meetingRate =
          total > 0
            ? ((meetings.length / total) * 100).toFixed(1) + "%"
            : "0%";

        setStats({
          total,
          statusBreakdown,
          conversionRate:
            total > 0
              ? ((converted / total) * 100).toFixed(1) + "%"
              : "0%",
          meetingRate,
        });
      } catch (err) {
        console.error(err);
      }
    })();
  }, []);

  return (
    <div>
      <h1 className="text-4xl font-bold mb-8">Analytics</h1>

      <div className="grid grid-cols-3 gap-6 mb-8">
        <div className="bg-slate-900 border border-slate-800 p-6 rounded-3xl">
          <div className="flex items-center gap-4">
            <div className="bg-blue-500/20 p-4 rounded-2xl">
              <FiUsers className="text-blue-400" size={24} />
            </div>
            <div>
              <p className="text-slate-400 text-sm">Total Leads</p>
              <h2 className="text-3xl font-bold">{stats.total}</h2>
            </div>
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 p-6 rounded-3xl">
          <div className="flex items-center gap-4">
            <div className="bg-green-500/20 p-4 rounded-2xl">
              <FiCheckCircle className="text-green-400" size={24} />
            </div>
            <div>
              <p className="text-slate-400 text-sm">Conversion Rate</p>
              <h2 className="text-3xl font-bold">{stats.conversionRate}</h2>
            </div>
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 p-6 rounded-3xl">
          <div className="flex items-center gap-4">
            <div className="bg-purple-500/20 p-4 rounded-2xl">
              <FiClock className="text-purple-400" size={24} />
            </div>
            <div>
              <p className="text-slate-400 text-sm">Meeting Booking</p>
              <h2 className="text-3xl font-bold">{stats.meetingRate}</h2>
            </div>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-6">
        <div className="bg-slate-900 border border-slate-800 p-6 rounded-3xl">
          <h3 className="text-lg font-semibold mb-4">Lead Status Distribution</h3>
          {stats.statusBreakdown.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <PieChart>
                <Pie
                  data={stats.statusBreakdown}
                  cx="50%"
                  cy="50%"
                  outerRadius={100}
                  dataKey="value"
                  label={({ name, value }) => `${name}: ${value}`}
                >
                  {stats.statusBreakdown.map((_, idx) => (
                    <Cell
                      key={idx}
                      fill={COLORS[idx % COLORS.length]}
                    />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-[300px] text-slate-500">
              No data yet
            </div>
          )}
        </div>

        <div className="bg-slate-900 border border-slate-800 p-6 rounded-3xl">
          <h3 className="text-lg font-semibold mb-4">Leads by Status</h3>
          {stats.statusBreakdown.length > 0 ? (
            <ResponsiveContainer width="100%" height={300}>
              <BarChart data={stats.statusBreakdown}>
                <CartesianGrid strokeDasharray="3 3" stroke="#334155" />
                <XAxis dataKey="name" stroke="#94a3b8" />
                <YAxis stroke="#94a3b8" />
                <Tooltip
                  contentStyle={{
                    background: "#1e293b",
                    border: "1px solid #334155",
                    borderRadius: "12px",
                  }}
                />
                <Bar dataKey="value" fill="#4361ee" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex items-center justify-center h-[300px] text-slate-500">
              No data yet
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

export default Analytics;
