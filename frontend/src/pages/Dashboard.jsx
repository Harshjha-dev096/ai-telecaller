import { useEffect, useState } from "react";
import api from "../services/api";
import {
  Users,
  Phone,
  TrendingUp,
  Activity,
} from "lucide-react";

function Dashboard() {
  const [stats, setStats] = useState([
    { title: "Total Leads", value: "...", icon: <Users /> },
    { title: "Calls Today", value: "...", icon: <Phone /> },
    { title: "Conversion Rate", value: "...", icon: <TrendingUp /> },
    { title: "Active Calls", value: "...", icon: <Activity /> },
  ]);

  useEffect(() => {
    (async () => {
      try {
        const res = await api.get("/api/leads");
        const leads = res.data;
        const totalLeads = leads.length;
        const newLeads = leads.filter(
          (l) => (l.lead_status || "").toLowerCase() === "new"
        ).length;
        const converted = leads.filter(
          (l) => (l.interest_level || "").toLowerCase() === "hot"
        ).length;
        const conversionRate = totalLeads > 0
          ? ((converted / totalLeads) * 100).toFixed(0) + "%"
          : "0%";

        setStats([
          { title: "Total Leads", value: String(totalLeads), icon: <Users /> },
          { title: "New Leads", value: String(newLeads), icon: <Phone /> },
          { title: "Conversion Rate", value: conversionRate, icon: <TrendingUp /> },
          { title: "Active Calls", value: "0", icon: <Activity /> },
        ]);
      } catch (err) {
        console.error(err);
      }
    })();
  }, []);

  return (
    <div>
      <h1 className="text-4xl font-bold mb-8">
        Dashboard Overview
      </h1>

      <div className="grid grid-cols-4 gap-6">
        {stats.map((stat) => (
          <div
            key={stat.title}
            className="bg-slate-900 border border-slate-800 p-6 rounded-3xl shadow-lg hover:scale-105 transition duration-300"
          >
            <div className="flex justify-between items-center">
              <div>
                <p className="text-slate-400 text-sm">
                  {stat.title}
                </p>

                <h2 className="text-4xl font-bold mt-3">
                  {stat.value}
                </h2>
              </div>

              <div className="bg-blue-500/20 p-4 rounded-2xl text-blue-400">
                {stat.icon}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

export default Dashboard;
