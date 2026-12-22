
import { useEffect, useState, type FormEvent } from "react";
import {
  MessageCircle,
  Plus,
  Send,
  LogOut,
  User as UserIcon,
  Bot,
  LoaderCircle,
  Ticket as TicketIcon,
  ArrowLeft,
  RefreshCw,
  CalendarDays,
  ClipboardList,
  Save,
  X,
  Users,
  TrendingUp,
  BarChart3,
  Activity,
  MessagesSquare,
} from "lucide-react";

import api from "./services/api";

import {
  getMyTickets,
  getAllTickets,
  getSupportAgents,
  updateTicket,
  getCustomerAnalytics,
  getAgentPerformance,
  getTicketTrends,
  getTicketMessages,
  sendTicketMessage,
  type Ticket,
  type TicketMessage,
  type SupportAgent,
  type CustomerAnalytics,
  type AgentPerformance,
  type TicketTrends,
} from "./services/ticketService";




import {
  createRefundRequest,
  getMyRefunds,
  getPendingRefunds,
  reviewRefund,
  type Refund,
} from "./services/refundService";



// import {
//   createRefundRequest,
//   getMyRefunds,
//   type Refund,
// } from "./services/refundService";

import {
  getMyOrder,
  type Order,
} from "./services/orderService";

import "./App.css";

interface User {
  id: string;
  email: string;
  role: string;
  is_active: boolean;
  is_verified: boolean;
}

interface ChatSession {
  id: string;
  title: string;
  status: string;
  created_at: string;
  updated_at: string;
}

interface ChatMessage {
  id: string;
  session_id: string;
  role: string;
  content: string;
  provider?: string | null;
  model?: string | null;
  sources?: any[] | null;
  created_at: string;
}

type ActiveView =
  | "chat"
  | "tickets"
  | "refunds"
  | "agentTickets"
  | "adminTickets";

interface TicketConversationProps {
  ticket: Ticket;
  currentUser: User;
  onClose: () => void;
}

function TicketConversation({
  ticket,
  currentUser,
  onClose,
}: TicketConversationProps) {
  const [conversation, setConversation] = useState<TicketMessage[]>([]);
  const [messageText, setMessageText] = useState("");
  const [loadingConversation, setLoadingConversation] = useState(true);
  const [sending, setSending] = useState(false);
  const [conversationError, setConversationError] = useState("");
  const [refreshTrigger, setRefreshTrigger] = useState(0);

  const isClosed =
    ticket.status === "resolved" || ticket.status === "closed";

  useEffect(() => {
    let cancelled = false;
    let isFetching = false;

    const fetchMessages = async (showLoading: boolean) => {
      if (isFetching) return;

      isFetching = true;

      if (showLoading) {
        setLoadingConversation(true);
      }

      try {
        const data = await getTicketMessages(ticket.id);

        if (!cancelled) {
          setConversation(data);
          setConversationError("");
        }
      } catch (err: any) {
        if (!cancelled && showLoading) {
          setConversationError(
            err.response?.data?.detail ||
              "Unable to load ticket conversation."
          );
        }
      } finally {
        isFetching = false;

        if (!cancelled && showLoading) {
          setLoadingConversation(false);
        }
      }
    };

    fetchMessages(true);

    const interval = window.setInterval(() => {
      fetchMessages(false);
    }, 5000);

    return () => {
      cancelled = true;
      window.clearInterval(interval);
    };
  }, [ticket.id, refreshTrigger]);

  const loadConversation = () => {
    setRefreshTrigger((previous) => previous + 1);
  };

  const handleSendMessage = async (
    event: FormEvent<HTMLFormElement>
  ) => {
    event.preventDefault();

    const content = messageText.trim();

    if (!content || sending || isClosed) return;

    setSending(true);
    setConversationError("");

    try {
      const savedMessage = await sendTicketMessage(
        ticket.id,
        content
      );

      setConversation((previous) => {
        if (previous.some((message) => message.id === savedMessage.id)) {
          return previous;
        }

        return [...previous, savedMessage];
      });

      setMessageText("");
    } catch (err: any) {
      setConversationError(
        err.response?.data?.detail ||
          "Unable to send message. Please try again."
      );
    } finally {
      setSending(false);
    }
  };

  const formatMessageTime = (date: string) =>
    new Date(date).toLocaleString("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit",
    });

  const getSenderName = (message: TicketMessage) => {
    if (message.sender_id === currentUser.id) {
      return "You";
    }

    if (message.sender_id === ticket.customer_id) {
      return "Customer";
    }

    if (message.sender_id === ticket.assigned_agent_id) {
      return "Support Agent";
    }

    return "Support Team";
  };

  return (
    <section className="ticket-conversation">
      <div className="ticket-conversation-header">
        <div>
          <h3>
            <MessagesSquare size={20} />
            Ticket Conversation
          </h3>
          <p>
            {ticket.ticket_number} · {ticket.subject}
          </p>
        </div>

        <button
          type="button"
          className="agent-close-button"
          onClick={onClose}
          aria-label="Close conversation"
        >
          <X size={19} />
        </button>
      </div>

      <div className="ticket-conversation-toolbar">
        <span className={`ticket-status status-${ticket.status}`}>
          {ticket.status.replaceAll("_", " ")}
        </span>

        <span className="conversation-live-status">
          ● Live · Refreshes every 5 seconds
        </span>

        <button
          type="button"
          className="ticket-refresh-button"
          onClick={loadConversation}
          disabled={loadingConversation}
        >
          {loadingConversation ? (
            <LoaderCircle size={16} className="spin" />
          ) : (
            <RefreshCw size={16} />
          )}
          Refresh
        </button>
      </div>

      {conversationError && (
        <div className="chat-error">{conversationError}</div>
      )}

      <div className="ticket-conversation-messages">
        {loadingConversation ? (
          <div className="chat-loading">
            <LoaderCircle size={23} className="spin" />
            Loading conversation...
          </div>
        ) : conversation.length === 0 ? (
          <div className="chat-empty">
            <MessagesSquare size={40} />
            <h3>No Messages Yet</h3>
            <p>Start the conversation about this ticket.</p>
          </div>
        ) : (
          conversation.map((message) => {
            const isOwnMessage =
              message.sender_id === currentUser.id;

            return (
              <div
                key={message.id}
                className={`ticket-message-row ${
                  isOwnMessage ? "ticket-message-own" : ""
                }`}
              >
                <div className="ticket-message-content">
                  <div className="ticket-message-meta">
                    <strong>{getSenderName(message)}</strong>
                    <span>
                      {formatMessageTime(message.created_at)}
                    </span>
                  </div>

                  <div className="ticket-message-bubble">
                    {message.message}
                  </div>
                </div>
              </div>
            );
          })
        )}
      </div>

      {isClosed ? (
        <div className="ticket-conversation-closed">
          <X size={17} />
          This ticket is resolved or closed. New messages are disabled.
        </div>
      ) : (
        <form
          className="ticket-conversation-input"
          onSubmit={handleSendMessage}
        >
          <textarea
            value={messageText}
            onChange={(event) => setMessageText(event.target.value)}
            placeholder="Write a message..."
            maxLength={5000}
            rows={2}
            disabled={sending}
          />

          <button
            type="submit"
            disabled={!messageText.trim() || sending}
            aria-label="Send ticket message"
          >
            {sending ? (
              <LoaderCircle size={19} className="spin" />
            ) : (
              <Send size={19} />
            )}
          </button>
        </form>
      )}

      <p className="ticket-conversation-footer">
        Messages are visible to the customer and authorized support team.
      </p>
    </section>
  );
}



























