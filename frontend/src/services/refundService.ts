import api from "./api";

export type RefundStatus =
  | "requested"
  | "approved"
  | "rejected"
  | "processing"
  | "completed"
  | "failed";

export interface Refund {
  id: string;
  order_id: string;
  order_item_id: string | null;
  quantity: number | null;
  amount: string;
  reason: string;
  status: RefundStatus;
  transaction_reference: string | null;
  assigned_agent_id: string | null;
  reviewed_by: string | null;
  reviewed_at: string | null;
  decision_notes: string | null;
  created_at: string;
  updated_at: string;
}

export interface RefundRequestCreate {
  order_number: string;
  order_item_id: string;
  quantity: number;
  reason: string;
}

// Customer: create a refund request
export async function createRefundRequest(
  data: RefundRequestCreate
): Promise<Refund> {
  const response = await api.post<Refund>(
    "/api/v1/refunds",
    data
  );

  return response.data;
}

// Customer: fetch own refund requests
export async function getMyRefunds(): Promise<Refund[]> {
  const response = await api.get<Refund[]>(
    "/api/v1/refunds/my"
  );

  return response.data;
}

// Support agent/admin: fetch pending refund requests
export async function getPendingRefunds(): Promise<Refund[]> {
  const response = await api.get<Refund[]>(
    "/api/v1/refunds/pending"
  );

  return response.data;
}

// Fetch a specific refund
export async function getRefund(
  refundId: string
): Promise<Refund> {
  const response = await api.get<Refund>(
    `/api/v1/refunds/${refundId}`
  );

  return response.data;
}






export async function reviewRefund(
  refundId: string,
  data: {
    status: "approved" | "rejected";
    decision_notes: string;
  }
): Promise<Refund> {
  const response = await api.patch<Refund>(
    `/api/v1/refunds/${refundId}/review`,
    data
  );

  return response.data;
}




