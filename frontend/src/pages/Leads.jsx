import { useEffect, useState } from "react";
import api from "../services/api";

import {
  FiSearch,
  FiTrash2,
  FiPlus,
  FiUpload,
  FiX,
  FiEye,
  FiPhone,
} from "react-icons/fi";

const INIT_FORM = {
  customer_name: "",
  phone_number: "",
  email: "",
  age: "",
  business_type: "",
  location: "",
  revenue: "",
  target_revenue: "",
  obstacles: "",
  social_media: "",
  website: "",
  investment_willingness: "",
  event_name: "",
  event_date: "",
  requirement: "",
  budget: "",
  timeline: "",
  lead_source: "manual",
};

function Leads() {
  const [leads, setLeads] = useState([]);
  const [showModal, setShowModal] = useState(false);
  const [form, setForm] = useState({ ...INIT_FORM });
  const [search, setSearch] = useState("");
  const [viewLead, setViewLead] = useState(null);
  const [callNow, setCallNow] = useState(true);

  const fetchLeads = async () => {
    try {
      const res = await api.get("/api/leads");
      setLeads(res.data);
    } catch (err) {
      console.error(err);
    }
  };

  useEffect(() => {
    fetchLeads();
  }, []);

  const handleChange = (e) => {
    setForm({ ...form, [e.target.name]: e.target.value });
  };

  const addLead = async () => {
    if (!form.phone_number) {
      alert("Phone number is required");
      return;
    }
    try {
      const payload = { ...form, call_now: callNow };
      const res = await api.post("/api/leads", payload);
      setForm({ ...INIT_FORM });
      setCallNow(true);
      setShowModal(false);
      if (res.data?.call_result?.call_sid) {
        alert(`Call initiated to ${form.phone_number}`);
      }
      fetchLeads();
    } catch (err) {
      console.error(err);
    }
  };

  const deleteLead = async (id) => {
    try {
      await api.delete(`/api/leads/${id}`);
      fetchLeads();
    } catch (err) {
      console.error(err);
    }
  };

  const filteredLeads = leads.filter((lead) => {
    const q = search.toLowerCase();
    return (
      (lead.customer_name || "").toLowerCase().includes(q) ||
      (lead.phone_number || "").includes(q) ||
      (lead.business_type || "").toLowerCase().includes(q) ||
      (lead.location || "").toLowerCase().includes(q)
    );
  });

  const fieldGroups = [
    {
      title: "Contact Info",
      fields: [
        { name: "customer_name", label: "Full Name", required: true },
        { name: "phone_number", label: "Phone Number", required: true },
        { name: "email", label: "Email" },
        { name: "age", label: "Age" },
        { name: "location", label: "Location" },
      ],
    },
    {
      title: "Business Details",
      fields: [
        { name: "business_type", label: "Business Type" },
        { name: "revenue", label: "Current Monthly Revenue" },
        { name: "target_revenue", label: "Target Monthly Revenue" },
        { name: "obstacles", label: "Obstacles / Challenges" },
      ],
    },
    {
      title: "Online Presence",
      fields: [
        { name: "social_media", label: "Social Media Link" },
        { name: "website", label: "Website URL" },
        { name: "investment_willingness", label: "Investment Willingness" },
      ],
    },
    {
      title: "Campaign & Lead Info",
      fields: [
        { name: "event_name", label: "Event / Campaign Name" },
        { name: "event_date", label: "Event Date" },
        { name: "requirement", label: "Requirement" },
        { name: "budget", label: "Budget" },
        { name: "timeline", label: "Timeline" },
        { name: "lead_source", label: "Lead Source" },
      ],
    },
  ];

  return (
    <div>
      <div className="flex items-center justify-between mb-8">
        <div>
          <h1 className="text-4xl font-bold">Leads Management</h1>
          <p className="text-slate-400 mt-2">
            Manage and monitor all leads
          </p>
        </div>

        <div className="flex gap-3">
          <label className="bg-slate-800 hover:bg-slate-700 px-5 py-3 rounded-xl flex items-center gap-2 cursor-pointer">
            <FiUpload />
            Upload Excel
            <input
              type="file"
              accept=".xlsx,.xls"
              hidden
              onChange={async (e) => {
                const file = e.target.files[0];
                if (!file) return;
                const formData = new FormData();
                formData.append("file", file);
                try {
                  const res = await api.post("/api/upload-excel?auto_dial=true", formData, {
                    headers: { "Content-Type": "multipart/form-data" },
                  });
                  fetchLeads();
                  const msg = `Imported ${res.data.imported} leads`;
                  alert(res.data.auto_dial ? `${msg} — Auto-dial started` : msg);
                } catch (err) {
                  console.error(err);
                }
              }}
            />
          </label>

          <button
            onClick={() => setShowModal(true)}
            className="bg-blue-600 hover:bg-blue-500 px-5 py-3 rounded-xl flex items-center gap-2"
          >
            <FiPlus />
            Add Lead
          </button>
        </div>
      </div>

      <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6 mb-8">
        <div className="relative max-w-md">
          <FiSearch className="absolute top-4 left-4 text-slate-400" />
          <input
            type="text"
            placeholder="Search by name, phone, business, location..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-slate-800 border border-slate-700 rounded-xl pl-12 pr-4 py-3 outline-none"
          />
        </div>
      </div>

      <div className="bg-slate-900 border border-slate-800 rounded-3xl overflow-hidden">
        <table className="w-full">
          <thead className="bg-slate-800">
            <tr>
              <th className="text-left p-5">Name</th>
              <th className="text-left p-5">Phone</th>
              <th className="text-left p-5">Business</th>
              <th className="text-left p-5">Location</th>
              <th className="text-left p-5">Revenue</th>
              <th className="text-left p-5">Status</th>
              <th className="text-left p-5">Actions</th>
            </tr>
          </thead>
          <tbody>
            {filteredLeads.map((lead) => (
              <tr
                key={lead.id}
                className="border-t border-slate-800 hover:bg-slate-800/40 transition"
              >
                <td className="p-5 font-medium">
                  {lead.customer_name || "-"}
                </td>
                <td className="p-5">{lead.phone_number || "-"}</td>
                <td className="p-5">{lead.business_type || "-"}</td>
                <td className="p-5">{lead.location || "-"}</td>
                <td className="p-5">{lead.revenue || "-"}</td>
                <td className="p-5">
                  <span className="bg-green-500/20 text-green-400 px-4 py-2 rounded-full text-sm">
                    {lead.lead_status || "new"}
                  </span>
                </td>
                <td className="p-5">
                  <div className="flex gap-2">
                    <button
                      onClick={() => setViewLead(lead)}
                      className="bg-blue-500/20 hover:bg-blue-500/30 text-blue-400 p-3 rounded-xl transition"
                      title="View Details"
                    >
                      <FiEye />
                    </button>
                    <a
                      href={`/make-call?to=${lead.phone_number}`}
                      target="_blank"
                      rel="noreferrer"
                      className="bg-green-500/20 hover:bg-green-500/30 text-green-400 p-3 rounded-xl transition inline-flex"
                      title="Call Lead"
                    >
                      <FiPhone />
                    </a>
                    <button
                      onClick={() => deleteLead(lead.id)}
                      className="bg-red-500/20 hover:bg-red-500/30 text-red-400 p-3 rounded-xl transition"
                      title="Delete"
                    >
                      <FiTrash2 />
                    </button>
                  </div>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {filteredLeads.length === 0 && (
          <div className="p-10 text-center text-slate-400">No Leads Found</div>
        )}
      </div>

      {/* Add Lead Modal */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-slate-900 border border-slate-700 rounded-3xl w-full max-w-3xl max-h-[90vh] overflow-y-auto mx-4">
            <div className="flex items-center justify-between p-6 border-b border-slate-700">
              <h2 className="text-2xl font-bold">Add New Lead</h2>
              <button
                onClick={() => setShowModal(false)}
                className="text-slate-400 hover:text-white p-2"
              >
                <FiX size={24} />
              </button>
            </div>

            <div className="p-6 space-y-8">
              {fieldGroups.map((group) => (
                <div key={group.title}>
                  <h3 className="text-lg font-semibold text-blue-400 mb-4">
                    {group.title}
                  </h3>
                  <div className="grid grid-cols-2 gap-4">
                    {group.fields.map((field) => (
                      <div key={field.name}>
                        <label className="block text-sm text-slate-400 mb-1">
                          {field.label}
                          {field.required && (
                            <span className="text-red-400 ml-1">*</span>
                          )}
                        </label>
                        <input
                          type="text"
                          name={field.name}
                          value={form[field.name] || ""}
                          onChange={handleChange}
                          placeholder={field.label}
                          className="w-full bg-slate-800 border border-slate-700 rounded-xl px-4 py-3 outline-none focus:border-blue-500"
                        />
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>

            <div className="flex items-center justify-between p-6 border-t border-slate-700">
              <label className="flex items-center gap-3 cursor-pointer">
                <div
                  onClick={() => setCallNow(!callNow)}
                  className={`w-5 h-5 rounded border-2 flex items-center justify-center transition ${
                    callNow
                      ? "bg-blue-600 border-blue-600"
                      : "border-slate-500"
                  }`}
                >
                  {callNow && (
                    <svg className="w-3 h-3 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
                    </svg>
                  )}
                </div>
                <span className="text-slate-300">Call immediately after saving</span>
              </label>

              <div className="flex gap-3">
                <button
                  onClick={() => setShowModal(false)}
                  className="bg-slate-700 hover:bg-slate-600 px-6 py-3 rounded-xl"
                >
                  Cancel
                </button>
                <button
                  onClick={addLead}
                  className="bg-blue-600 hover:bg-blue-500 px-6 py-3 rounded-xl flex items-center gap-2"
                >
                  <FiPlus />
                  Save Lead
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* View Lead Modal */}
      {viewLead && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60">
          <div className="bg-slate-900 border border-slate-700 rounded-3xl w-full max-w-3xl max-h-[90vh] overflow-y-auto mx-4">
            <div className="flex items-center justify-between p-6 border-b border-slate-700">
              <h2 className="text-2xl font-bold">
                {viewLead.customer_name || "Lead Details"}
              </h2>
              <button
                onClick={() => setViewLead(null)}
                className="text-slate-400 hover:text-white p-2"
              >
                <FiX size={24} />
              </button>
            </div>

            <div className="p-6">
              <div className="grid grid-cols-2 gap-4">
                {[
                  ["Name", viewLead.customer_name],
                  ["Phone", viewLead.phone_number],
                  ["Email", viewLead.email],
                  ["Age", viewLead.age],
                  ["Business", viewLead.business_type],
                  ["Location", viewLead.location],
                  ["Revenue", viewLead.revenue],
                  ["Target Revenue", viewLead.target_revenue],
                  ["Obstacles", viewLead.obstacles],
                  ["Social Media", viewLead.social_media],
                  ["Website", viewLead.website],
                  ["Investment", viewLead.investment_willingness],
                  ["Event", viewLead.event_name],
                  ["Event Date", viewLead.event_date],
                  ["Requirement", viewLead.requirement],
                  ["Budget", viewLead.budget],
                  ["Timeline", viewLead.timeline],
                  ["Source", viewLead.lead_source],
                  ["Status", viewLead.lead_status],
                  ["Call Status", viewLead.last_call_status],
                  ["Attempts", String(viewLead.call_attempts ?? 0)],
                ]
                  .filter(([, v]) => v)
                  .map(([label, value]) => (
                    <div key={label}>
                      <label className="block text-sm text-slate-400 mb-1">
                        {label}
                      </label>
                      <div className="text-white font-medium break-words">
                        {value}
                      </div>
                    </div>
                  ))}
              </div>

              {viewLead.chat_history && (() => {
                try {
                  const ch = JSON.parse(viewLead.chat_history);
                  if (ch && ch.length) {
                    return (
                      <div className="mt-6">
                        <h3 className="text-lg font-semibold text-blue-400 mb-3">
                          Recent Conversation
                        </h3>
                        <div className="space-y-2 max-h-48 overflow-y-auto">
                          {ch.slice(-8).map((m, i) => (
                            <div key={i} className="bg-slate-800 rounded-xl p-3">
                              <span className="text-blue-400 font-medium text-sm capitalize">
                                {m.role}:
                              </span>
                              <span className="text-slate-300 ml-2 text-sm">
                                {String(m.content).slice(0, 200)}
                              </span>
                            </div>
                          ))}
                        </div>
                      </div>
                    );
                  }
                } catch (_) {}
                return null;
              })()}
            </div>

            <div className="flex justify-end gap-3 p-6 border-t border-slate-700">
              <button
                onClick={() => setViewLead(null)}
                className="bg-slate-700 hover:bg-slate-600 px-6 py-3 rounded-xl"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

export default Leads;
