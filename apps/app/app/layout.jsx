import "./globals.css";

export const metadata = {
  title: "Workspace",
  // The private app is never indexed.
  robots: { index: false, follow: false, nocache: true },
};

export default function RootLayout({ children }) {
  return (
    <html lang="en-IN">
      <body>
        <header className="app-header">
          <span className="brand">ITC Resolution</span>
          <span className="muted">private workspace</span>
        </header>
        <main id="main">{children}</main>
      </body>
    </html>
  );
}
