import Link from "next/link";

export default function NotFound() {
  return (
    <div className="container">
      <h1>Page not found</h1>
      <p className="lede">
        The page you asked for does not exist. It may have moved, or the address may be wrong.
      </p>
      <h2>Try one of these instead</h2>
      <ul className="prose">
        <li><Link href="/">Home</Link></li>
        <li><Link href="/features">Features</Link></li>
        <li><Link href="/guides">GST guides</Link></li>
        <li><Link href="/contact">Contact</Link></li>
      </ul>
    </div>
  );
}