function RefundManagement() {
  const [refunds, setRefunds] = useState<Refund[]>([]);
  const [selectedRefund, setSelectedRefund] = useState<Refund | null>(null);
  const [decisionNotes, setDecisionNotes] = useState("");
  const [loading, setLoading] = useState(true);
  const [reviewing, setReviewing] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const loadRefunds = async () => {
    try {
      setLoading(true);
      setError("");
      const data = await getPendingRefunds();
      setRefunds(data);
    } catch (err: any) {
      setError(err.response?.data?.detail || "Failed to load pending refunds.");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadRefunds();
  }, []);

  const handleReview = async (status: "approved" | "rejected") => {
    if (!selectedRefund) return;

    if (decisionNotes.trim().length < 5) {
      setError("Please enter decision notes (at least 5 characters).");
      return;
    }

    try {
      setReviewing(true);
      setError("");
      setSuccess("");

      await reviewRefund(selectedRefund.id, {
        status,
        decision_notes: decisionNotes.trim(),
      });

      setSuccess(`Refund ${status} successfully.`);
      setSelectedRefund(null);
      setDecisionNotes("");
      await loadRefunds();
    } catch (err: any) {
      setError(err.response?.data?.detail || "Failed to review refund.");
    } finally {
      setReviewing(false);
    }
  };

  return (
    <section className="refund-management">
      <div className="section-header">
        <div>
          <h2>Refund Management</h2>
          <p>Review and manage pending customer refund requests.</p>
        </div>

        <button onClick={loadRefunds} disabled={loading}>
          <RefreshCw size={16} />
          Refresh
        </button>
      </div>

      {error && <p className="error-message">{error}</p>}
      {success && <p className="success-message">{success}</p>}

      {loading ? (
        <p>Loading refund requests...</p>
      ) : refunds.length === 0 ? (
        <p>No pending refund requests.</p>
      ) : (
        <div className="refund-list">
          {refunds.map((refund) => (
            <button
              key={refund.id}
              className="refund-item"
              onClick={() => {
                setSelectedRefund(refund);
                setDecisionNotes("");
                setError("");
                setSuccess("");
              }}
            >
              <span>Refund #{refund.id.slice(0, 8)}</span>
              <span>₹{Number(refund.amount).toFixed(2)}</span>
              <span>{refund.status}</span>
              <span>View details →</span>
            </button>
          ))}
        </div>
      )}

      {selectedRefund && (
        <div className="refund-details">
          <h3>Refund Request Details</h3>

          <p><strong>Refund ID:</strong> {selectedRefund.id}</p>
          <p><strong>Order ID:</strong> {selectedRefund.order_id}</p>
          <p><strong>Amount:</strong> ₹{Number(selectedRefund.amount).toFixed(2)}</p>
          <p><strong>Quantity:</strong> {selectedRefund.quantity ?? "N/A"}</p>
          <p><strong>Reason:</strong> {selectedRefund.reason}</p>
          <p><strong>Status:</strong> {selectedRefund.status}</p>
          <p>
            <strong>Requested:</strong>{" "}
            {new Date(selectedRefund.created_at).toLocaleString()}
          </p>

          <label htmlFor="refund-decision-notes">Decision notes</label>
          <textarea
            id="refund-decision-notes"
            value={decisionNotes}
            onChange={(e) => setDecisionNotes(e.target.value)}
            placeholder="Enter the reason for approving or rejecting..."
            minLength={5}
            maxLength={2000}
          />

          <div className="refund-actions">
            <button
              onClick={() => handleReview("approved")}
              disabled={reviewing}
            >
              Approve
            </button>

            <button
              onClick={() => handleReview("rejected")}
              disabled={reviewing}
            >
              Reject
            </button>

            <button
              onClick={() => setSelectedRefund(null)}
              disabled={reviewing}
            >
              Close
            </button>
          </div>
        </div>
      )}
    </section>
  );
}















// =====================================================
// MAIN APPLICATION
// =====================================================

