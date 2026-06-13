"use client";

import { FileText, FolderOpen, RefreshCw, Upload, CheckCircle2 } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { apiFetch } from "@/lib/api";
import type { DocumentStatus } from "@/lib/types";

const STATUS_ORDER = ["pending", "parsing", "classifying", "indexing", "indexed", "error"];
const PIPELINE_STEPS = ["Parse", "Classify", "Index", "Done"];

function statusBadgeClass(status: string): string {
  return `badge badge-${status}`;
}

function pipelineProgress(status: string): number {
  const idx = STATUS_ORDER.indexOf(status);
  if (idx < 0) return 0;
  if (status === "indexed") return 4;
  if (status === "error") return -1;
  return idx;
}

export default function UploadPage() {
  const [documents, setDocuments] = useState<DocumentStatus[]>([]);
  const [uploading, setUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [selectedType, setSelectedType] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const uniqueTypes = Array.from(
    new Set(
      documents
        .map((d) => {
          const cls = d.classification as Record<string, any> | undefined;
          return cls?.document_type ? String(cls.document_type).trim().toLowerCase() : null;
        })
        .filter(Boolean)
    )
  ) as string[];

  const filteredDocuments = selectedType
    ? documents.filter((d) => {
        const cls = d.classification as Record<string, any> | undefined;
        return cls?.document_type && String(cls.document_type).trim().toLowerCase() === selectedType.toLowerCase();
      })
    : documents;

  const fetchDocuments = useCallback(async () => {
    try {
      const docs = await apiFetch<DocumentStatus[]>("/api/documents");
      setDocuments(docs);
    } catch {
      /* ignore polling errors */
    }
  }, []);

  useEffect(() => {
    fetchDocuments();
    const interval = setInterval(fetchDocuments, 3000);
    return () => clearInterval(interval);
  }, [fetchDocuments]);

  const uploadFiles = async (files: FileList | File[]) => {
    const formData = new FormData();
    Array.from(files).forEach((f) => formData.append("files", f));
    setUploading(true);
    try {
      await apiFetch("/api/documents/upload", { method: "POST", body: formData });
      await fetchDocuments();
    } catch (err) {
      alert(err instanceof Error ? err.message : "Upload failed");
    } finally {
      setUploading(false);
    }
  };

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setDragActive(false);
    if (e.dataTransfer.files.length) uploadFiles(e.dataTransfer.files);
  };

  const indexed = documents.filter((d) => d.status === "indexed").length;
  const processing = documents.filter((d) => !["indexed", "error"].includes(d.status)).length;

  return (
    <div>
      <div className="page-header">
        <h1>Bulk Upload</h1>
        <p>Add documents to your knowledge base. Each file is parsed, classified, and indexed automatically.</p>
      </div>

      <div className="stats-row">
        <div className="stat-card">
          <div className="stat-label">Total documents</div>
          <div className="stat-value">{documents.length}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Indexed & ready</div>
          <div className="stat-value" style={{ color: "var(--success)" }}>{indexed}</div>
        </div>
        <div className="stat-card">
          <div className="stat-label">Processing</div>
          <div className="stat-value" style={{ color: processing > 0 ? "var(--warning)" : "var(--text-muted)" }}>
            {processing}
          </div>
        </div>
      </div>

      <div
        className={`dropzone ${dragActive ? "active" : ""}`}
        onDragOver={(e) => { e.preventDefault(); setDragActive(true); }}
        onDragLeave={() => setDragActive(false)}
        onDrop={handleDrop}
        onClick={() => !uploading && fileInputRef.current?.click()}
      >
        <div className="dropzone-icon">
          <Upload size={24} />
        </div>
        <h3>{uploading ? "Uploading files..." : "Drop files here or click to browse"}</h3>
        <p>Upload multiple files at once — max 50 MB each</p>
        <div className="dropzone-formats">
          {["PDF", "TXT", "PNG", "JPG", "TIFF"].map((f) => (
            <span key={f} className="format-tag">{f}</span>
          ))}
        </div>
        <input
          ref={fileInputRef}
          type="file"
          multiple
          accept=".pdf,.txt,.png,.jpg,.jpeg,.tiff,.tif,.webp"
          style={{ display: "none" }}
          onChange={(e) => e.target.files && uploadFiles(e.target.files)}
        />
      </div>

      <div className="card" style={{ marginTop: "1.25rem" }}>
        <div className="table-card-header">
          <h2>
            <span style={{ display: "inline-flex", alignItems: "center", gap: "0.5rem" }}>
              <FolderOpen size={18} />
              Knowledge Base
            </span>
          </h2>
          <button className="btn btn-secondary" onClick={fetchDocuments}>
            <RefreshCw size={14} /> Refresh
          </button>
        </div>

        {documents.length > 0 && (
          <div className="filter-bar" style={{ display: "flex", gap: "0.5rem", padding: "0.75rem 1.25rem", borderBottom: "1px solid var(--border-light)", flexWrap: "wrap", alignItems: "center" }}>
            <span style={{ fontSize: "0.75rem", fontWeight: 600, color: "var(--text-muted)", marginRight: "0.5rem", textTransform: "uppercase", letterSpacing: "0.03em" }}>Filter by Type:</span>
            <button
              className="btn"
              style={{
                padding: "0.3rem 0.75rem",
                minHeight: "28px",
                fontSize: "0.75rem",
                borderRadius: "var(--radius-sm)",
                background: selectedType === null ? "var(--accent)" : "var(--bg-subtle)",
                color: selectedType === null ? "white" : "var(--text-secondary)",
                border: "none",
                cursor: "pointer",
                fontWeight: 500
              }}
              onClick={() => setSelectedType(null)}
            >
              All ({documents.length})
            </button>
            {uniqueTypes.map((type) => {
              const count = documents.filter((d) => {
                const cls = d.classification as Record<string, any> | undefined;
                return cls?.document_type && String(cls.document_type).trim().toLowerCase() === type.toLowerCase();
              }).length;
              return (
                <button
                  key={type}
                  className="btn"
                  style={{
                    padding: "0.3rem 0.75rem",
                    minHeight: "28px",
                    fontSize: "0.75rem",
                    borderRadius: "var(--radius-sm)",
                    background: selectedType?.toLowerCase() === type.toLowerCase() ? "var(--accent)" : "var(--bg-subtle)",
                    color: selectedType?.toLowerCase() === type.toLowerCase() ? "white" : "var(--text-secondary)",
                    border: "none",
                    cursor: "pointer",
                    textTransform: "capitalize",
                    fontWeight: 500
                  }}
                  onClick={() => setSelectedType(type)}
                >
                  {type} ({count})
                </button>
              );
            })}
          </div>
        )}

        {documents.length === 0 ? (
          <div className="table-empty">
            <div className="table-empty-icon">
              <FileText size={40} />
            </div>
            No documents yet. Sample documents load on first backend start.
          </div>
        ) : (
          <div className="table-wrap">
            <table className="doc-table">
              <thead>
                <tr>
                  <th>Document</th>
                  <th>Status</th>
                  <th>Pipeline</th>
                  <th>Pages</th>
                  <th>Type</th>
                </tr>
              </thead>
              <tbody>
                {filteredDocuments.map((doc) => {
                  const progress = pipelineProgress(doc.status);
                  const cls = doc.classification as Record<string, unknown> | undefined;
                  return (
                    <tr key={doc.id}>
                      <td>
                        <div className="doc-name">
                          <span className="doc-icon">
                            {doc.status === "indexed" ? (
                              <CheckCircle2 size={15} color="var(--success)" />
                            ) : (
                              <FileText size={15} />
                            )}
                          </span>
                          {doc.filename}
                        </div>
                      </td>
                      <td>
                        <span className={statusBadgeClass(doc.status)}>{doc.status}</span>
                        {doc.status_message && (
                          <div className="status-message">{doc.status_message}</div>
                        )}
                      </td>
                      <td>
                        <div className="pipeline-wrap">
                          <div className="status-pipeline">
                            {[0, 1, 2, 3].map((step) => (
                              <span
                                key={step}
                                className={`pipeline-step ${
                                  progress === step ? "active" : progress > step ? "done" : ""
                                }`}
                                title={PIPELINE_STEPS[step]}
                              />
                            ))}
                          </div>
                        </div>
                      </td>
                      <td>{doc.page_count || "—"}</td>
                      <td style={{ color: "var(--text-muted)" }}>
                        {cls ? (
                          <>
                            <span style={{ fontWeight: 500, color: "var(--text-secondary)" }}>
                              {(cls.document_type as string) || "—"}
                            </span>
                            {" · "}
                            {(cls.sensitivity_level as string) || "—"}
                          </>
                        ) : (
                          "—"
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
