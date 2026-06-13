"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { FileSearch, MessageSquare, Upload } from "lucide-react";

export function Navbar() {
  const pathname = usePathname();

  return (
    <nav className="navbar">
      <Link href="/" className="navbar-brand">
        <span className="brand-icon">
          <FileSearch size={18} />
        </span>
        DocInsight
      </Link>
      <div className="nav-links">
        <Link href="/" className={`nav-link ${pathname === "/" ? "active" : ""}`}>
          <span style={{ display: "inline-flex", alignItems: "center", gap: "0.375rem" }}>
            <MessageSquare size={14} />
            Chat
          </span>
        </Link>
        <Link href="/upload" className={`nav-link ${pathname === "/upload" ? "active" : ""}`}>
          <span style={{ display: "inline-flex", alignItems: "center", gap: "0.375rem" }}>
            <Upload size={14} />
            Upload
          </span>
        </Link>
      </div>
    </nav>
  );
}
