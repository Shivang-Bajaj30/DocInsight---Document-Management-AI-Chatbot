"use client";

import { FileText } from "lucide-react";
import type { Citation } from "@/lib/types";

interface Props {
  citation: Citation;
  onClick: (citation: Citation) => void;
}

export function CitationThumbnail({ citation, onClick }: Props) {
  return (
    <button
      className="btn btn-secondary"
      onClick={() => onClick(citation)}
      title={`${citation.filename} — Page ${citation.page_number}`}
      style={{
        display: "inline-flex",
        alignItems: "center",
        gap: "0.5rem",
        padding: "0.4375rem 0.875rem",
        minHeight: "36px",
        borderRadius: "var(--radius)",
        border: "1px solid var(--border)",
        background: "var(--surface)",
        fontSize: "0.8125rem",
        fontWeight: 500,
        color: "var(--text-secondary)",
        boxShadow: "var(--shadow-sm)",
        cursor: "pointer",
        transition: "all 0.15s ease",
      }}
    >
      <FileText size={15} style={{ color: "var(--accent)", flexShrink: 0 }} />
      <span style={{ textOverflow: "ellipsis", overflow: "hidden", whiteSpace: "nowrap", maxWidth: "200px" }}>
        {citation.filename}
      </span>
      <span style={{ color: "var(--text-muted)", fontWeight: 400, flexShrink: 0 }}>
        p.{citation.page_number}
      </span>
    </button>
  );
}
