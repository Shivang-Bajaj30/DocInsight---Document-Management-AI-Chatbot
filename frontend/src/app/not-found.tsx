import Link from "next/link";

export default function NotFound() {
  return (
    <div className="empty-state" style={{ minHeight: "50vh" }}>
      <h2>Page not found</h2>
      <p>The page you are looking for does not exist.</p>
      <Link href="/" className="btn btn-primary" style={{ marginTop: "1rem" }}>
        Back to Chat
      </Link>
    </div>
  );
}
