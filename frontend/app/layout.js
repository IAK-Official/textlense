import Link from "next/link";
import { Figtree } from "next/font/google";
import "./globals.css";

const figtree = Figtree({ variable: "--font-figtree", subsets: ["latin"] });

export const metadata = {
  title: "TextLens: AI text analytics studio",
  description: "Upload comments and see sentiment, topics, red flags and trends.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="en" className={figtree.variable}>
      <body className="min-h-screen font-sans antialiased">
        <header className="mx-auto flex max-w-6xl items-center justify-between px-5 py-5">
          <Link href="/" className="flex items-center gap-2.5 text-xl font-extrabold">
            <span aria-hidden="true" className="size-7 rounded-full bg-sun ring-4 ring-sun/40" />
            TextLens
          </Link>
          <nav className="flex gap-5 font-semibold text-ocean">
            <Link href="/" className="hover:underline">New analysis</Link>
            <Link href="/evaluation" className="hover:underline">How accurate is it?</Link>
          </nav>
        </header>
        <main className="mx-auto max-w-6xl px-5 pb-16">{children}</main>
      </body>
    </html>
  );
}
