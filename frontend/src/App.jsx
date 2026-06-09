import {
  BrowserRouter,
  Routes,
  Route,
} from "react-router-dom";

import DashboardLayout from "./layouts/DashboardLayout";

import Dashboard from "./pages/Dashboard";
import Leads from "./pages/Leads";
import Meetings from "./pages/Meetings";
import Calls from "./pages/Calls";
import Analytics from "./pages/Analytics";
import Settings from "./pages/Settings";

function App() {
  return (
    <BrowserRouter>
      <DashboardLayout>
        <Routes>
          <Route path="/" element={<Dashboard />} />

          <Route
            path="/leads"
            element={<Leads />}
          />

          <Route
            path="/meetings"
            element={<Meetings />}
          />

          <Route
            path="/calls"
            element={<Calls />}
          />

          <Route
            path="/analytics"
            element={<Analytics />}
          />

          <Route
            path="/settings"
            element={<Settings />}
          />
        </Routes>
      </DashboardLayout>
    </BrowserRouter>
  );
}

export default App;