function App() {
  // Authentication
  const [user, setUser] = useState<User | null>(null);
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [fullName, setFullName] = useState("");
  const [phone, setPhone] = useState("");

  // Customer chat
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSession, setActiveSession] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [newMessage, setNewMessage] = useState("");

  // Tickets
  const [tickets, setTickets] = useState<Ticket[]>([]);
  const [activeView, setActiveView] = useState<ActiveView>("chat");
  const [conversationTicket, setConversationTicket] =
    useState<Ticket | null>(null);

  // Customer refunds
  const [refunds, setRefunds] = useState<Refund[]>([]);
  const [refundOrder, setRefundOrder] = useState<Order | null>(null);
  const [loadingRefunds, setLoadingRefunds] = useState(false);
  const [loadingOrder, setLoadingOrder] = useState(false);
  const [refundOrderNumber, setRefundOrderNumber] = useState("");
  const [refundItemId, setRefundItemId] = useState("");
  const [refundQuantity, setRefundQuantity] = useState(1);
  const [refundReason, setRefundReason] = useState("");
  const [submittingRefund, setSubmittingRefund] = useState(false);

  // Admin dashboard
  const [agents, setAgents] = useState<SupportAgent[]>([]);
  const [loadingAgents, setLoadingAgents] = useState(false);
  const [adminFilter, setAdminFilter] = useState("all");
  const [editAssignedAgent, setEditAssignedAgent] = useState("");

  // Admin analytics
  const [customerAnalytics, setCustomerAnalytics] =
    useState<CustomerAnalytics | null>(null);
  const [agentPerformance, setAgentPerformance] =
    useState<AgentPerformance[]>([]);
  const [ticketTrends, setTicketTrends] =
    useState<TicketTrends | null>(null);
  const [loadingAnalytics, setLoadingAnalytics] = useState(false);

  // Ticket editor
  const [selectedTicket, setSelectedTicket] = useState<string | null>(null);
  const [editStatus, setEditStatus] =
    useState<Ticket["status"]>("open");
  const [editPriority, setEditPriority] =
    useState<Ticket["priority"]>("normal");
  const [editResolution, setEditResolution] = useState("");

  // Loading states
  const [loading, setLoading] = useState(false);
  const [checkingAuth, setCheckingAuth] = useState(true);
  const [loadingMessages, setLoadingMessages] = useState(false);
  const [loadingTickets, setLoadingTickets] = useState(false);
  const [savingTicket, setSavingTicket] = useState(false);

  // Notifications
  const [error, setError] = useState("");
  const [authMessage, setAuthMessage] = useState("");
  const [successMessage, setSuccessMessage] = useState("");

  const isAgent = user?.role === "support_agent";
  const isAdmin = user?.role === "admin";

  const formatDate = (date: string) =>
    new Date(date).toLocaleDateString("en-IN", {
      day: "numeric",
      month: "short",
      year: "numeric",
    });

  const formatTrendDate = (date: string) =>
    new Date(`${date}T00:00:00`).toLocaleDateString("en-IN", {
      day: "numeric",
      month: "short",
    });

  // Open a ticket conversation.
  const openTicketConversation = (ticket: Ticket) => {
    setConversationTicket(ticket);
    setError("");
    setSuccessMessage("");
  };

  // Load agent tickets.
  const loadAgentTickets = async () => {
    setError("");
    setLoadingTickets(true);

    try {
      const response = await api.get<Ticket[]>(
        "/api/v1/tickets/assigned"
      );
      setTickets(response.data);
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
          "Unable to load assigned tickets."
      );
    } finally {
      setLoadingTickets(false);
    }
  };

  // Load admin dashboard.
  const loadAdminDashboard = async () => {
    setError("");
    setLoadingTickets(true);
    setLoadingAgents(true);
    setLoadingAnalytics(true);

    try {
      const [
        ticketData,
        agentData,
        customerData,
        performanceData,
        trendsData,
      ] = await Promise.all([
        getAllTickets(),
        getSupportAgents(),
        getCustomerAnalytics(),
        getAgentPerformance(),
        getTicketTrends(7),
      ]);

      setTickets(ticketData);
      setAgents(agentData);
      setCustomerAnalytics(customerData);
      setAgentPerformance(performanceData);
      setTicketTrends(trendsData);
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
          "Unable to load admin dashboard and analytics."
      );
    } finally {
      setLoadingTickets(false);
      setLoadingAgents(false);
      setLoadingAnalytics(false);
    }
  };

  // Load customer tickets.
  const loadTickets = async () => {
    setError("");
    setSuccessMessage("");
    setActiveView("tickets");
    setLoadingTickets(true);
    setConversationTicket(null);

    try {
      const data = await getMyTickets();
      setTickets(data);
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
          "Unable to load your support tickets."
      );
    } finally {
      setLoadingTickets(false);
    }
  };

  // Load customer's refund history.
  const loadRefunds = async () => {
    setError("");
    setSuccessMessage("");
    setActiveView("refunds");
    setConversationTicket(null);
    setLoadingRefunds(true);

    try {
      const data = await getMyRefunds();
      setRefunds(data);
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
          "Unable to load your refund requests."
      );
    } finally {
      setLoadingRefunds(false);
    }
  };

  // Look up an order before creating a refund.
  const lookupRefundOrder = async () => {
    const orderNumber = refundOrderNumber.trim();

    if (!orderNumber) {
      setError("Please enter your order number.");
      return;
    }

    setError("");
    setSuccessMessage("");
    setRefundOrder(null);
    setRefundItemId("");
    setRefundQuantity(1);
    setLoadingOrder(true);

    try {
      const order = await getMyOrder(orderNumber);

      setRefundOrder(order);

      if (order.items.length > 0) {
        setRefundItemId(order.items[0].id);
      } else {
        setError("This order does not contain any items.");
      }
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
          "Unable to find this order."
      );
    } finally {
      setLoadingOrder(false);
    }
  };

  // Submit a customer refund request.
  const handleRefundSubmit = async (
    event: FormEvent<HTMLFormElement>
  ) => {
    event.preventDefault();

    if (!refundOrder || !refundItemId) {
      setError("Please look up an order and select an item.");
      return;
    }

    if (refundReason.trim().length < 10) {
      setError("Please provide at least 10 characters for the reason.");
      return;
    }

    const selectedItem = refundOrder.items.find(
      (item) => item.id === refundItemId
    );

    if (!selectedItem) {
      setError("Please select a valid order item.");
      return;
    }

    if (
      refundQuantity < 1 ||
      refundQuantity > selectedItem.quantity
    ) {
      setError(
        `Quantity must be between 1 and ${selectedItem.quantity}.`
      );
      return;
    }

    setSubmittingRefund(true);
    setError("");
    setSuccessMessage("");

    try {
      await createRefundRequest({
        order_number: refundOrder.order_number,
        order_item_id: refundItemId,
        quantity: refundQuantity,
        reason: refundReason.trim(),
      });

      // The request is created successfully. Refresh history separately
      // so a history-refresh failure does not misreport submission failure.
      setSuccessMessage(
        "Your refund request has been submitted successfully."
      );

      setRefundOrder(null);
      setRefundOrderNumber("");
      setRefundItemId("");
      setRefundQuantity(1);
      setRefundReason("");

      try {
        const updatedRefunds = await getMyRefunds();
        setRefunds(updatedRefunds);
      } catch {
        setError(
          "Your refund request was submitted, but refund history could not be refreshed."
        );
      }
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
          "Unable to submit your refund request."
      );
    } finally {
      setSubmittingRefund(false);
    }
  };

  // Check authentication.
  useEffect(() => {
    api
      .get<User>("/api/v1/auth/me")
      .then((response) => setUser(response.data))
      .catch(() => setUser(null))
      .finally(() => setCheckingAuth(false));
  }, []);

  // Load dashboard based on role.
  useEffect(() => {
    if (!user) {
      setSessions([]);
      setActiveSession(null);
      setMessages([]);
      setTickets([]);
      setAgents([]);
      setRefunds([]);
      setRefundOrder(null);
      setCustomerAnalytics(null);
      setAgentPerformance([]);
      setTicketTrends(null);
      setSelectedTicket(null);
      setConversationTicket(null);
      setActiveView("chat");
      return;
    }

    if (user.role === "support_agent") {
      setActiveView("agentTickets");
      loadAgentTickets();
      return;
    }

    if (user.role === "admin") {
      setActiveView("adminTickets");
      setActiveSession(null);
      setMessages([]);
      loadAdminDashboard();
      return;
    }

    setActiveView("chat");

    api
      .get<ChatSession[]>("/api/v1/chat/sessions")
      .then((response) => {
        setSessions(response.data);

        if (response.data.length > 0) {
          setActiveSession(response.data[0].id);
        } else {
          setActiveSession(null);
        }
      })
      .catch(() => setError("Unable to load chat sessions."));
  }, [user]);

  // Load customer chat messages.
  useEffect(() => {
    if (!activeSession || !user || user.role !== "customer") {
      setMessages([]);
      return;
    }

    let cancelled = false;
    setLoadingMessages(true);

    api
      .get<ChatMessage[]>(
        `/api/v1/chat/sessions/${activeSession}/messages`
      )
      .then((response) => {
        if (!cancelled) {
          setMessages(response.data);
        }
      })
      .catch(() => {
        if (!cancelled) {
          setError("Unable to load conversation messages.");
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoadingMessages(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [activeSession, user]);

  // Authentication.
  const handleAuth = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();

    setError("");
    setAuthMessage("");
    setLoading(true);

    try {
      const endpoint =
        mode === "login"
          ? "/api/v1/auth/login"
          : "/api/v1/auth/signup";

      const payload =
        mode === "login"
          ? { email, password }
          : {
              email,
              password,
              full_name: fullName,
              phone: phone || null,
            };

      const response = await api.post(endpoint, payload);

      setUser(response.data.user);
      setPassword("");
      setAuthMessage("Authentication successful.");
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
          "Something went wrong. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  // Logout.
  const handleLogout = async () => {
    setLoading(true);
    setError("");

    try {
      await api.post("/api/v1/auth/logout");

      setUser(null);
      setPassword("");
      setSessions([]);
      setMessages([]);
      setTickets([]);
      setAgents([]);
      setRefunds([]);
      setRefundOrder(null);
      setCustomerAnalytics(null);
      setAgentPerformance([]);
      setTicketTrends(null);
      setActiveSession(null);
      setSelectedTicket(null);
      setConversationTicket(null);
      setEditAssignedAgent("");
      setActiveView("chat");
    } catch {
      setError("Logout failed. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  // Create customer chat.
  const createNewChat = async () => {
    setError("");
    setLoading(true);
    setActiveView("chat");
    setConversationTicket(null);

    try {
      const response = await api.post<ChatSession>(
        "/api/v1/chat/sessions",
        { title: "New Conversation" }
      );

      const session = response.data;

      setSessions((previous) => [session, ...previous]);
      setActiveSession(session.id);
      setMessages([]);
      setNewMessage("");
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
          "Unable to create a new chat."
      );
    } finally {
      setLoading(false);
    }
  };

  const openChat = (sessionId: string) => {
    setActiveSession(sessionId);
    setActiveView("chat");
    setConversationTicket(null);
    setError("");
  };

  // Open ticket editor.
  const openAgentTicket = (ticket: Ticket) => {
    setSelectedTicket(ticket.id);
    setEditStatus(ticket.status);
    setEditPriority(ticket.priority);
    setEditResolution(ticket.resolution || "");
    setEditAssignedAgent(ticket.assigned_agent_id || "");
    setSuccessMessage("");
    setError("");
  };

  // Save ticket changes.
  const saveTicketUpdate = async (
    event: FormEvent<HTMLFormElement>
  ) => {
    event.preventDefault();

    if (!selectedTicket) return;

    setSavingTicket(true);
    setError("");
    setSuccessMessage("");

    try {
      const updatedTicket = await updateTicket(selectedTicket, {
        status: editStatus,
        priority: editPriority,
        resolution: editResolution.trim() || null,
        ...(isAdmin
          ? { assigned_agent_id: editAssignedAgent || null }
          : {}),
      });

      setTickets((previous) =>
        previous.map((ticket) =>
          ticket.id === selectedTicket ? updatedTicket : ticket
        )
      );

      if (conversationTicket?.id === updatedTicket.id) {
        setConversationTicket(updatedTicket);
      }

      setSuccessMessage("Ticket updated successfully.");
      setSelectedTicket(null);

      if (isAdmin) {
        const [performanceData, trendsData] = await Promise.all([
          getAgentPerformance(),
          getTicketTrends(7),
        ]);

        setAgentPerformance(performanceData);
        setTicketTrends(trendsData);
      }
    } catch (err: any) {
      setError(
        err.response?.data?.detail ||
          "Unable to update ticket. Please try again."
      );
    } finally {
      setSavingTicket(false);
    }
  };

  // Send customer message to AI.
  const sendMessage = async (
    event: FormEvent<HTMLFormElement>
  ) => {
    event.preventDefault();

    const content = newMessage.trim();

    if (!content || !activeSession || loading) return;

    setError("");
    setLoading(true);
    setNewMessage("");

    const temporaryMessage: ChatMessage = {
      id: `temp-${Date.now()}`,
      session_id: activeSession,
      role: "customer",
      content,
      created_at: new Date().toISOString(),
    };

    setMessages((previous) => [...previous, temporaryMessage]);

    try {
      const response = await api.post(
        `/api/v1/chat/sessions/${activeSession}/messages`,
        { content }
      );

      const { customer_message, assistant_message } = response.data;

      setMessages((previous) => [
        ...previous.filter(
          (message) => message.id !== temporaryMessage.id
        ),
        customer_message,
        assistant_message,
      ]);

      const sessionsResponse = await api.get<ChatSession[]>(
        "/api/v1/chat/sessions"
      );

      setSessions(sessionsResponse.data);
    } catch (err: any) {
      setMessages((previous) =>
        previous.filter(
          (message) => message.id !== temporaryMessage.id
        )
      );

      setNewMessage(content);

      setError(
        err.response?.data?.detail ||
          "The support AI is temporarily unavailable. Please try again."
      );
    } finally {
      setLoading(false);
    }
  };

  // Authentication loading.
  if (checkingAuth) {
    return (
      <div className="loading-screen">
        Checking authentication...
      </div>
    );
  }

  // =====================================================
  // LOGIN / SIGNUP
  // =====================================================

  if (!user) {
    return (
      <main className="auth-page">
        <section className="auth-card">
          <div className="brand">
            <h1>Helix Support AI</h1>
            <p>Intelligent Customer Support Platform</p>
          </div>

          <div className="auth-tabs">
            <button
              className={mode === "login" ? "active" : ""}
              onClick={() => {
                setMode("login");
                setError("");
              }}
            >
              Login
            </button>

            <button
              className={mode === "signup" ? "active" : ""}
              onClick={() => {
                setMode("signup");
                setError("");
              }}
            >
              Sign Up
            </button>
          </div>

          <form onSubmit={handleAuth}>
            {mode === "signup" && (
              <>
                <label>Full Name</label>
                <input
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Enter your full name"
                  minLength={2}
                  maxLength={150}
                  required
                />

                <label>Phone (Optional)</label>
                <input
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="Enter phone number"
                  maxLength={20}
                />
              </>
            )}

            <label>Email Address</label>
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="Enter your email"
              required
            />

            <label>Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter your password"
              minLength={mode === "signup" ? 8 : 1}
              maxLength={128}
              required
            />

            {error && <div className="error-message">{error}</div>}

            {authMessage && (
              <div className="success-message">{authMessage}</div>
            )}

            <button className="primary-button" disabled={loading}>
              {loading
                ? "Please wait..."
                : mode === "login"
                  ? "Login"
                  : "Create Account"}
            </button>
          </form>

          <p className="auth-footer">
            Secure authentication powered by Helix Support AI
          </p>
        </section>
      </main>
    );
  }

  // =====================================================
  // ADMIN DASHBOARD
  // =====================================================

  if (isAdmin) {
    const pendingCount = tickets.filter(
      (ticket) =>
        ticket.status === "open" ||
        ticket.status === "in_progress" ||
        ticket.status === "waiting_on_customer"
    ).length;

    const resolvedCount = tickets.filter(
      (ticket) =>
        ticket.status === "resolved" ||
        ticket.status === "closed"
    ).length;

    const filteredTickets =
      adminFilter === "all"
        ? tickets
        : tickets.filter((ticket) => ticket.status === adminFilter);

    const maxTrendCount = Math.max(
      1,
      ...(ticketTrends?.data.map((item) => item.tickets) || [0])
    );

    return (
      <main className="chat-layout">
        <aside className="chat-sidebar">
          <div className="sidebar-brand">
            <ClipboardList size={25} />
            <h2>Helix Support AI</h2>
          </div>

          <div className="agent-sidebar-label">ADMIN WORKSPACE</div>

          <button
            className="new-chat-button active"
            onClick={loadAdminDashboard}
            disabled={loadingTickets || loadingAgents || loadingAnalytics}
          >
            <TicketIcon size={18} />
            All Tickets
          </button>

          <div className="agent-sidebar-info">
            <strong>Administration</strong>
            <span>Monitor tickets and manage support agents.</span>
          </div>

          <div className="sidebar-user">
            <UserIcon size={20} />

            <div className="sidebar-user-info">
              <strong>{user.email}</strong>
              <span>Administrator</span>
            </div>

            <button
              className="logout-icon"
              onClick={handleLogout}
              title="Logout"
              aria-label="Logout"
            >
              <LogOut size={18} />
            </button>
          </div>
        </aside>

        <section className="chat-main">
          <header className="chat-header">
            <div>
              <h2>Admin Dashboard</h2>
              <p>Manage customer support operations</p>
            </div>

            <button
              className="ticket-refresh-button"
              onClick={loadAdminDashboard}
              disabled={loadingTickets || loadingAgents || loadingAnalytics}
            >
              {loadingTickets || loadingAgents || loadingAnalytics ? (
                <LoaderCircle size={18} className="spin" />
              ) : (
                <RefreshCw size={18} />
              )}
              Refresh
            </button>
          </header>

          {error && <div className="chat-error">{error}</div>}

          {successMessage && (
            <div className="success-message agent-success">
              {successMessage}
            </div>
          )}

          <div className="messages-area agent-dashboard">
            <div className="agent-stats">
              <div className="agent-stat-card">
                <span>Total Tickets</span>
                <strong>{tickets.length}</strong>
              </div>

              <div className="agent-stat-card">
                <span>Pending Tickets</span>
                <strong>{pendingCount}</strong>
              </div>

              <div className="agent-stat-card">
                <span>Resolved / Closed</span>
                <strong>{resolvedCount}</strong>
              </div>

              <div className="agent-stat-card">
                <span>Active Agents</span>
                <strong>{agents.length}</strong>
              </div>
            </div>

            <RefundManagement />

            {/* CUSTOMER ANALYTICS */}
            <section className="analytics-section">

              <div className="analytics-heading">
                <div>
                  <h3>
                    <Users size={21} />
                    Customer Analytics
                  </h3>
                  <p>Registered customer account statistics</p>
                </div>
                <span className="analytics-period">All time</span>
              </div>

              {loadingAnalytics ? (
                <div className="analytics-loading">
                  <LoaderCircle size={22} className="spin" />
                  Loading customer analytics...
                </div>
              ) : customerAnalytics ? (
                <div className="analytics-cards">
                  <div className="analytics-card analytics-blue">
                    <div className="analytics-card-icon">
                      <Users size={22} />
                    </div>
                    <span>Total Customers</span>
                    <strong>{customerAnalytics.total_customers}</strong>
                    <small>Registered customer accounts</small>
                  </div>

                  <div className="analytics-card analytics-green">
                    <div className="analytics-card-icon">
                      <Activity size={22} />
                    </div>
                    <span>Active Customers</span>
                    <strong>{customerAnalytics.active_customers}</strong>
                    <small>Currently active accounts</small>
                  </div>

                  <div className="analytics-card analytics-orange">
                    <div className="analytics-card-icon">
                      <UserIcon size={22} />
                    </div>
                    <span>Inactive Customers</span>
                    <strong>{customerAnalytics.inactive_customers}</strong>
                    <small>Inactive customer accounts</small>
                  </div>
                </div>
              ) : (
                <p className="analytics-empty">
                  Customer analytics are not available.
                </p>
              )}
            </section>

            {/* AGENT PERFORMANCE */}
            <section className="analytics-section">
              <div className="analytics-heading">
                <div>
                  <h3>
                    <TrendingUp size={21} />
                    Agent Performance
                  </h3>
                  <p>Ticket workload and resolution statistics</p>
                </div>
              </div>

              {loadingAnalytics ? (
                <div className="analytics-loading">
                  <LoaderCircle size={22} className="spin" />
                  Loading agent performance...
                </div>
              ) : agentPerformance.length === 0 ? (
                <p className="analytics-empty">
                  No agent performance data available.
                </p>
              ) : (
                <div className="analytics-table-wrapper">
                  <table className="analytics-table">
                    <thead>
                      <tr>
                        <th>Support Agent</th>
                        <th>Total Assigned</th>
                        <th>Resolved</th>
                        <th>Pending</th>
                        <th>Availability</th>
                      </tr>
                    </thead>
                    <tbody>
                      {agentPerformance.map((agent) => (
                        <tr key={agent.id}>
                          <td className="analytics-agent-email">
                            <UserIcon size={17} />
                            {agent.email}
                          </td>
                          <td>{agent.total_tickets}</td>
                          <td>
                            <span className="analytics-number-success">
                              {agent.resolved_tickets}
                            </span>
                          </td>
                          <td>
                            <span className="analytics-number-pending">
                              {agent.pending_tickets}
                            </span>
                          </td>
                          <td>
                            <span
                              className={
                                agent.is_active
                                  ? "analytics-active"
                                  : "analytics-inactive"
                              }
                            >
                              {agent.is_active ? "Active" : "Inactive"}
                            </span>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </section>

            {/* TICKET TRENDS */}
            <section className="analytics-section">
              <div className="analytics-heading">
                <div>
                  <h3>
                    <BarChart3 size={21} />
                    Ticket Creation Trends
                  </h3>
                  <p>Number of tickets created each day</p>
                </div>
                <span className="analytics-period">Last 7 days</span>
              </div>

              {loadingAnalytics ? (
                <div className="analytics-loading">
                  <LoaderCircle size={22} className="spin" />
                  Loading ticket trends...
                </div>
              ) : ticketTrends ? (
                <>
                  <div className="trend-summary">
                    <span>Total tickets in this period</span>
                    <strong>{ticketTrends.total_tickets}</strong>
                  </div>

                  <div className="trend-chart">
                    {ticketTrends.data.map((item) => {
                      const barHeight =
                        item.tickets === 0
                          ? 0
                          : Math.max(
                              (item.tickets / maxTrendCount) * 100,
                              8
                            );

                      return (
                        <div className="trend-column" key={item.date}>
                          <div className="trend-bar-area">
                            <span className="trend-value">
                              {item.tickets}
                            </span>
                            <div
                              className="trend-bar"
                              style={{ height: `${barHeight}%` }}
                              title={`${item.tickets} tickets`}
                            />
                          </div>
                          <span className="trend-date">
                            {formatTrendDate(item.date)}
                          </span>
                        </div>
                      );
                    })}
                  </div>
                </>
              ) : (
                <p className="analytics-empty">
                  Ticket trend data is not available.
                </p>
              )}
            </section>

            {/* SUPPORT AGENTS */}
            <div className="admin-agent-panel">
              <h3>Support Agents</h3>

              {loadingAgents ? (
                <p>Loading support agents...</p>
              ) : agents.length === 0 ? (
                <p>No active support agents found.</p>
              ) : (
                <div className="admin-agent-list">
                  {agents.map((agent) => (
                    <div className="admin-agent-item" key={agent.id}>
                      <UserIcon size={20} />
                      <div>
                        <strong>{agent.email}</strong>
                        <span>Active support agent</span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* ADMIN TICKET LIST */}
            <div className="admin-ticket-toolbar">
              <h3>All Customer Tickets</h3>

              <select
                value={adminFilter}
                onChange={(e) => setAdminFilter(e.target.value)}
              >
                <option value="all">All Tickets</option>
                <option value="open">Open</option>
                <option value="in_progress">In Progress</option>
                <option value="waiting_on_customer">Waiting on Customer</option>
                <option value="resolved">Resolved</option>
                <option value="closed">Closed</option>
              </select>
            </div>

            {loadingTickets ? (
              <div className="chat-loading">
                <LoaderCircle size={25} className="spin" />
                Loading all tickets...
              </div>
            ) : filteredTickets.length === 0 ? (
              <div className="chat-empty">
                <TicketIcon size={45} />
                <h2>No Tickets Found</h2>
                <p>No tickets match the selected filter.</p>
              </div>
            ) : (
              <div className="ticket-grid">
                {filteredTickets.map((ticket) => {
                  const assignedAgent = agents.find(
                    (agent) => agent.id === ticket.assigned_agent_id
                  );

                  return (
                    <article className="ticket-card" key={ticket.id}>
                      <div className="ticket-card-header">
                        <div>
                          <span className="ticket-number">
                            {ticket.ticket_number}
                          </span>
                          <h3>{ticket.subject}</h3>
                        </div>

                        <span className={`ticket-status status-${ticket.status}`}>
                          {ticket.status.replaceAll("_", " ")}
                        </span>
                      </div>

                      <p className="ticket-description">
                        {ticket.description}
                      </p>

                      <div className="ticket-details">
                        <div>
                          <span>Customer ID</span>
                          <strong>{ticket.customer_id.slice(0, 8)}...</strong>
                        </div>
                        <div>
                          <span>Category</span>
                          <strong>{ticket.category}</strong>
                        </div>
                        <div>
                          <span>Priority</span>
                          <strong className={`priority-${ticket.priority}`}>
                            {ticket.priority}
                          </strong>
                        </div>
                        <div>
                          <span>Created</span>
                          <strong>
                            <CalendarDays size={14} />
                            {formatDate(ticket.created_at)}
                          </strong>
                        </div>
                      </div>

                      <div className="admin-assignment-info">
                        <strong>Assigned Agent:</strong>{" "}
                        {assignedAgent?.email || "Unassigned"}
                      </div>

                      {ticket.resolution && (
                        <div className="ticket-resolution">
                          <strong>Resolution</strong>
                          <p>{ticket.resolution}</p>
                        </div>
                      )}

                      <button
                        className="agent-manage-button"
                        onClick={() => openTicketConversation(ticket)}
                      >
                        <MessagesSquare size={17} />
                        View Conversation
                      </button>

                      <button
                        className="agent-manage-button"
                        onClick={() => openAgentTicket(ticket)}
                      >
                        Manage Ticket
                      </button>

                      {selectedTicket === ticket.id && (
                        <form
                          className="agent-edit-form"
                          onSubmit={saveTicketUpdate}
                        >
                          <div className="agent-edit-heading">
                            <h3>Manage Ticket</h3>
                            <button
                              type="button"
                              className="agent-close-button"
                              onClick={() => setSelectedTicket(null)}
                              aria-label="Close editor"
                            >
                              <X size={18} />
                            </button>
                          </div>

                          <label>Assign Support Agent</label>
                          <select
                            value={editAssignedAgent}
                            onChange={(e) =>
                              setEditAssignedAgent(e.target.value)
                            }
                          >
                            <option value="">Unassigned</option>
                            {agents.map((agent) => (
                              <option key={agent.id} value={agent.id}>
                                {agent.email}
                              </option>
                            ))}
                          </select>

                          <label>Ticket Status</label>
                          <select
                            value={editStatus}
                            onChange={(e) =>
                              setEditStatus(e.target.value as Ticket["status"])
                            }
                          >
                            <option value="open">Open</option>
                            <option value="in_progress">In Progress</option>
                            <option value="waiting_on_customer">Waiting on Customer</option>
                            <option value="resolved">Resolved</option>
                            <option value="closed">Closed</option>
                          </select>

                          <label>Priority</label>
                          <select
                            value={editPriority}
                            onChange={(e) =>
                              setEditPriority(e.target.value as Ticket["priority"])
                            }
                          >
                            <option value="low">Low</option>
                            <option value="normal">Normal</option>
                            <option value="high">High</option>
                            <option value="urgent">Urgent</option>
                          </select>

                          <label>Resolution Notes</label>
                          <textarea
                            value={editResolution}
                            onChange={(e) => setEditResolution(e.target.value)}
                            placeholder="Enter resolution notes..."
                            rows={4}
                            maxLength={5000}
                          />

                          <button
                            type="submit"
                            className="agent-save-button"
                            disabled={savingTicket}
                          >
                            {savingTicket ? (
                              <LoaderCircle size={17} className="spin" />
                            ) : (
                              <Save size={17} />
                            )}
                            {savingTicket ? "Saving..." : "Save Changes"}
                          </button>
                        </form>
                      )}
                    </article>
                  );
                })}
              </div>
            )}

            {conversationTicket && (
              <TicketConversation
                ticket={conversationTicket}
                currentUser={user}
                onClose={() => setConversationTicket(null)}
              />
            )}
          </div>
        </section>
      </main>
    );
  }

  // =====================================================
  // SUPPORT AGENT DASHBOARD
  // =====================================================

  if (isAgent) {
    const openCount = tickets.filter(
      (ticket) =>
        ticket.status === "open" ||
        ticket.status === "in_progress" ||
        ticket.status === "waiting_on_customer"
    ).length;

    const resolvedCount = tickets.filter(
      (ticket) =>
        ticket.status === "resolved" ||
        ticket.status === "closed"
    ).length;

    return (
      <main className="chat-layout">
        <aside className="chat-sidebar">
          <div className="sidebar-brand">
            <ClipboardList size={25} />
            <h2>Helix Support AI</h2>
          </div>

          <div className="agent-sidebar-label">AGENT WORKSPACE</div>

          <button
            className="new-chat-button active"
            onClick={loadAgentTickets}
          >
            <TicketIcon size={18} />
            Assigned Tickets
          </button>

          <div className="agent-sidebar-info">
            <strong>Ticket Management</strong>
            <span>Review and resolve customer issues.</span>
          </div>

          <div className="sidebar-user">
            <UserIcon size={20} />
            <div className="sidebar-user-info">
              <strong>{user.email}</strong>
              <span>{user.role}</span>
            </div>
            <button
              className="logout-icon"
              onClick={handleLogout}
              title="Logout"
              aria-label="Logout"
            >
              <LogOut size={18} />
            </button>
          </div>
        </aside>

        <section className="chat-main">
          <header className="chat-header">
            <div>
              <h2>Support Agent Dashboard</h2>
              <p>Manage customer complaints and support tickets</p>
            </div>

            <button
              className="ticket-refresh-button"
              onClick={loadAgentTickets}
              disabled={loadingTickets}
            >
              {loadingTickets ? (
                <LoaderCircle size={18} className="spin" />
              ) : (
                <RefreshCw size={18} />
              )}
              Refresh
            </button>
          </header>

          {error && <div className="chat-error">{error}</div>}

          {successMessage && (
            <div className="success-message agent-success">
              {successMessage}
            </div>
          )}

          <div className="messages-area agent-dashboard">
            <div className="agent-stats">
              <div className="agent-stat-card">
                <span>Total Assigned</span>
                <strong>{tickets.length}</strong>
              </div>
              <div className="agent-stat-card">
                <span>Pending Work</span>
                <strong>{openCount}</strong>
              </div>
              <div className="agent-stat-card">
                <span>Resolved / Closed</span>
                <strong>{resolvedCount}</strong>
              </div>
            </div>

            <RefundManagement />

            {loadingTickets ? (
              <div className="chat-loading">
                <LoaderCircle size={25} className="spin" />
                Loading assigned tickets...
              </div>
            ) : tickets.length === 0 ? (
              <div className="chat-empty">
                <TicketIcon size={52} />
                <h2>No Assigned Tickets</h2>
                <p>
                  New customer tickets assigned to you will appear here.
                </p>
              </div>
            ) : (
              <div className="ticket-grid">
                {tickets.map((ticket) => (
                  <article className="ticket-card" key={ticket.id}>
                    <div className="ticket-card-header">
                      <div>
                        <span className="ticket-number">
                          {ticket.ticket_number}
                        </span>
                        <h3>{ticket.subject}</h3>
                      </div>

                      <span className={`ticket-status status-${ticket.status}`}>
                        {ticket.status.replaceAll("_", " ")}
                      </span>
                    </div>

                    <p className="ticket-description">
                      {ticket.description}
                    </p>

                    <div className="ticket-details">
                      <div>
                        <span>Customer ID</span>
                        <strong>{ticket.customer_id.slice(0, 8)}...</strong>
                      </div>
                      <div>
                        <span>Category</span>
                        <strong>{ticket.category}</strong>
                      </div>
                      <div>
                        <span>Priority</span>
                        <strong className={`priority-${ticket.priority}`}>
                          {ticket.priority}
                        </strong>
                      </div>
                      <div>
                        <span>Created</span>
                        <strong>
                          <CalendarDays size={14} />
                          {formatDate(ticket.created_at)}
                        </strong>
                      </div>
                    </div>

                    {ticket.order_id && (
                      <p className="agent-order-info">
                        Related order: {ticket.order_id}
                      </p>
                    )}

                    {ticket.resolution && (
                      <div className="ticket-resolution">
                        <strong>Previous Resolution</strong>
                        <p>{ticket.resolution}</p>
                      </div>
                    )}

                    <button
                      className="agent-manage-button"
                      onClick={() => openTicketConversation(ticket)}
                    >
                      <MessagesSquare size={17} />
                      Open Conversation
                    </button>

                    <button
                      className="agent-manage-button"
                      onClick={() => openAgentTicket(ticket)}
                    >
                      Manage Ticket
                    </button>

                    {selectedTicket === ticket.id && (
                      <form
                        className="agent-edit-form"
                        onSubmit={saveTicketUpdate}
                      >
                        <div className="agent-edit-heading">
                          <h3>Update Ticket</h3>
                          <button
                            type="button"
                            className="agent-close-button"
                            onClick={() => setSelectedTicket(null)}
                            aria-label="Close editor"
                          >
                            <X size={18} />
                          </button>
                        </div>

                        <label>Ticket Status</label>
                        <select
                          value={editStatus}
                          onChange={(e) =>
                            setEditStatus(e.target.value as Ticket["status"])
                          }
                        >
                          <option value="open">Open</option>
                          <option value="in_progress">In Progress</option>
                          <option value="waiting_on_customer">Waiting on Customer</option>
                          <option value="resolved">Resolved</option>
                          <option value="closed">Closed</option>
                        </select>

                        <label>Priority</label>
                        <select
                          value={editPriority}
                          onChange={(e) =>
                            setEditPriority(e.target.value as Ticket["priority"])
                          }
                        >
                          <option value="low">Low</option>
                          <option value="normal">Normal</option>
                          <option value="high">High</option>
                          <option value="urgent">Urgent</option>
                        </select>

                        <label>Resolution Notes</label>
                        <textarea
                          value={editResolution}
                          onChange={(e) => setEditResolution(e.target.value)}
                          placeholder="Write how you handled this complaint..."
                          rows={4}
                          maxLength={5000}
                        />

                        <button
                          type="submit"
                          className="agent-save-button"
                          disabled={savingTicket}
                        >
                          {savingTicket ? (
                            <LoaderCircle size={17} className="spin" />
                          ) : (
                            <Save size={17} />
                          )}
                          {savingTicket ? "Saving..." : "Save Changes"}
                        </button>
                      </form>
                    )}
                  </article>
                ))}
              </div>
            )}

            {conversationTicket && (
              <TicketConversation
                ticket={conversationTicket}
                currentUser={user}
                onClose={() => setConversationTicket(null)}
              />
            )}
          </div>
        </section>
      </main>
    );
  }

  // =====================================================
  // CUSTOMER DASHBOARD
  // =====================================================

  return (
    <main className="chat-layout">
      <aside className="chat-sidebar">
        <div className="sidebar-brand">
          <MessageCircle size={25} />
          <h2>Helix Support AI</h2>
        </div>

        <button
          className="new-chat-button"
          onClick={createNewChat}
          disabled={loading}
        >
          <Plus size={18} />
          New Conversation
        </button>

        <button
          className={`new-chat-button tickets-nav-button ${
            activeView === "tickets" ? "active" : ""
          }`}
          onClick={loadTickets}
          disabled={loadingTickets}
        >
          {loadingTickets ? (
            <LoaderCircle size={18} className="spin" />
          ) : (
            <TicketIcon size={18} />
          )}
          My Tickets
        </button>

        <button
          className={`new-chat-button tickets-nav-button ${
            activeView === "refunds" ? "active" : ""
          }`}
          onClick={loadRefunds}
          disabled={loadingRefunds}
        >
          {loadingRefunds ? (
            <LoaderCircle size={18} className="spin" />
          ) : (
            <RefreshCw size={18} />
          )}
          My Refunds
        </button>

        <div className="session-heading">YOUR CONVERSATIONS</div>

        <div className="session-list">
          {sessions.map((session) => (
            <button
              key={session.id}
              className={`session-item ${
                activeSession === session.id && activeView === "chat"
                  ? "selected"
                  : ""
              }`}
              onClick={() => openChat(session.id)}
            >
              <MessageCircle size={17} />
              <span>{session.title}</span>
            </button>
          ))}

          {sessions.length === 0 && (
            <p className="empty-sessions">No conversations yet.</p>
          )}
        </div>

        <div className="sidebar-user">
          <UserIcon size={20} />
          <div className="sidebar-user-info">
            <strong>{user.email}</strong>
            <span>{user.role}</span>
          </div>
          <button
            className="logout-icon"
            onClick={handleLogout}
            title="Logout"
            aria-label="Logout"
          >
            <LogOut size={18} />
          </button>
        </div>
      </aside>

      <section className="chat-main">
        {/* =========================================
            CUSTOMER REFUNDS
        ========================================= */}

        {activeView === "refunds" ? (
          <>
            <header className="chat-header">
              <div>
                <h2>My Refunds</h2>
                <p>Request and track refunds for eligible orders</p>
              </div>

              <button
                className="ticket-refresh-button"
                onClick={loadRefunds}
                disabled={loadingRefunds}
              >
                {loadingRefunds ? (
                  <LoaderCircle size={18} className="spin" />
                ) : (
                  <RefreshCw size={18} />
                )}
                Refresh
              </button>
            </header>

            {error && <div className="chat-error">{error}</div>}

            {successMessage && (
              <div className="success-message">
                {successMessage}
              </div>
            )}

            <div className="messages-area tickets-page">
              {/* NEW REFUND REQUEST */}
              <section className="analytics-section">
                <div className="analytics-heading">
                  <div>
                    <h3>Request a Refund</h3>
                    <p>
                      Look up your order and select the item you want
                      to request a refund for.
                    </p>
                  </div>
                </div>

                <div className="agent-edit-form">
                  <label htmlFor="refund-order-number">
                    Order Number
                  </label>

                  <div className="refund-order-lookup">
                    <input
                      id="refund-order-number"
                      value={refundOrderNumber}
                      onChange={(event) =>
                        setRefundOrderNumber(event.target.value)
                      }
                      placeholder="Example: HELIX-ORD-0001"
                      maxLength={50}
                      disabled={loadingOrder || submittingRefund}
                    />

                    <button
                      type="button"
                      className="agent-manage-button"
                      onClick={lookupRefundOrder}
                      disabled={
                        !refundOrderNumber.trim() ||
                        loadingOrder ||
                        submittingRefund
                      }
                    >
                      {loadingOrder ? (
                        <LoaderCircle size={17} className="spin" />
                      ) : (
                        <RefreshCw size={17} />
                      )}
                      Find Order
                    </button>
                  </div>

                  {refundOrder && (
                    <form onSubmit={handleRefundSubmit}>
                      <div className="ticket-resolution">
                        <strong>
                          Order: {refundOrder.order_number}
                        </strong>
                        <p>
                          Order status: {refundOrder.status}
                        </p>
                        <p>
                          Payment status: {refundOrder.payment_status}
                        </p>
                      </div>

                      <label htmlFor="refund-product">
                        Select Product
                      </label>

                      <select
                        id="refund-product"
                        value={refundItemId}
                        onChange={(event) => {
                          setRefundItemId(event.target.value);
                          setRefundQuantity(1);
                        }}
                        required
                      >
                        {refundOrder.items.map((item) => (
                          <option key={item.id} value={item.id}>
                            {item.product_name} — Quantity: {item.quantity}
                            {" — "}₹{item.unit_price.toFixed(2)}
                          </option>
                        ))}
                      </select>

                      <label htmlFor="refund-quantity">
                        Refund Quantity
                      </label>

                      <input
                        id="refund-quantity"
                        type="number"
                        min={1}
                        max={
                          refundOrder.items.find(
                            (item) => item.id === refundItemId
                          )?.quantity || 1
                        }
                        value={refundQuantity}
                        onChange={(event) =>
                          setRefundQuantity(
                            Number(event.target.value)
                          )
                        }
                        required
                      />

                      <label htmlFor="refund-reason">
                        Reason for Refund
                      </label>

                      <textarea
                        id="refund-reason"
                        value={refundReason}
                        onChange={(event) =>
                          setRefundReason(event.target.value)
                        }
                        placeholder="Explain why you are requesting a refund..."
                        minLength={10}
                        maxLength={2000}
                        rows={4}
                        required
                      />

                      <button
                        type="submit"
                        className="agent-save-button"
                        disabled={
                          submittingRefund ||
                          !refundItemId ||
                          refundQuantity < 1 ||
                          refundReason.trim().length < 10
                        }
                      >
                        {submittingRefund ? (
                          <LoaderCircle
                            size={17}
                            className="spin"
                          />
                        ) : (
                          <Save size={17} />
                        )}
                        {submittingRefund
                          ? "Submitting..."
                          : "Submit Refund Request"}
                      </button>
                    </form>
                  )}
                </div>
              </section>

              {/* REFUND HISTORY */}
              <section className="analytics-section">
                <div className="analytics-heading">
                  <div>
                    <h3>Refund History</h3>
                    <p>View the status of your refund requests.</p>
                  </div>
                </div>

                {loadingRefunds ? (
                  <div className="chat-loading">
                    <LoaderCircle size={24} className="spin" />
                    Loading refunds...
                  </div>
                ) : refunds.length === 0 ? (
                  <div className="chat-empty">
                    <RefreshCw size={42} />
                    <h3>No Refund Requests</h3>
                    <p>
                      Your submitted refund requests will appear here.
                    </p>
                  </div>
                ) : (
                  <div className="ticket-grid">
                    {refunds.map((refund) => (
                      <article
                        className="ticket-card"
                        key={refund.id}
                      >
                        <div className="ticket-card-header">
                          <div>
                            <span className="ticket-number">
                              Refund Request
                            </span>
                            <h3>
                              ₹{Number(refund.amount).toFixed(2)}
                            </h3>
                          </div>

                          <span
                            className={`ticket-status status-${refund.status}`}
                          >
                            {refund.status.replaceAll("_", " ")}
                          </span>
                        </div>

                        <div className="ticket-details">
                          <div>
                            <span>Quantity</span>
                            <strong>
                              {refund.quantity ?? "N/A"}
                            </strong>
                          </div>

                          <div>
                            <span>Created</span>
                            <strong>
                              {formatDate(refund.created_at)}
                            </strong>
                          </div>

                          <div>
                            <span>Last Updated</span>
                            <strong>
                              {formatDate(refund.updated_at)}
                            </strong>
                          </div>
                        </div>

                        <div className="ticket-resolution">
                          <strong>Reason</strong>
                          <p>{refund.reason}</p>
                        </div>

                        {refund.decision_notes && (
                          <div className="ticket-resolution">
                            <strong>Support Team Notes</strong>
                            <p>{refund.decision_notes}</p>
                          </div>
                        )}

                        {refund.transaction_reference && (
                          <div className="ticket-resolution">
                            <strong>Transaction Reference</strong>
                            <p>{refund.transaction_reference}</p>
                          </div>
                        )}
                      </article>
                    ))}
                  </div>
                )}
              </section>

              <p className="chat-disclaimer">
                Submitting a refund request does not guarantee approval.
                Your request will be reviewed by the support team.
              </p>
            </div>
          </>
        ) : activeView === "tickets" ? (
          <>
            {/* =========================================
                CUSTOMER TICKETS
            ========================================= */}

            <header className="chat-header">
              <div>
                <h2>My Support Tickets</h2>
                <p>Track your customer support requests</p>
              </div>

              <button
                className="ticket-refresh-button"
                onClick={loadTickets}
                disabled={loadingTickets}
              >
                {loadingTickets ? (
                  <LoaderCircle size={18} className="spin" />
                ) : (
                  <RefreshCw size={18} />
                )}
                Refresh
              </button>
            </header>

            {error && <div className="chat-error">{error}</div>}

            <div className="messages-area tickets-page">
              {loadingTickets ? (
                <div className="chat-loading">
                  <LoaderCircle size={25} className="spin" />
                  Loading your tickets...
                </div>
              ) : tickets.length === 0 ? (
                <div className="chat-empty">
                  <TicketIcon size={52} />
                  <h2>No Support Tickets Yet</h2>
                  <p>
                    When you request help from a human support agent,
                    your tickets will appear here.
                  </p>

                  <button
                    className="primary-button"
                    onClick={() => setActiveView("chat")}
                  >
                    <ArrowLeft size={17} />
                    Back to Conversations
                  </button>
                </div>
              ) : (
                <div className="ticket-grid">
                  {tickets.map((ticket) => (
                    <article className="ticket-card" key={ticket.id}>
                      <div className="ticket-card-header">
                        <div>
                          <span className="ticket-number">
                            {ticket.ticket_number}
                          </span>
                          <h3>{ticket.subject}</h3>
                        </div>

                        <span className={`ticket-status status-${ticket.status}`}>
                          {ticket.status.replaceAll("_", " ")}
                        </span>
                      </div>

                      <p className="ticket-description">
                        {ticket.description}
                      </p>

                      <div className="ticket-details">
                        <div>
                          <span>Category</span>
                          <strong>
                            {ticket.category.replaceAll("_", " ")}
                          </strong>
                        </div>
                        <div>
                          <span>Priority</span>
                          <strong className={`priority-${ticket.priority}`}>
                            {ticket.priority}
                          </strong>
                        </div>
                        <div>
                          <span>Assigned Agent</span>
                          <strong>
                            {ticket.assigned_agent_id
                              ? "Agent assigned"
                              : "Waiting for agent"}
                          </strong>
                        </div>
                        <div>
                          <span>Created</span>
                          <strong>
                            <CalendarDays size={14} />
                            {formatDate(ticket.created_at)}
                          </strong>
                        </div>
                      </div>

                      {ticket.resolution && (
                        <div className="ticket-resolution">
                          <strong>Resolution</strong>
                          <p>{ticket.resolution}</p>
                        </div>
                      )}

                      <button
                        className="agent-manage-button"
                        onClick={() => openTicketConversation(ticket)}
                      >
                        <MessagesSquare size={17} />
                        View Conversation
                      </button>
                    </article>
                  ))}
                </div>
              )}

              {conversationTicket && (
                <TicketConversation
                  ticket={conversationTicket}
                  currentUser={user}
                  onClose={() => setConversationTicket(null)}
                />
              )}
            </div>
          </>
        ) : (
          <>
            {/* =========================================
                CUSTOMER AI CHAT
            ========================================= */}

            <header className="chat-header">
              <div>
                <h2>Customer Support</h2>
                <p>Your AI-powered support assistant</p>
              </div>

              <span className="online-status">● Online</span>
            </header>

            {error && <div className="chat-error">{error}</div>}

            {!activeSession ? (
              <div className="chat-empty">
                <MessageCircle size={55} />
                <h2>How can we help you today?</h2>
                <p>
                  Start a conversation with our AI support assistant.
                </p>

                <button
                  className="primary-button"
                  onClick={createNewChat}
                  disabled={loading}
                >
                  <Plus size={18} />
                  Start New Conversation
                </button>
              </div>
            ) : (
              <>
                <div className="messages-area">
                  {loadingMessages ? (
                    <div className="chat-loading">
                      <LoaderCircle className="spin" size={24} />
                      Loading messages...
                    </div>
                  ) : messages.length === 0 ? (
                    <div className="chat-empty">
                      <Bot size={48} />
                      <h2>Welcome to Helix Support</h2>
                      <p>
                        Ask about your orders, delivery, refunds,
                        or product policies. You can also request
                        a human support agent.
                      </p>
                    </div>
                  ) : (
                    messages.map((message) => (
                      <div
                        key={message.id}
                        className={`message-row ${
                          message.role === "customer"
                            ? "customer-row"
                            : "assistant-row"
                        }`}
                      >
                        {message.role === "assistant" && (
                          <div className="message-avatar">
                            <Bot size={19} />
                          </div>
                        )}

                        <div className="message-content">
                          <div className="message-role">
                            {message.role === "customer" ? "You" : "Helix AI"}
                          </div>
                          <div className="message-bubble">
                            {message.content}
                          </div>
                        </div>

                        {message.role === "customer" && (
                          <div className="message-avatar customer-avatar">
                            <UserIcon size={19} />
                          </div>
                        )}
                      </div>
                    ))
                  )}

                  {loading && (
                    <div className="assistant-thinking">
                      <LoaderCircle className="spin" size={17} />
                      Helix AI is thinking...
                    </div>
                  )}
                </div>

                <form
                  className="chat-input-area"
                  onSubmit={sendMessage}
                >
                  <input
                    value={newMessage}
                    onChange={(e) => setNewMessage(e.target.value)}
                    placeholder="Ask your support question..."
                    maxLength={5000}
                    disabled={loading || loadingMessages}
                  />

                  <button
                    type="submit"
                    disabled={
                      !newMessage.trim() || loading || loadingMessages
                    }
                    aria-label="Send message"
                  >
                    <Send size={19} />
                  </button>
                </form>

                <p className="chat-disclaimer">
                  Helix AI can make mistakes. Verify important order
                  and policy details.
                </p>
              </>
            )}
          </>
        )}
      </section>
    </main>
  );
}

export default App;
