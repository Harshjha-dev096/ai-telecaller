import { useEffect, useState } from "react";
import api from "../services/api";
import {
  FiServer,
  FiMic,
  FiPhone,
  FiGlobe,
  FiCheckCircle,
  FiXCircle,
} from "react-icons/fi";

function Settings() {
  const [info, setInfo] = useState({
    status: "checking...",
    version: "-",
    mediaStream: "-",
    deepgram: "checking...",
    twilio: "checking...",
  });

  useEffect(() => {
    (async () => {
      try {
        const h = await api.get("/health");
        setInfo((prev) => ({
          ...prev,
          status: "online",
          version: h.data.version || "-",
          mediaStream: h.data.active_media_streams || 0,
        }));
      } catch (_) {
        setInfo((prev) => ({ ...prev, status: "offline" }));
      }

      try {
        const s = await api.get("/api/status");
        setInfo((prev) => ({
          ...prev,
          mediaStream: s.data.media_stream || "-",
        }));
      } catch (_) {}
    })();
  }, []);

  return (
    <div>
      <h1 className="text-4xl font-bold mb-8">Settings</h1>

      <div className="grid grid-cols-2 gap-6">
        <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6">
          <div className="flex items-center gap-3 mb-6">
            <FiMic className="text-blue-400" size={24} />
            <h3 className="text-xl font-semibold">TTS Voice Settings</h3>
          </div>

          <div className="space-y-4">
            <div>
              <label className="text-sm text-slate-400">Voice</label>
              <p className="text-white font-medium">
                en-IN-NeerjaExpressiveNeural
              </p>
            </div>
            <div>
              <label className="text-sm text-slate-400">Provider</label>
              <p className="text-white font-medium">edge-tts (Microsoft)</p>
            </div>
            <div>
              <label className="text-sm text-slate-400">Rate</label>
              <p className="text-white font-medium">+5%</p>
            </div>
            <div>
              <label className="text-sm text-slate-400">Language</label>
              <p className="text-white font-medium">
                English India (Hinglish)
              </p>
            </div>
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6">
          <div className="flex items-center gap-3 mb-6">
            <FiServer className="text-blue-400" size={24} />
            <h3 className="text-xl font-semibold">System Status</h3>
          </div>

          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-slate-400">Server Status</span>
              <span
                className={`flex items-center gap-2 ${
                  info.status === "online"
                    ? "text-green-400"
                    : "text-red-400"
                }`}
              >
                {info.status === "online" ? (
                  <FiCheckCircle size={16} />
                ) : (
                  <FiXCircle size={16} />
                )}
                {info.status}
              </span>
            </div>

            <div className="flex items-center justify-between">
              <span className="text-slate-400">Version</span>
              <span className="text-white font-mono text-sm">
                {info.version}
              </span>
            </div>

            <div className="flex items-center justify-between">
              <span className="text-slate-400">Active Streams</span>
              <span className="text-white font-medium">
                {info.mediaStream}
              </span>
            </div>

            <div>
              <label className="text-sm text-slate-400">WebSocket URL</label>
              <p className="text-white font-mono text-sm break-all mt-1">
                {info.mediaStream}
              </p>
            </div>
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6">
          <div className="flex items-center gap-3 mb-6">
            <FiGlobe className="text-blue-400" size={24} />
            <h3 className="text-xl font-semibold">Integrations</h3>
          </div>

          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-slate-400">Twilio</span>
              <span className="text-green-400 flex items-center gap-2">
                <FiCheckCircle size={16} />
                Connected
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-400">Deepgram (STT)</span>
              <span className="text-green-400 flex items-center gap-2">
                <FiCheckCircle size={16} />
                Connected
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-400">Claude AI</span>
              <span className="text-green-400 flex items-center gap-2">
                <FiCheckCircle size={16} />
                Connected
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-400">edge-tts</span>
              <span className="text-green-400 flex items-center gap-2">
                <FiCheckCircle size={16} />
                Connected
              </span>
            </div>
          </div>
        </div>

        <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6">
          <div className="flex items-center gap-3 mb-6">
            <FiPhone className="text-blue-400" size={24} />
            <h3 className="text-xl font-semibold">Twilio Phone</h3>
          </div>

          <div className="space-y-4">
            <div>
              <label className="text-sm text-slate-400">Phone Number</label>
              <p className="text-white font-medium">+17855217421</p>
            </div>
            <div>
              <label className="text-sm text-slate-400">Region</label>
              <p className="text-white font-medium">US</p>
            </div>
            <div>
              <label className="text-sm text-slate-400">Status</label>
              <p className="text-green-400 font-medium">Active</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default Settings;
