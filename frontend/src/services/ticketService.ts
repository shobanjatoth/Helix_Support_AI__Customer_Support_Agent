















// import api from "./api";

// export interface Ticket {
//   id: string;
//   ticket_number: string;
//   customer_id: string;
//   assigned_agent_id: string | null;
//   order_id: string | null;
//   chat_session_id: string | null;
//   subject: string;
//   description: string;
//   category: string;
//   priority: "low" | "normal" | "high" | "urgent";
//   status:
//     | "open"
//     | "in_progress"
//     | "waiting_on_customer"
//     | "resolved"
//     | "closed";
//   source: string;
//   resolution: string | null;
//   created_at: string;
//   updated_at: string;
//   closed_at: string | null;
// }

// export interface SupportAgent {
//   id: string;
//   email: string;
//   role: string;
//   is_active: boolean;
//   created_at: string;
// }

// export interface TicketUpdate {
//   status?: Ticket["status"];
//   priority?: Ticket["priority"];
//   resolution?: string | null;
//   assigned_agent_id?: string | null;
// }

// export interface CustomerAnalytics {
//   total_customers: number;
//   active_customers: number;
//   inactive_customers: number;
// }

// export interface AgentPerformance {
//   id: string;
//   email: string;
//   is_active: boolean;
//   total_tickets: number;
//   resolved_tickets: number;
//   pending_tickets: number;
// }

// export interface TicketTrend {
//   date: string;
//   tickets: number;
// }

// export interface TicketTrends {
//   days: number;
//   total_tickets: number;
//   data: TicketTrend[];
// }

// // Customer: fetch own tickets
// export async function getMyTickets(): Promise<Ticket[]> {
//   const response = await api.get<Ticket[]>("/api/v1/tickets/my");
//   return response.data;
// }

// // Admin: fetch all tickets
// export async function getAllTickets(): Promise<Ticket[]> {
//   const response = await api.get<Ticket[]>("/api/v1/tickets/assigned");
//   return response.data;
// }

// // Admin: fetch active support agents
// export async function getSupportAgents(): Promise<SupportAgent[]> {
//   const response = await api.get<SupportAgent[]>("/api/v1/admin/agents");
//   return response.data;
// }

// // Admin: update ticket details and assignment
// export async function updateTicket(
//   ticketId: string,
//   data: TicketUpdate
// ): Promise<Ticket> {
//   const response = await api.patch<Ticket>(
//     `/api/v1/tickets/${ticketId}`,
//     data
//   );

//   return response.data;
// }

// // Admin analytics: customer statistics
// export async function getCustomerAnalytics(): Promise<CustomerAnalytics> {
//   const response = await api.get<CustomerAnalytics>(
//     "/api/v1/admin/analytics/customers"
//   );
//   return response.data;
// }

// // Admin analytics: agent performance
// export async function getAgentPerformance(): Promise<AgentPerformance[]> {
//   const response = await api.get<AgentPerformance[]>(
//     "/api/v1/admin/analytics/agents"
//   );
//   return response.data;
// }

// // Admin analytics: daily ticket trends
// export async function getTicketTrends(
//   days: number = 7
// ): Promise<TicketTrends> {
//   const response = await api.get<TicketTrends>(
//     "/api/v1/admin/analytics/ticket-trends",
//     { params: { days } }
//   );
//   return response.data;
// }
































import api from "./api";

export interface Ticket {
  id: string;
  ticket_number: string;
  customer_id: string;
  assigned_agent_id: string | null;
  order_id: string | null;
  chat_session_id: string | null;
  subject: string;
  description: string;
  category: string;
  priority: "low" | "normal" | "high" | "urgent";
  status:
    | "open"
    | "in_progress"
    | "waiting_on_customer"
    | "resolved"
    | "closed";
  source: string;
  resolution: string | null;
  created_at: string;
  updated_at: string;
  closed_at: string | null;
}

export interface TicketMessage {
  id: string;
  ticket_id: string;
  sender_id: string;
  message: string;
  created_at: string;
}

export interface SupportAgent {
  id: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

export interface TicketUpdate {
  status?: Ticket["status"];
  priority?: Ticket["priority"];
  resolution?: string | null;
  assigned_agent_id?: string | null;
}

export interface CustomerAnalytics {
  total_customers: number;
  active_customers: number;
  inactive_customers: number;
}

export interface AgentPerformance {
  id: string;
  email: string;
  is_active: boolean;
  total_tickets: number;
  resolved_tickets: number;
  pending_tickets: number;
}

export interface TicketTrend {
  date: string;
  tickets: number;
}

export interface TicketTrends {
  days: number;
  total_tickets: number;
  data: TicketTrend[];
}

// Customer: fetch own tickets
export async function getMyTickets(): Promise<Ticket[]> {
  const response = await api.get<Ticket[]>("/api/v1/tickets/my");
  return response.data;
}

// Admin: fetch all tickets
export async function getAllTickets(): Promise<Ticket[]> {
  const response = await api.get<Ticket[]>("/api/v1/tickets/assigned");
  return response.data;
}

// Admin: fetch active support agents
export async function getSupportAgents(): Promise<SupportAgent[]> {
  const response = await api.get<SupportAgent[]>("/api/v1/admin/agents");
  return response.data;
}

// Admin: update ticket details and assignment
export async function updateTicket(
  ticketId: string,
  data: TicketUpdate
): Promise<Ticket> {
  const response = await api.patch<Ticket>(
    `/api/v1/tickets/${ticketId}`,
    data
  );

  return response.data;
}

// Fetch ticket conversation
export async function getTicketMessages(
  ticketId: string
): Promise<TicketMessage[]> {
  const response = await api.get<TicketMessage[]>(
    `/api/v1/tickets/${ticketId}/messages`
  );

  return response.data;
}

// Send a ticket conversation message
export async function sendTicketMessage(
  ticketId: string,
  message: string
): Promise<TicketMessage> {
  const response = await api.post<TicketMessage>(
    `/api/v1/tickets/${ticketId}/messages`,
    { message }
  );

  return response.data;
}

// Admin analytics: customer statistics
export async function getCustomerAnalytics(): Promise<CustomerAnalytics> {
  const response = await api.get<CustomerAnalytics>(
    "/api/v1/admin/analytics/customers"
  );
  return response.data;
}

// Admin analytics: agent performance
export async function getAgentPerformance(): Promise<AgentPerformance[]> {
  const response = await api.get<AgentPerformance[]>(
    "/api/v1/admin/analytics/agents"
  );
  return response.data;
}

// Admin analytics: daily ticket trends
export async function getTicketTrends(
  days: number = 7
): Promise<TicketTrends> {
  const response = await api.get<TicketTrends>(
    "/api/v1/admin/analytics/ticket-trends",
    { params: { days } }
  );
  return response.data;
}
