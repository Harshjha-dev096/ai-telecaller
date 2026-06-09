import { useEffect, useState } from "react";
import api from "../services/api";
import { FiPhone, FiPhoneMissed, FiPhoneIncoming } from "react-icons/fi";

function Calls() {
  const [logs, setLogs] = useState([]);

  const fetchCalls = async () => {
    try {
      const res = await api.get("/api/leads");
      const called = (res.data || []).filter(
        (l) => (l.call_attempts || 0) > 0 || l.last_call_status
      );
      setLogs(called);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    fetchCalls();
  }, []);

  const statusIcon = (s) => {
    if (s === "queued" || s === "ringing" || s === "in-progress") {
      return <FiPhoneIncoming className="text-green-400" />;
    }
    if (s === "completed" || s === "done") {
      return <FiPhone className="text-blue-400" />;
    }
    return <FiPhoneMissed className="text-red-400" />;
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-4xl font-bold">Call Log</h1>
          <p className="text-slate-400 mt-2">
            History of all outbound calls made to leads
          </p>
        </div>
        <button
          onClick={fetchCalls}
          className="bg-slate-800 hover:bg-slate-700 px-5 py-3 rounded-xl text-sm"
        >
          Refresh
        </button>
      </div>

      {logs.length === 0 ? (
        <div className="bg-slate-900 border border-slate-800 rounded-3xl p-16 text-center">
          <FiPhone className="mx-auto text-slate-600 mb-4" size={48} />
          <p className="text-slate-400 text-lg">No calls made yet</p>
          <p className="text-slate-500 text-sm mt-2">
            Calls will appear here after you dial leads
          </p>
        </div>
      ) : (
        <div className="bg-slate-900 border border-slate-800 rounded-3xl overflow-hidden">
          <table className="w-full">
            <thead className="bg-slate-800">
              <tr>
                <th className="text-left p-5">Status</th>
                <th className="text-left p-5">Name</th>
                <th className="text-left p-5">Phone</th>
                <th className="text-left p-5">Attempts</th>
                <th className="text-left p-5">Last Status</th>
                <th className="text-left p-5">Source</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((lead) => (
                <tr
                  key={lead.id}
                  className="border-t border-slate-800 hover:bg-slate-800/40 transition"
                >
                  <td className="p-5">
                    <div className="flex items-center gap-2">
                      {statusIcon(lead.last_call_status)}
                    </div>
                  </td>
                  <td className="p-5 font-medium">
                    {lead.customer_name || "-"}
                  </td>
                  <td className="p-5">{lead.phone_number || "-"}</td>
                  <td className="p-5">{lead.call_attempts || 0}</td>
                  <td className="p-5">
                    <span
                      className={`px-3 py-1 rounded-full text-sm ${
                        lead.last_call_status === "queued"
                          ? "bg-yellow-500/20 text-yellow-400"
                          : lead.last_call_status === "completed" ||
                              lead.last_call_status === "done"
                            ? "bg-green-500/20 text-green-400"
                            : lead.last_call_status
                              ? "bg-red-500/20 text-red-400"
                              : "bg-slate-500/20 text-slate-400"
                      }`}
                    >
                      {lead.last_call_status || "unknown"}
                    </span>
                  </td>
                  <td className="p-5 text-slate-400">
                    {lead.lead_source || "-"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default Calls;
