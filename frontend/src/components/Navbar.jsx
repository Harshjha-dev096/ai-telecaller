function Navbar() {
  return (
    <div className="h-20 bg-slate-900 border-b border-slate-800 px-8 flex items-center justify-between">
      <div>
        <h1 className="text-2xl font-bold">
          AI Telecaller Dashboard
        </h1>

        <p className="text-slate-400 text-sm mt-1">
          Real-time AI Sales Calling System
        </p>
      </div>

      <div className="flex items-center gap-4">
        <div className="text-right">
          <h3 className="font-semibold">
            Harsh Jha
          </h3>

          <p className="text-slate-400 text-sm">
            Admin
          </p>
        </div>

        <div className="w-12 h-12 rounded-full bg-blue-500"></div>
      </div>
    </div>
  );
}

export default Navbar;