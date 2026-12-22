import api from "./api";

export interface OrderItem {
  id: string;
  product_name: string;
  sku: string;
  quantity: number;
  unit_price: number;
  subtotal: number;
}

export interface Order {
  id: string;
  order_number: string;
  status: string;
  payment_status: string;
  payment_method: string;
  subtotal: number;
  shipping_cost: number;
  total: number;
  created_at: string;
  items: OrderItem[];
  shipments: unknown[];
}

export async function getMyOrder(orderNumber: string): Promise<Order> {
  const response = await api.get<Order>(
    `/api/v1/orders/${encodeURIComponent(orderNumber)}`
  );

  return response.data;
}