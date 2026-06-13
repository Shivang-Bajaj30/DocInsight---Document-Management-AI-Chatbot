export interface Citation {
  document_id: string;
  filename: string;
  page_number: number;
}

export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations?: Citation[];
}

export interface DocumentStatus {
  id: string;
  filename: string;
  status: string;
  status_message: string;
  page_count: number;
  classification?: Record<string, unknown>;
}

export interface ChatResponse {
  session_id: string;
  answer: string;
  citations: Citation[];
  grounded: boolean;
}
