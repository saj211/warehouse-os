export interface Product {
  id: string;
  sku: string;
  title: string;
  description: string | null;
  brand_id: string | null;
  category_id: string | null;
  purchase_price: string;
  selling_price: string;
  is_active: boolean;
}

export interface ProductCreate {
  sku: string;
  title: string;
  description: string;
  purchase_price: number;
  selling_price: number;
  brand_id?: string | null;
  category_id?: string | null;
}

export interface ProductUpdate {
  title?: string;
  description?: string;
  purchase_price?: number;
  selling_price?: number;
  brand_id?: string | null;
  category_id?: string | null;
}

export interface Warehouse {
  id: string;
  organization_id: string;
  name: string;
  code: string;
  address: string;
  description: string | null;
  is_active: boolean;
  created_at: string;
}

export interface WarehouseCreate {
  name: string;
  code: string;
  address: string;
  description?: string | null;
}

export interface Inventory {
  id: string;
  organization_id: string;
  product_id: string;
  warehouse_id: string;
  quantity: string;
  minimum_stock: string;
  updated_at: string;
}

export interface StockOperation {
  product_id: string;
  quantity: number;
  reference_type?: string | null;
  reference_id?: string | null;
  notes?: string | null;
}

export interface StockTransfer {
  product_id: string;
  quantity: number;
  source_warehouse_id: string;
  destination_warehouse_id: string;
  reference_type?: string | null;
  reference_id?: string | null;
  notes?: string | null;
}

export interface StockMovement {
  id: string;
  organization_id: string;
  inventory_id: string;
  movement_type: string;
  quantity_before: string;
  quantity_change: string;
  quantity_after: string;
  reference_type: string | null;
  reference_id: string | null;
  transfer_id: string | null;
  notes: string | null;
  created_at: string;
}

export interface Supplier {
  id: string;
  organization_id: string;
  code: string;
  name: string;
  contact_person: string | null;
  email: string | null;
  phone: string | null;
  address: string | null;
  notes: string | null;
  is_active: boolean;
  created_at: string;
}

export interface SupplierCreate {
  code: string;
  name: string;
  contact_person?: string | null;
  email?: string | null;
  phone?: string | null;
  address?: string | null;
  notes?: string | null;
}

export interface SupplierUpdate {
  code?: string;
  name?: string;
  contact_person?: string | null;
  email?: string | null;
  phone?: string | null;
  address?: string | null;
  notes?: string | null;
}

export interface PurchaseOrderItem {
  id: string;
  product_id: string;
  quantity: string;
  received_quantity: string;
  unit_cost: string;
  cancelled_quantity: string;
}

export interface PurchaseOrder {
  id: string;
  organization_id: string;
  supplier_id: string;
  warehouse_id: string;
  po_number: string;
  status: string;
  notes: string | null;
  created_at: string;
  items: PurchaseOrderItem[];
}

export interface PurchaseOrderCreate {
  supplier_id: string;
  warehouse_id: string;
  po_number: string;
  notes?: string | null;
  items: {
    product_id: string;
    quantity: number;
    unit_cost: number;
  }[];
}

export interface DashboardOverview {
  inventory: {
    total_inventory_records: number;
    total_stock_units: string;
    low_stock_count: number;
    warehouse_count: number;
  };

  purchases: {
    status: string;
    order_count: number;
  }[];

  products: {
    total_products: number;
    active_products: number;
    inactive_products: number;
  };
}

export interface LowStockItem {
  id: string;
  product_id: string;
  warehouse_id: string;
  quantity: string;
  minimum_stock: string;
}
