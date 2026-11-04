import type { Metadata } from "next";
import "./globals.css";
import PageTransition from "@/components/ui/pagetrans";

export const metadata: Metadata = {
  title: "AgentCloud",
  description:
    "Analyze repositories, explore AI-powered fixes, and manage deployments with AgentCloud.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="dark" data-scroll-behavior="smooth">
      <body className="min-h-screen bg-[#090a0d] text-white antialiased">
        <PageTransition>{children}</PageTransition>
      </body>
    </html>
  );
}