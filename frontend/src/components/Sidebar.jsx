import {
  LayoutDashboard,
  Users,
  Phone,
  BarChart3,
  Settings,
  Calendar,
} from "lucide-react";

import { Link, useLocation } from "react-router-dom";

function Sidebar() {
  const location = useLocation();

  const menu = [
    {
      name: "Dashboard",
      icon: <LayoutDashboard size={20} />,
      path: "/",
    },
    {
      name: "Leads",
      icon: <Users size={20} />,
      path: "/leads",
    },
    {
      name: "Meetings",
      icon: <Calendar size={20} />,
      path: "/meetings",
    },
    {
      name: "Direct Calls",
      icon: <Phone size={20} />,
      path: "/calls",
    },
    {
      name: "Analytics",
      icon: <BarChart3 size={20} />,
      path: "/analytics",
    },
    {
      name: "Settings",
      icon: <Settings size={20} />,
      path: "/settings",
    },
  ];

  return (
    <div className="w-72 bg-slate-900 border-r border-slate-800 p-5">
      <h1 className="text-3xl font-bold mb-10 text-blue-500">
        AdScale AI
      </h1>

      <div className="space-y-2">
        {menu.map((item) => (
          <Link
            key={item.name}
            to={item.path}
            className={`flex items-center gap-3 p-4 rounded-xl transition-all duration-300 ${
              location.pathname === item.path
                ? "bg-blue-600"
                : "hover:bg-slate-800"
            }`}
          >
            {item.icon}
            <span className="font-medium">
              {item.name}
            </span>
          </Link>
        ))}
      </div>
    </div>
  );
}

export default Sidebar;