import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Disconnected AI",
  description: "Offline DDIL test console for Disconnected AI",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
