"use client";

import { ChevronLeft, ChevronRight, X } from "lucide-react";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import type { Citation } from "@/lib/types";

interface Props {
  citation: Citation | null;
  onClose: () => void;
}

export function PageModal({ citation, onClose }: Props) {
  const [currentPage, setCurrentPage] = useState<number>(1);
  const [pageCount, setPageCount] = useState<number | null>(null);
  const [pageText, setPageText] = useState<string>("");
  const [loadingText, setLoadingText] = useState<boolean>(false);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && onClose();
    if (citation) {
      document.addEventListener("keydown", onKey);
      document.body.style.overflow = "hidden";
    }
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = "";
    };
  }, [citation, onClose]);

  useEffect(() => {
    if (citation) {
      setCurrentPage(citation.page_number);
      setPageCount(null);
      setPageText("");

      apiFetch<{ page_count?: number }>(`/api/documents/${citation.document_id}`)
        .then((doc) => {
          if (doc && typeof doc.page_count === "number") {
            setPageCount(doc.page_count);
          }
        })
        .catch((err) => {
          console.error("Failed to fetch document details", err);
        });
    }
  }, [citation]);

  useEffect(() => {
    if (citation) {
      setLoadingText(true);
      apiFetch<{ extracted_text?: string }>(`/api/pages/${citation.document_id}/${currentPage}`)
        .then((pageDetails) => {
          if (pageDetails && pageDetails.extracted_text !== undefined) {
            setPageText(pageDetails.extracted_text);
          }
        })
        .catch((err) => {
          console.error("Failed to fetch page text details", err);
          setPageText("Error loading page content.");
        })
        .finally(() => {
          setLoadingText(false);
        });
    }
  }, [citation, currentPage]);

  if (!citation) return null;

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal-content" onClick={(e) => e.stopPropagation()}>
        <div className="modal-header">
          <div className="modal-title" style={{ display: "flex", flexDirection: "column", gap: "2px" }}>
            <span style={{ fontWeight: 600, fontSize: "0.9375rem" }}>{citation.filename}</span>
            <span style={{ color: "var(--text-muted)", fontSize: "0.75rem", fontWeight: 400 }}>
              Page {currentPage} {pageCount ? `of ${pageCount}` : ""}
            </span>
          </div>

          <div style={{ display: "flex", gap: "0.75rem", alignItems: "center" }}>
            {pageCount && pageCount > 1 && (
              <div className="modal-pagination" style={{ display: "flex", gap: "0.375rem", alignItems: "center" }}>
                <button
                  className="btn btn-secondary"
                  style={{ padding: "0.25rem 0.5rem", minHeight: "32px", display: "flex", alignItems: "center" }}
                  onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                  disabled={currentPage <= 1}
                  title="Previous Page"
                >
                  <ChevronLeft size={16} />
                </button>
                <button
                  className="btn btn-secondary"
                  style={{ padding: "0.25rem 0.5rem", minHeight: "32px", display: "flex", alignItems: "center" }}
                  onClick={() => setCurrentPage(p => Math.min(pageCount, p + 1))}
                  disabled={currentPage >= pageCount}
                  title="Next Page"
                >
                  <ChevronRight size={16} />
                </button>
              </div>
            )}
            <button className="modal-close" onClick={onClose} aria-label="Close">
              <X size={16} />
            </button>
          </div>
        </div>
        <div className="modal-body" style={{ background: "var(--surface)", overflowY: "auto", maxHeight: "calc(90vh - 70px)" }}>
          <div className="modal-text-view" style={{ padding: "2rem 2.5rem" }}>
            {loadingText ? (
              <div style={{ display: "flex", justifyContent: "center", padding: "2rem", color: "var(--text-muted)", fontSize: "0.875rem" }}>
                Loading text content...
              </div>
            ) : (
              <pre style={{ whiteSpace: "pre-wrap", wordBreak: "break-word", fontFamily: "monospace", fontSize: "0.875rem", color: "var(--text)", lineHeight: "1.65" }}>
                {pageText}
              </pre>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
