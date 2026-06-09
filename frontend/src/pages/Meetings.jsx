import { useEffect, useState } from "react";
import api from "../services/api";
import { FiPhone, FiCalendar } from "react-icons/fi";

function Meetings() {
  const [meetings, setMeetings] = useState([]);

  const fetchMeetings = async () => {
    try {
      const res = await api.get("/api/meetings");
      setMeetings(res.data);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    fetchMeetings();
  }, []);

  const statusColor = (s) => {
    const map = {
      scheduled: "bg-blue-500/20 text-blue-400",
      completed: "bg-green-500/20 text-green-400",
      cancelled: "bg-red-500/20 text-red-400",
    };
    return map[s?.toLowerCase()] || "bg-slate-500/20 text-slate-400";
  };

  return (
    <div>
      <div className="mb-8">
        <h1 className="text-4xl font-bold">Scheduled Meetings</h1>
        <p className="text-slate-400 mt-2">
          Meetings booked by the AI during calls
        </p>
      </div>

      {meetings.length === 0 ? (
        <div className="bg-slate-900 border border-slate-800 rounded-3xl p-16 text-center">
          <FiCalendar className="mx-auto text-slate-600 mb-4" size={48} />
          <p className="text-slate-400 text-lg">
            No meetings scheduled yet
          </p>
          <p className="text-slate-500 text-sm mt-2">
            When a lead agrees to a meeting during a call, it will appear here
          </p>
        </div>
      ) : (
        <div className="grid gap-4">
          {meetings.map((m) => (
            <div
              key={m.id}
              className="bg-slate-900 border border-slate-800 rounded-2xl p-6 hover:border-slate-700 transition"
            >
              <div className="flex items-start justify-between">
                <div className="flex-1">
                  <div className="flex items-center gap-3 mb-3">
                    <h3 className="text-xl font-bold">
                      {m.lead_name || m.lead_phone || "Unknown"}
                    </h3>
                    <span
                      className={`px-3 py-1 rounded-full text-sm font-medium ${statusColor(m.status)}`}
                    >
                      {m.status || "scheduled"}
                    </span>
                  </div>

                  <div className="grid grid-cols-2 gap-4 text-sm">
                    <div>
                      <span className="text-slate-400">Phone</span>
                      <p className="text-white font-medium">
                        {m.lead_phone || "-"}
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-400">Business</span>
                      <p className="text-white font-medium">
                        {m.business_type || "-"}
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-400">Date</span>
                      <p className="text-white font-medium">
                        {m.scheduled_date || "-"}
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-400">Time</span>
                      <p className="text-white font-medium">
                        {m.scheduled_time || "-"}
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-400">Duration</span>
                      <p className="text-white font-medium">
                        {m.duration || "30 min"}
                      </p>
                    </div>
                    <div>
                      <span className="text-slate-400">Type</span>
                      <p className="text-white font-medium">
                        {m.meeting_type || "phone"}
                      </p>
                    </div>
                  </div>

                  {m.notes && (
                    <div className="mt-3">
                      <span className="text-slate-400 text-sm">Notes</span>
                      <p className="text-slate-300 text-sm mt-1">{m.notes}</p>
                    </div>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      <button
        onClick={fetchMeetings}
        className="mt-6 bg-slate-800 hover:bg-slate-700 px-5 py-3 rounded-xl text-sm"
      >
        Refresh
      </button>
    </div>
  );
}

export default Meetings;
