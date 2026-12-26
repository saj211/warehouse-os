import {
  Routes,
  Route,
} from "react-router-dom";

import AppLayout from "./layouts/AppLayout";

import Dashboard from "./pages/Dashboard";
import Products from "./pages/Products";
import Warehouses from "./pages/Warehouses";
import InventoryPage from "./pages/Inventory";
import Movements from "./pages/Movements";
import Suppliers from "./pages/Suppliers";
import PurchaseOrders from "./pages/PurchaseOrders";
import Integrations from "./pages/Integrations";
import AIAssistant from "./pages/AIAssistant";

function NotFound() {

  return (
    <div className="py-20 text-center">
      <h1 className="text-3xl font-bold">
        404
      </h1>

      <p className="mt-3 text-slate-500">
        Page not found.
      </p>
    </div>
  );
}

export default function App() {

  return (

    <Routes>

      <Route element={<AppLayout />}>

        <Route
          path="/"
          element={<Dashboard />}
        />

        <Route
          path="/products"
          element={<Products />}
        />

        <Route
          path="/warehouses"
          element={<Warehouses />}
        />

        <Route
          path="/inventory"
          element={<InventoryPage />}
        />

        <Route
          path="/movements"
          element={<Movements />}
        />

        <Route
          path="/suppliers"
          element={<Suppliers />}
        />

        <Route
          path="/purchase-orders"
          element={<PurchaseOrders />}
        />

        <Route
          path="/integrations"
          element={<Integrations />}
        />

        <Route
          path="/ai"
          element={<AIAssistant />}
        />

        <Route
          path="*"
          element={<NotFound />}
        />

      </Route>

    </Routes>

  );
}
