import { api } from "./client";

import type {
  Product,
  ProductCreate,
  ProductUpdate,
  Warehouse,
  WarehouseCreate,
  Inventory,
  StockOperation,
  StockTransfer,
  StockMovement,
  Supplier,
  SupplierCreate,
  SupplierUpdate,
  PurchaseOrder,
  PurchaseOrderCreate,
  DashboardOverview,
  LowStockItem,
} from "../types";

const org = (organizationId: string) =>
  `/organizations/${organizationId}`;

export const productsApi = {
  list: async (orgId: string) =>
    (await api.get<Product[]>(
      `${org(orgId)}/products/`
    )).data,

  create: async (
    orgId: string,
    data: ProductCreate
  ) =>
    (await api.post<Product>(
      `${org(orgId)}/products/`,
      data
    )).data,

  update: async (
    orgId: string,
    id: string,
    data: ProductUpdate
  ) =>
    (await api.patch<Product>(
      `${org(orgId)}/products/${id}`,
      data
    )).data,

  deactivate: async (
    orgId: string,
    id: string
  ) =>
    (await api.delete<Product>(
      `${org(orgId)}/products/${id}`
    )).data,
};

export const warehousesApi = {
  list: async (orgId: string) =>
    (await api.get<Warehouse[]>(
      `${org(orgId)}/warehouses/`
    )).data,

  create: async (
    orgId: string,
    data: WarehouseCreate
  ) =>
    (await api.post<Warehouse>(
      `${org(orgId)}/warehouses/`,
      data
    )).data,

  update: async (
    orgId: string,
    id: string,
    data: Partial<WarehouseCreate>
  ) =>
    (await api.patch<Warehouse>(
      `${org(orgId)}/warehouses/${id}`,
      data
    )).data,

  deactivate: async (
    orgId: string,
    id: string
  ) =>
    (await api.delete<Warehouse>(
      `${org(orgId)}/warehouses/${id}`
    )).data,
};

export const inventoryApi = {
  list: async (
    orgId: string,
    warehouseId?: string,
    productId?: string
  ) =>
    (await api.get<Inventory[]>(
      `${org(orgId)}/inventory/`,
      {
        params: {
          warehouse_id: warehouseId,
          product_id: productId,
        },
      }
    )).data,

  movements: async (
    orgId: string,
    inventoryId: string
  ) =>
    (await api.get<StockMovement[]>(
      `${org(orgId)}/inventory/${inventoryId}/movements`
    )).data,

  receive: async (
    orgId: string,
    warehouseId: string,
    data: StockOperation
  ) =>
    (await api.post<StockMovement>(
      `${org(orgId)}/inventory/warehouses/${warehouseId}/receive`,
      data
    )).data,

  issue: async (
    orgId: string,
    warehouseId: string,
    data: StockOperation
  ) =>
    (await api.post<StockMovement>(
      `${org(orgId)}/inventory/warehouses/${warehouseId}/issue`,
      data
    )).data,

  transfer: async (
    orgId: string,
    data: StockTransfer
  ) =>
    (await api.post<StockMovement[]>(
      `${org(orgId)}/inventory/transfer`,
      data
    )).data,
};

export const suppliersApi = {
  list: async (orgId: string) =>
    (await api.get<Supplier[]>(
      `${org(orgId)}/suppliers/`
    )).data,

  create: async (
    orgId: string,
    data: SupplierCreate
  ) =>
    (await api.post<Supplier>(
      `${org(orgId)}/suppliers/`,
      data
    )).data,

  update: async (
    orgId: string,
    id: string,
    data: SupplierUpdate
  ) =>
    (await api.patch<Supplier>(
      `${org(orgId)}/suppliers/${id}`,
      data
    )).data,

  deactivate: async (
    orgId: string,
    id: string
  ) =>
    (await api.delete<Supplier>(
      `${org(orgId)}/suppliers/${id}`
    )).data,
};

export const purchaseOrdersApi = {
  list: async (orgId: string) =>
    (await api.get<PurchaseOrder[]>(
      `${org(orgId)}/purchase-orders/`
    )).data,

  create: async (
    orgId: string,
    data: PurchaseOrderCreate
  ) =>
    (await api.post<PurchaseOrder>(
      `${org(orgId)}/purchase-orders/`,
      data
    )).data,

  submit: async (
    orgId: string,
    id: string
  ) =>
    (await api.post<PurchaseOrder>(
      `${org(orgId)}/purchase-orders/${id}/submit`
    )).data,

  receive: async (
    orgId: string,
    orderId: string,
    itemId: string,
    quantity: number
  ) =>
    (await api.post(
      `${org(orgId)}/purchase-orders/${orderId}/items/${itemId}/receive`,
      { quantity }
    )).data,

  cancel: async (
    orgId: string,
    id: string
  ) =>
    (await api.post<PurchaseOrder>(
      `${org(orgId)}/purchase-orders/${id}/cancel`
    )).data,
};

export const dashboardApi = {
  overview: async (orgId: string) =>
    (await api.get<DashboardOverview>(
      `${org(orgId)}/dashboard/overview`
    )).data,

  lowStock: async (orgId: string) =>
    (await api.get<LowStockItem[]>(
      `${org(orgId)}/dashboard/low-stock`
    )).data,

  products: async (orgId: string) =>
    (await api.get(
      `${org(orgId)}/dashboard/products`
    )).data,
};

export const woocommerceApi = {
  createConnection: async (
    orgId: string,
    data: {
      store_url: string;
      consumer_key: string;
      consumer_secret: string;
      default_warehouse_id: string;
    }
  ) =>
    (
      await api.post(
        `${org(orgId)}/woocommerce/connections`,
        data
      )
    ).data,

  listConnections: async (orgId: string) =>
    (
      await api.get(
        `${org(orgId)}/woocommerce/connections`
      )
    ).data,

  syncProducts: async (
  orgId: string,
  connectionId: string
) =>
  (
    await api.post(
      `${org(orgId)}/woocommerce/connections/${connectionId}/sync`
    )
  ).data,
};
