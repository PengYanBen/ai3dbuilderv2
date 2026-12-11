import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "AI 3D Asset Library",
  description: "Local 3D Asset Collection, Intelligence & Management Platform",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <div className="min-h-screen flex flex-col">
          <header className="border-b border-edge bg-panel/80 backdrop-blur sticky top-0 z-10">
            <div className="max-w-7xl mx-auto px-4 h-14 flex items-center gap-6">
              <Link href="/" className="font-semibold tracking-tight text-lg">
                ◳ AI 3D Asset Library
              </Link>
              <nav className="flex items-center gap-4 text-sm text-gray-300">
                <Link href="/" className="hover:text-white">Dashboard</Link>
                <Link href="/assets" className="hover:text-white">Assets</Link>
                <Link href="/discovery" className="hover:text-white">Discovery</Link>
              </nav>
              <span className="ml-auto text-xs text-gray-500">V1 · local</span>
            </div>
          </header>
          <main className="flex-1 max-w-7xl w-full mx-auto px-4 py-6">{children}</main>
          <footer className="border-t border-edge text-center text-xs text-gray-500 py-4">
            AI 3D Asset Library — local deployment. License data is informational, not legal advice.
          </footer>
        </div>
      </body>
    </html>
  );
}
